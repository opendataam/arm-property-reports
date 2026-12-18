import csv
import gzip
import json
import logging
import shutil
from itertools import islice

import duckdb

from . import config
from .normalize import (
    add_semantic_context,
    inherit_table_context,
    normalize_table,
    supplement_table_ocr,
)
from .translations import translated, translation_map
from .utils import read_json

log = logging.getLogger(__name__)


def insert(connection, table: str, records, batch_size: int = 2000) -> int:
    columns = [row[0] for row in connection.execute(f"DESCRIBE {table}").fetchall()]
    iterator = iter(records)
    total = 0
    while True:
        batch = list(islice(iterator, batch_size))
        if not batch:
            break
        values = [record.get(column) for record in batch for column in columns]
        row_placeholders = "(" + ", ".join("?" for _ in columns) + ")"
        placeholders = ", ".join(row_placeholders for _ in batch)
        connection.execute(f"INSERT INTO {table} VALUES {placeholders}", values)
        total += len(batch)
    return total


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def boolean(value) -> bool:
    return value is True or str(value).casefold() in ("1", "true", "yes")


def load_dimensions(connection) -> dict[str, list[dict]]:
    dimensions = {}
    for name in ("geography", "property_type", "transaction_type", "measure", "unit"):
        records = read_csv(config.DATA_DIR / "dimensions" / f"{name}.csv")
        insert(connection, f"dim_{name}", records)
        dimensions[name] = records
    return dimensions


def load_document_issues(connection, document_ids: set[str]) -> int:
    path = config.CATALOG_DIR / "document_issues.csv"
    if not path.exists():
        return 0
    records = []
    for record in read_csv(path):
        unknown = {record["document_id"], record.get("related_document_id") or record["document_id"]} - document_ids
        if unknown:
            raise ValueError(f"{path.name} refers to unknown documents: {sorted(unknown)}")
        records.append({
            "document_id": record["document_id"],
            "issue": record["issue"],
            "related_document_id": record.get("related_document_id") or None,
            "exclude_from_latest": boolean(record.get("exclude_from_latest")),
            "note": record["note"],
        })
    return insert(connection, "meta_document_issue", records)


def load_extraction(file_id: str) -> dict:
    path = config.EXTRACTED_DIR / f"{file_id}.json.gz"
    if not path.exists():
        raise FileNotFoundError(f"Missing extraction cache {path}; run extract first")
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def process_file(connection, file: dict, document: dict, dimensions) -> dict:
    extracted = load_extraction(file["file_id"])
    if extracted.get("sha256") != file.get("sha256"):
        raise ValueError(f"Extraction checksum does not match {file['file_id']}")
    observation_count = 0
    table_count = 0
    previous_table = None
    previous_page = None
    for page in extracted["pages"]:
        insert(connection, "raw_page", [{
            "file_id": file["file_id"], "page_number": page["page_number"], "width": page["width"],
            "height": page["height"], "rotation": page["rotation"], "native_text": page["native_text"],
            "line_count": len(page["lines"]), "word_count": len(page["words"]), "table_count": len(page["tables"]),
        }])
        insert(connection, "raw_text_line", [{
            "file_id": file["file_id"], "page_number": page["page_number"], "line_index": line["block_index"] + 1,
            "bbox": line["bbox"], "text_hy": line["text"], "ocr_confidence": line["confidence"],
        } for line in page["lines"]])
        insert(connection, "raw_word", [{
            "file_id": file["file_id"], "page_number": page["page_number"], "word_index": index,
            "text": word["text"], "bbox": word["bbox"], "ocr_confidence": word["confidence"],
            "block_num": word["line"][0], "paragraph_num": word["line"][1], "line_num": word["line"][2],
        } for index, word in enumerate(page["words"], 1)])
        for table in page["tables"]:
            add_semantic_context(table, page["lines"])
            inherit_table_context(table, previous_table, page, previous_page)
            supplement_table_ocr(table, page["words"])
            table_count += 1
            insert(connection, "source_table", [{
                "table_id": table["table_id"], "file_id": file["file_id"], "page_number": page["page_number"],
                "table_index": table["table_index"], "title_hy": table["title_hy"], "context_hy": table["context_hy"], "bbox": table["bbox"],
                "row_count": table["row_count"], "column_count": table["column_count"],
                "ocr_word_count": table["ocr_word_count"], "ocr_unmatched_words": table["ocr_unmatched_words"],
                "continuation_from_table_id": table.get("continuation_from_table_id"),
                "page_ocr_recovered_cells": table.get("page_ocr_recovered_cells") or 0,
            }])
            cells, observations = normalize_table(table, document, dimensions)
            insert(connection, "source_cell", cells)
            insert(connection, "market_observation", observations)
            observation_count += len(observations)
            previous_table = table
        if page["tables"]:
            previous_page = page
    return {
        **file,
        "extraction_status": extracted["status"],
        "extraction_error_count": len(extracted.get("errors") or []),
        "extraction_errors": json.dumps(extracted.get("errors") or [], ensure_ascii=False),
        "extracted_at": extracted["extracted_at"],
        "page_count": extracted["page_count"],
        "table_count": table_count,
        "word_count": sum(len(page["words"]) for page in extracted["pages"]),
        "observation_count": observation_count,
        "pymupdf_version": extracted["pymupdf_version"],
        "tesseract_version": extracted["tesseract_version"],
        "ocr_models": json.dumps(extracted.get("ocr_models") or {}, ensure_ascii=False),
        "pdf_metadata": json.dumps(extracted.get("pdf_metadata") or {}, ensure_ascii=False),
    }


