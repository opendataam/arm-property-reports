import gzip
import json
import logging
import re
from concurrent.futures import ProcessPoolExecutor, as_completed

import pymupdf

from . import config
from .ocr import MODELS, ensure_models, lines_from_words, ocr_pixmap, version
from .utils import clean_text, read_json, sha256_file, stable_id, utc_now

log = logging.getLogger(__name__)
EXTRACTION_VERSION = 1


def compact_matrix(matrix: list[list[str]]) -> tuple[list[list[str]], list[int], list[int]]:
    rows = [index for index, row in enumerate(matrix) if any(clean_text(cell) for cell in row)]
    columns = [index for index in range(max((len(row) for row in matrix), default=0)) if any(clean_text(row[index]) for row in matrix)]
    return [[matrix[row][column] for column in columns] for row in rows], rows, columns


def clean_ocr_cell(value: str) -> str:
    value = clean_text(value)
    value = re.sub(r"(?:^|\s)\|(?=\s|$)", " ", value)
    value = re.sub(r"^\|\s*", "", value)
    return clean_text(value)


def table_heading(lines: list[dict], bbox: list[float]) -> str | None:
    candidates = [
        line for line in lines
        if line["bbox"][3] <= bbox[1] + 3 and bbox[1] - line["bbox"][3] < 100 and line["text"]
    ]
    if not candidates:
        return None
    nearest = max(candidates, key=lambda line: line["bbox"][3])
    text = nearest["text"]
    if re.search(r"Աղյուսակ|աղյուսակ|Տեսակ|Գործարք|Գույք|Վարչական|Համայնք|Գին|Բնակարան", text):
        return text
    return None


def extract_table(file_id: str, page, table, table_index: int, page_lines: list[dict]) -> dict:
    native = [[clean_ocr_cell(cell) for cell in row] for row in table.extract()]
    row_count = table.row_count
    column_count = table.col_count
    bbox = [round(float(value), 3) for value in table.bbox]
    scale = 4.0
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=pymupdf.Rect(table.bbox), alpha=False)
    words = ocr_pixmap(pixmap, pymupdf.Rect(table.bbox), scale)
    ocr = [["" for _ in range(column_count)] for _ in range(row_count)]
    confidence = [[None for _ in range(column_count)] for _ in range(row_count)]
    cell_words = [[[] for _ in range(column_count)] for _ in range(row_count)]
    bboxes = [[None for _ in range(column_count)] for _ in range(row_count)]
    rectangles = []
    for row_index, row in enumerate(table.rows):
        for column_index, cell in enumerate(row.cells):
            if cell is None:
                continue
            rect = pymupdf.Rect(cell)
            bboxes[row_index][column_index] = [round(float(value), 3) for value in cell]
            rectangles.append((row_index, column_index, rect))
    unmatched = 0
    for word in words:
        x0, y0, x1, y1 = word["bbox"]
        center = ((x0 + x1) / 2, (y0 + y1) / 2)
        matches = [(row, column) for row, column, rect in rectangles if rect.contains(center)]
        if not matches:
            unmatched += 1
            continue
        row, column = matches[0]
        cell_words[row][column].append(word)
    for row in range(row_count):
        for column in range(column_count):
            members = sorted(cell_words[row][column], key=lambda word: (word["line"], word["bbox"][0]))
            ocr[row][column] = clean_ocr_cell(" ".join(word["text"] for word in members))
            if members:
                confidence[row][column] = round(sum(word["confidence"] for word in members) / len(members), 2)
    raw = []
    for row in range(row_count):
        raw_row = []
        for column in range(column_count):
            native_text = native[row][column] if row < len(native) and column < len(native[row]) else ""
            ocr_text = ocr[row][column]
            raw_row.append(native_text or ocr_text)
        raw.append(raw_row)
    return {
        "table_id": stable_id("table", file_id, page.number + 1, table_index),
        "table_index": table_index,
        "bbox": bbox,
        "title_hy": table_heading(page_lines, bbox),
        "row_count": row_count,
        "column_count": column_count,
        "native": native,
        "ocr": ocr,
        "raw": raw,
        "confidence": confidence,
        "bboxes": bboxes,
        "ocr_word_count": len(words),
        "ocr_unmatched_words": unmatched,
    }


def extraction_provenance() -> dict:
    return {
        "pymupdf_version": pymupdf.VersionBind,
        "tesseract_version": version(),
        "ocr_models": {
            lang: sha256_file(config.TESSDATA_DIR / f"{lang}.traineddata")
            for lang in MODELS
        },
    }


