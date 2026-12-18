import csv
import html
import logging
import re
import time

import duckdb

from . import config
from .http import Client
from .utils import clean_text, stable_id

log = logging.getLogger(__name__)
LABELS_PATH = config.TRANSLATIONS_DIR / "labels.csv"
OVERRIDES_PATH = config.TRANSLATIONS_DIR / "overrides.csv"
FIELDS = ("text_id", "hy", "en", "ru", "method", "reviewed")
ENDPOINT = "https://translate.googleapis.com/translate_a/single"


def contains_armenian(value) -> bool:
    return bool(value and re.search(r"[԰-֏]", value))


def read_csv(path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as stream:
        return {record["hy"]: record for record in csv.DictReader(stream) if record.get("hy")}


def translation_map() -> dict[str, dict]:
    records = read_csv(LABELS_PATH)
    for source_text, override in read_csv(OVERRIDES_PATH).items():
        records[source_text] = {
            "text_id": stable_id("text", source_text),
            "hy": source_text,
            "en": override.get("en"),
            "ru": override.get("ru"),
            "method": override.get("method") or "manual_override",
            "reviewed": override.get("reviewed") or "true",
        }
    return records


def translated(records: dict[str, dict], source_text: str | None, lang: str):
    if source_text is None or lang == "hy":
        return source_text
    record = records.get(source_text)
    return (record.get(lang) or None) if record else None


def required_texts(db_path=None) -> list[str]:
    connection = duckdb.connect(str(db_path or config.DUCKDB_PATH), read_only=True)
    queries = [
        "SELECT title_hy FROM meta_document",
        "SELECT title_hy FROM source_table WHERE title_hy IS NOT NULL",
        "SELECT raw_text FROM source_cell WHERE text_id IS NOT NULL",
        "SELECT row_label_hy FROM market_observation WHERE row_label_hy IS NOT NULL",
        "SELECT column_label_hy FROM market_observation WHERE column_label_hy IS NOT NULL",
    ]
    texts = set()
    for query in queries:
        texts.update(row[0] for row in connection.execute(query).fetchall())
    connection.close()
    return sorted({clean_text(text) for text in texts if contains_armenian(text)})


def write_labels(records: dict[str, dict]) -> None:
    LABELS_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = LABELS_PATH.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for source_text in sorted(records):
            record = records[source_text]
            writer.writerow({field: record.get(field, "") for field in FIELDS})
    temporary.replace(LABELS_PATH)


def decode_response(payload) -> str:
    return clean_text(html.unescape("".join(segment[0] for segment in payload[0] if segment and segment[0])))


def split_text(text: str, limit: int = 4000) -> list[str]:
    if len(text) <= limit:
        return [text]
    parts = []
    remaining = text
    while len(remaining) > limit:
        cut = max(remaining.rfind(separator, 0, limit) for separator in ("\n", ". ", ": ", " "))
        if cut < limit // 2:
            cut = limit
        parts.append(remaining[:cut].strip())
        remaining = remaining[cut:].strip()
    parts.append(remaining)
    return parts


def translate_one(client: Client, source_text: str, lang: str) -> str:
    translated_parts = []
    for part in split_text(source_text):
        for attempt in range(4):
            try:
                response = client.get(ENDPOINT, params={"client": "gtx", "sl": "hy", "tl": lang, "dt": "t", "q": part})
                break
            except RuntimeError as error:
                response = getattr(error.__cause__, "response", None)
                if response is None or response.status_code != 429 or attempt == 3:
                    raise
                wait = 60 * (attempt + 1)
                log.warning("Translation rate limit; waiting %d seconds", wait)
                time.sleep(wait)
        target = decode_response(response.json())
        if not target:
            raise ValueError(f"Empty {lang} translation")
        translated_parts.append(target)
    return clean_text(" ".join(translated_parts))


def translation_batches(items: list[str], max_items: int = 20, max_chars: int = 3000) -> list[list[str]]:
    batches = []
    batch = []
    size = 0
    for text in items:
        if len(text) > 3000:
            if batch:
                batches.append(batch)
                batch = []
                size = 0
            batches.append([text])
            continue
        added = len(text) + 7
        if batch and (len(batch) >= max_items or size + added > max_chars):
            batches.append(batch)
            batch = []
            size = 0
        batch.append(text)
        size += added
    if batch:
        batches.append(batch)
    return batches


def translate_many(client: Client, texts: list[str], lang: str) -> list[str]:
    if len(texts) == 1 or any("⟂0⟂" in text for text in texts):
        return [translate_one(client, text, lang) for text in texts]
    combined = "\n⟂0⟂\n".join(texts)
    translated_text = translate_one(client, combined, lang)
    results = [clean_text(part) for part in translated_text.split("⟂0⟂")]
    if len(results) != len(texts) or any(not result for result in results):
        return [translate_one(client, text, lang) for text in texts]
    return results


def translate(offline: bool = False) -> None:
    texts = required_texts()
    stored_records = read_csv(LABELS_PATH)
    overrides = read_csv(OVERRIDES_PATH)
    records = translation_map()
    pending = []
    for source_text in texts:
        if source_text not in overrides:
            stored_record = stored_records.get(source_text, {
                "text_id": stable_id("text", source_text), "hy": source_text, "en": "", "ru": "",
                "method": "", "reviewed": "false",
            })
            stored_record["hy"] = source_text
            stored_record["text_id"] = stable_id("text", source_text)
            stored_records[source_text] = stored_record
        record = records.get(source_text, {})
        for lang in ("en", "ru"):
            if not record.get(lang):
                pending.append((source_text, lang))
    log.info("Translation memory: %d texts, %d required, %d missing translations", len(records), len(texts), len(pending))
    write_labels(stored_records)
    if offline:
        return
    client = Client(delay=0.2)
    completed = 0
    try:
        for lang in ("en", "ru"):
            language_texts = [text for text, target_lang in pending if target_lang == lang]
            for batch in translation_batches(language_texts):
                targets = translate_many(client, batch, lang)
                for source_text, target in zip(batch, targets, strict=True):
                    record = stored_records[source_text]
                    record[lang] = target
                    methods = {part for part in record.get("method", "").split("+") if part}
                    methods.add(f"google_{lang}")
                    record["method"] = "+".join(sorted(methods))
                completed += len(batch)
                if completed % 100 < len(batch) or completed == len(pending):
                    write_labels(stored_records)
                    log.info("Translated %d/%d missing strings", completed, len(pending))
    finally:
        write_labels(stored_records)