def add_translation_qc(connection, strict: bool) -> None:
    required = connection.execute("""
        SELECT count(DISTINCT source_text) FROM (
            SELECT title_hy AS source_text FROM meta_document
            UNION SELECT title_hy FROM source_table WHERE title_hy IS NOT NULL
            UNION SELECT raw_text FROM source_cell WHERE text_id IS NOT NULL
            UNION SELECT row_label_hy FROM market_observation WHERE row_label_hy IS NOT NULL
            UNION SELECT column_label_hy FROM market_observation WHERE column_label_hy IS NOT NULL
        ) WHERE regexp_matches(source_text, '[԰-֏]')
    """).fetchone()[0]
    covered = connection.execute("""
        SELECT count(*) FROM translation
        WHERE hy IN (
            SELECT title_hy FROM meta_document
            UNION SELECT title_hy FROM source_table WHERE title_hy IS NOT NULL
            UNION SELECT raw_text FROM source_cell WHERE text_id IS NOT NULL
            UNION SELECT row_label_hy FROM market_observation WHERE row_label_hy IS NOT NULL
            UNION SELECT column_label_hy FROM market_observation WHERE column_label_hy IS NOT NULL
        ) AND en IS NOT NULL AND ru IS NOT NULL
    """).fetchone()[0]
    missing = required - covered
    insert(connection, "qc_summary", [{
        "check_name": "trilingual_coverage",
        "status": "ERROR" if strict and missing else ("WARN" if missing else "PASS"),
        "details": f"{covered}/{required} texts complete; {missing} missing English or Russian",
    }])