def extract_file(record: dict, provenance: dict | None = None) -> dict:
    path = config.ROOT / record["local_path"]
    output = config.EXTRACTED_DIR / f"{record['file_id']}.json.gz"
    provenance = provenance or extraction_provenance()
    result = {
        "extraction_version": EXTRACTION_VERSION,
        "file_id": record["file_id"],
        "sha256": record["sha256"],
        "extracted_at": utc_now(),
        **provenance,
        "status": "ok",
        "errors": [],
        "pages": [],
    }
    with pymupdf.open(path) as document:
        result["page_count"] = len(document)
        result["pdf_metadata"] = {key: value for key, value in document.metadata.items() if value}
        for page in document:
            scale = 3.0
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
            words = ocr_pixmap(pixmap, pymupdf.Rect(page.rect), scale)
            lines = lines_from_words(words)
            tables = []
            try:
                found = page.find_tables(strategy="lines")
            except Exception as error:  # noqa: BLE001 - retain OCR and report incomplete table extraction
                log.warning("%s page %d table detection: %s", record["file_id"], page.number + 1, error)
                result["errors"].append({
                    "page_number": page.number + 1,
                    "table_index": None,
                    "stage": "detection",
                    "error": str(error),
                })
            else:
                for table_index, table in enumerate(found.tables):
                    try:
                        if table.row_count >= 2 and table.col_count >= 2:
                            tables.append(extract_table(record["file_id"], page, table, table_index, lines))
                    except Exception as error:  # noqa: BLE001 - isolate a malformed table and retain the rest
                        log.warning("%s page %d table %d: %s", record["file_id"], page.number + 1, table_index + 1, error)
                        result["errors"].append({
                            "page_number": page.number + 1,
                            "table_index": table_index + 1,
                            "stage": "extraction",
                            "error": str(error),
                        })
            result["pages"].append({
                "page_number": page.number + 1,
                "width": round(page.rect.width, 3),
                "height": round(page.rect.height, 3),
                "rotation": page.rotation,
                "native_text": page.get_text("text", sort=True),
                "lines": lines,
                "words": words,
                "tables": tables,
            })
    if result["errors"]:
        result["status"] = "partial"
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".tmp")
    with gzip.open(temporary, "wt", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, separators=(",", ":"))
    temporary.replace(output)
    return {
        "file_id": record["file_id"],
        "status": result["status"],
        "page_count": result["page_count"],
        "table_count": sum(len(page["tables"]) for page in result["pages"]),
        "word_count": sum(len(page["words"]) for page in result["pages"]),
        "local_path": str(output.relative_to(config.ROOT)),
    }


def cache_matches(cached: dict, record: dict, provenance: dict) -> bool:
    return (
        cached.get("sha256") == record["sha256"]
        and cached.get("extraction_version") == EXTRACTION_VERSION
        and cached.get("status") == "ok"
        and all(cached.get(key) == value for key, value in provenance.items())
    )


def extract_all(workers: int = 4, force: bool = False) -> None:
    ensure_models()
    provenance = extraction_provenance()
    files = read_json(config.CATALOG_DIR / "files.json", [])
    pending = []
    for record in files:
        path = config.ROOT / record["local_path"]
        output = config.EXTRACTED_DIR / f"{record['file_id']}.json.gz"
        if not path.exists() or not record.get("sha256"):
            raise FileNotFoundError(f"Source PDF is missing: {path}; run fetch first")
        if sha256_file(path) != record["sha256"]:
            raise ValueError(f"SHA-256 changed for {path}")
        if output.exists() and not force:
            try:
                with gzip.open(output, "rt", encoding="utf-8") as stream:
                    cached = json.load(stream)
                if cache_matches(cached, record, provenance):
                    continue
            except (OSError, json.JSONDecodeError):
                pass
        pending.append(record)
    log.info("Extraction: %d cached, %d pending, %d workers", len(files) - len(pending), len(pending), workers)
    errors = []
    with ProcessPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(extract_file, record, provenance): record for record in pending}
        for index, future in enumerate(as_completed(futures), 1):
            record = futures[future]
            try:
                result = future.result()
                log.info("[%d/%d] %s: %d pages, %d tables", index, len(pending), record["file_id"], result["page_count"], result["table_count"])
            except Exception as error:  # noqa: BLE001 - process all documents before reporting failures
                errors.append((record["file_id"], str(error)))
                log.error("[%d/%d] %s: %s", index, len(pending), record["file_id"], error)
    if errors:
        raise RuntimeError(f"Extraction failed for {len(errors)} files: {errors}")
