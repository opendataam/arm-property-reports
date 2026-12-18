import logging
import re
from html.parser import HTMLParser
from urllib.parse import urljoin

from . import config
from .http import Client
from .utils import clean_text, read_json, sha256_bytes, utc_now, write_json

log = logging.getLogger(__name__)

MONTHS = {
    "հունվար": 1,
    "փետրվար": 2,
    "մարտ": 3,
    "ապրիլ": 4,
    "մայիս": 5,
    "հունիս": 6,
    "հուլիս": 7,
    "օգոստոս": 8,
    "սեպտեմբեր": 9,
    "հոկտեմբեր": 10,
    "նոյեմբեր": 11,
    "դեկտեմբեր": 12,
}
QUARTERS = {"առաջին": 1, "երկրորդ": 2, "երրորդ": 3, "չորրորդ": 4}


class AssetParser(HTMLParser):
    def __init__(self, page_url: str):
        super().__init__()
        self.page_url = page_url
        self.assets = []
        self._href = None
        self._text = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag != "a" or self._href is None:
            return
        url = urljoin(self.page_url, self._href)
        if "/api/assets/" in url:
            self.assets.append({"url": url, "title_hy": clean_text("".join(self._text))})
        self._href = None
        self._text = []


def page_url(lang: str) -> str:
    if lang == "hy":
        return config.SOURCE_URL
    return urljoin(config.SOURCE_URL.rstrip("/") + "/", f"../{lang}/շուկայի-վերլուծություն")


def period_words(text: str, require_ordinal: bool = False) -> dict | None:
    """Return the month, quarter, half-year or January-to-month span named in text, without needing a year.

    Report titles name the half-year ordinal only for the second half, so a bare "կիսամյակ" means the first.
    Column labels are less regular: require_ordinal rejects a quarter or half-year without its ordinal.
    """
    text = clean_text(text)
    ytd = re.search(r"հունվար\s*[-–]\s*(հունիս|սեպտեմբեր|նոյեմբեր)", text)
    if ytd:
        return {"period_type": "ytd", "period_start_month": 1, "period_end_month": MONTHS[ytd.group(1)]}
    if "կիսամյակ" in text or "կիսմյակ" in text:
        if "երկրորդ" in text:
            return {"period_type": "half_year", "period_start_month": 7, "period_end_month": 12}
        if "առաջին" in text or not require_ordinal:
            return {"period_type": "half_year", "period_start_month": 1, "period_end_month": 6}
        return None
    if "եռամսյակ" in text:
        quarter = next((number for word, number in QUARTERS.items() if word in text), None)
        if quarter:
            return {"period_type": "quarter", "period_start_month": 3 * quarter - 2, "period_end_month": 3 * quarter}
        if require_ordinal:
            return None
    months = [MONTHS[match.group(0)] for match in re.finditer("|".join(MONTHS), text)]
    if months:
        return {"period_type": "month", "period_start_month": months[-1], "period_end_month": months[-1]}
    return None


def parse_period(title: str) -> dict:
    title = clean_text(title)
    match = re.search(r"(?<!\d)(20\d{2}|19\d{2})(?!\d)", title)
    year = int(match.group(1)) if match else None
    result = {
        "reference_year": year,
        "period_type": "unknown",
        "period_start_month": None,
        "period_end_month": None,
    }
    if year is None:
        return result
    result.update(period_words(title) or {"period_type": "year", "period_start_month": 1, "period_end_month": 12})
    return result


def report_family(title: str) -> str:
    if "նորակառույց" in title:
        return "new_apartments"
    if "անհատական բնակելի տների" in title:
        return "individual_houses"
    return "market"


def collect(client: Client | None = None) -> None:
    client = client or Client()
    config.PAGES_DIR.mkdir(parents=True, exist_ok=True)
    pages = []
    assets = {}
    for lang in config.LANGUAGES:
        url = page_url(lang)
        response = client.get(url)
        raw = response.content
        (config.PAGES_DIR / f"{lang}.html").write_bytes(raw)
        text = raw.decode(response.encoding or "utf-8", errors="replace")
        parser = AssetParser(url)
        parser.feed(text)
        status = "original" if lang == "hy" else "translated"
        if lang != "hy" and not parser.assets:
            status = "not_found" if "Page not found" in text else "not_translated"
        pages.append({
            "lang": lang,
            "url": response.url,
            "title": "Շուկայի վերլուծություն" if lang == "hy" else None,
            "translation_status": status,
            "asset_count": len(parser.assets),
            "fetched_at": utc_now(),
            "sha256": sha256_bytes(raw),
            "local_path": f"data/raw/pages/{lang}.html",
        })
        if lang == "hy":
            for sequence, asset in enumerate(parser.assets, 1):
                asset_id = asset["url"].rstrip("/").rsplit("/", 1)[-1]
                assets[asset_id] = {**asset, "document_id": asset_id, "source_sequence": sequence}
    if not assets:
        raise RuntimeError("No report assets found on the Armenian source page")
    previous = {record["document_id"]: record for record in read_json(config.CATALOG_DIR / "documents.json", [])}
    previous_files = {record["file_id"]: record for record in read_json(config.CATALOG_DIR / "files.json", [])}
    documents = []
    files = []
    for document_id, asset in assets.items():
        period = parse_period(asset["title_hy"])
        old = previous.get(document_id, {})
        document = {
            "document_id": document_id,
            "source_sequence": asset["source_sequence"],
            "title_hy": asset["title_hy"],
            "title_en": old.get("title_en"),
            "title_ru": old.get("title_ru"),
            **period,
            "report_family": report_family(asset["title_hy"]),
            "is_current": True,
            "source_page_url": config.SOURCE_URL,
            "first_catalogued_at": old.get("first_catalogued_at") or utc_now(),
            "last_catalogued_at": utc_now(),
        }
        documents.append(document)
        old_file = previous_files.get(document_id, {})
        files.append({
            "file_id": document_id,
            "document_id": document_id,
            "source_lang": "hy",
            "url": asset["url"],
            "original_filename": old_file.get("original_filename"),
            "media_type": old_file.get("media_type"),
            "ext": old_file.get("ext") or "pdf",
            "size_bytes": old_file.get("size_bytes"),
            "sha256": old_file.get("sha256"),
            "source_last_modified": old_file.get("source_last_modified"),
            "source_etag": old_file.get("source_etag"),
            "downloaded_at": old_file.get("downloaded_at"),
            "local_path": old_file.get("local_path") or f"data/raw/files/{document_id}.pdf",
        })
    for document_id, old in previous.items():
        if document_id in assets:
            continue
        documents.append({**old, "is_current": False})
        if document_id in previous_files:
            files.append(previous_files[document_id])
    write_json(config.CATALOG_DIR / "pages.json", pages)
    write_json(config.CATALOG_DIR / "documents.json", documents)
    write_json(config.CATALOG_DIR / "files.json", files)
    counts = {}
    for document in documents:
        counts[document["report_family"]] = counts.get(document["report_family"], 0) + 1
    log.info("Catalogued %d documents: %s", len(documents), counts)
    for page in pages:
        log.info("Page %s: %s, %d assets", page["lang"], page["translation_status"], page["asset_count"])