def build(strict_translations: bool = False) -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary = config.DATA_DIR / "arm_property_reports.building.duckdb"
    temporary.unlink(missing_ok=True)
    connection = duckdb.connect(str(temporary))
    try:
        connection.execute("PRAGMA disable_progress_bar")
        connection.execute((config.SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        connection.execute("BEGIN TRANSACTION")
        insert(connection, "meta_language", [
            {"lang": "hy", "name_en": "Armenian", "name_native": "Հայերեն"},
            {"lang": "en", "name_en": "English", "name_native": "English"},
            {"lang": "ru", "name_en": "Russian", "name_native": "Русский"},
        ])
        insert(connection, "meta_page", read_json(config.CATALOG_DIR / "pages.json", []))
        translations = translation_map()
        documents = read_json(config.CATALOG_DIR / "documents.json", [])
        for record in documents:
            for lang in ("en", "ru"):
                record[f"title_{lang}"] = translated(translations, record["title_hy"], lang)
        insert(connection, "meta_document", documents)
        document_by_id = {record["document_id"]: record for record in documents}
        load_document_issues(connection, set(document_by_id))
        dimensions = load_dimensions(connection)
        files = read_json(config.CATALOG_DIR / "files.json", [])
        files.sort(key=lambda record: (document_by_id[record["document_id"]]["reference_year"],
                                       document_by_id[record["document_id"]]["source_sequence"]))
        for index, file in enumerate(files, 1):
            metadata = process_file(connection, file, document_by_id[file["document_id"]], dimensions)
            insert(connection, "meta_file", [metadata])
            log.info("[%d/%d] loaded %s: %d observations", index, len(files), file["file_id"], metadata["observation_count"])
        insert(connection, "translation", [{
            "text_id": record["text_id"], "hy": source_text, "en": record.get("en") or None,
            "ru": record.get("ru") or None, "method": record.get("method") or None,
            "reviewed": boolean(record.get("reviewed")),
        } for source_text, record in sorted(translations.items())])
        connection.execute((config.SQL_DIR / "views.sql").read_text(encoding="utf-8"))
        connection.execute((config.SQL_DIR / "qc.sql").read_text(encoding="utf-8"))
        add_translation_qc(connection, strict_translations)
        errors = connection.execute("SELECT check_name, details FROM qc_summary WHERE status = 'ERROR'").fetchall()
        counts = dict(connection.execute("SELECT check_name, details FROM qc_summary").fetchall())
        connection.execute("COMMIT")
        connection.close()
        if errors:
            temporary.unlink(missing_ok=True)
            raise RuntimeError(f"Database quality checks failed: {errors}")
        temporary.replace(config.DUCKDB_PATH)
        log.info("Built %s: %s", config.DUCKDB_PATH, counts.get("market_observations"))
    except Exception:
        if connection:
            connection.close()
        temporary.unlink(missing_ok=True)
        raise


def finalize_translations() -> None:
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError("Build the database first")
    temporary = config.DATA_DIR / "arm_property_reports.finalizing.building.duckdb"
    temporary.unlink(missing_ok=True)
    shutil.copy2(config.DUCKDB_PATH, temporary)
    connection = duckdb.connect(str(temporary))
    try:
        translations = translation_map()
        connection.execute("BEGIN TRANSACTION")
        connection.execute("DELETE FROM translation")
        insert(connection, "translation", [{
            "text_id": record["text_id"], "hy": source_text, "en": record.get("en") or None,
            "ru": record.get("ru") or None, "method": record.get("method") or None,
            "reviewed": boolean(record.get("reviewed")),
        } for source_text, record in sorted(translations.items())])
        documents = connection.execute("SELECT document_id, title_hy FROM meta_document").fetchall()
        for document_id, title_hy in documents:
            connection.execute(
                "UPDATE meta_document SET title_en = ?, title_ru = ? WHERE document_id = ?",
                [translated(translations, title_hy, "en"), translated(translations, title_hy, "ru"), document_id],
            )
        connection.execute("DELETE FROM qc_summary")
        connection.execute((config.SQL_DIR / "qc.sql").read_text(encoding="utf-8"))
        add_translation_qc(connection, strict=True)
        errors = connection.execute("SELECT check_name, details FROM qc_summary WHERE status = 'ERROR'").fetchall()
        if errors:
            raise RuntimeError(f"Database quality checks failed: {errors}")
        connection.execute("COMMIT")
        connection.close()
        temporary.replace(config.DUCKDB_PATH)
        log.info("Finalized translations: %d persistent records", len(translations))
    except Exception:
        connection.close()
        temporary.unlink(missing_ok=True)
        raise


def print_qc() -> None:
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError("Build the database first")
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    rows = connection.execute("SELECT check_name, status, details FROM qc_summary ORDER BY check_name").fetchall()
    connection.close()
    for name, status, details in rows:
        print(f"{status:5} {name:32} {details}")
    if any(status == "ERROR" for _, status, _ in rows):
        raise RuntimeError("Database has failed quality checks")
