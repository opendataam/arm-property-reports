import gzip
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pymupdf

from arm_property_reports import config
from arm_property_reports.extract import cache_matches, extract_file


class FakeDocument:
    def __init__(self, page):
        self.page = page
        self.metadata = {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def __len__(self):
        return 1

    def __iter__(self):
        return iter([self.page])


class ExtractTests(unittest.TestCase):
    def test_one_table_failure_marks_cache_partial_and_keeps_other_tables(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "data" / "raw" / "files" / "doc.pdf"
            source.parent.mkdir(parents=True)
            source.write_bytes(b"%PDF-test")
            page = SimpleNamespace(
                number=0,
                rect=pymupdf.Rect(0, 0, 100, 100),
                rotation=0,
                get_pixmap=lambda **kwargs: object(),
                get_text=lambda *args, **kwargs: "",
                find_tables=lambda **kwargs: SimpleNamespace(tables=[
                    SimpleNamespace(row_count=2, col_count=2),
                    SimpleNamespace(row_count=2, col_count=2),
                ]),
            )
            record = {
                "file_id": "doc",
                "local_path": "data/raw/files/doc.pdf",
                "sha256": "abc",
            }
            provenance = {
                "pymupdf_version": "test-pymupdf",
                "tesseract_version": "test-tesseract",
                "ocr_models": {"hye": "model-hash"},
            }
            with (
                patch.object(config, "ROOT", root),
                patch.object(config, "EXTRACTED_DIR", root / "data" / "extracted"),
                patch("arm_property_reports.extract.pymupdf.open", return_value=FakeDocument(page)),
                patch("arm_property_reports.extract.ocr_pixmap", return_value=[]),
                patch("arm_property_reports.extract.lines_from_words", return_value=[]),
                patch(
                    "arm_property_reports.extract.extract_table",
                    side_effect=[{"table_id": "good"}, RuntimeError("bad table")],
                ),
            ):
                result = extract_file(record, provenance)
                cache_path = config.EXTRACTED_DIR / "doc.json.gz"
                with gzip.open(cache_path, "rt", encoding="utf-8") as stream:
                    cached = json.load(stream)
            self.assertEqual(result["status"], "partial")
            self.assertEqual(len(cached["pages"][0]["tables"]), 1)
            self.assertEqual(cached["errors"], [{
                "page_number": 1,
                "table_index": 2,
                "stage": "extraction",
                "error": "bad table",
            }])

    def test_cache_key_includes_extraction_provenance(self):
        record = {"sha256": "pdf-hash"}
        provenance = {
            "pymupdf_version": "one",
            "tesseract_version": "one",
            "ocr_models": {"hye": "one"},
        }
        cached = {
            "sha256": "pdf-hash",
            "extraction_version": 1,
            "status": "ok",
            **provenance,
        }
        self.assertTrue(cache_matches(cached, record, provenance))
        changed = {**provenance, "ocr_models": {"hye": "two"}}
        self.assertFalse(cache_matches(cached, record, changed))
        self.assertFalse(cache_matches({**cached, "status": "partial"}, record, provenance))


if __name__ == "__main__":
    unittest.main()
