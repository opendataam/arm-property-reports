import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from arm_property_reports import config
from arm_property_reports.fetch import download_all
from arm_property_reports.utils import read_json, sha256_bytes, write_json


class FakeClient:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.response


class FetchTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.catalog = self.root / "data" / "catalog"
        self.path = self.root / "data" / "raw" / "files" / "doc.pdf"
        self.path.parent.mkdir(parents=True)
        self.original = b"%PDF-original"
        self.path.write_bytes(self.original)
        self.record = {
            "file_id": "doc",
            "document_id": "doc",
            "url": "https://example.test/doc.pdf",
            "local_path": "data/raw/files/doc.pdf",
            "sha256": sha256_bytes(self.original),
            "source_last_modified": "Mon, 01 Jan 2024 00:00:00 GMT",
            "source_etag": '"old-etag"',
        }
        write_json(self.catalog / "files.json", [self.record])
        self.patches = [
            patch.object(config, "ROOT", self.root),
            patch.object(config, "CATALOG_DIR", self.catalog),
            patch.object(config, "FILES_DIR", self.path.parent),
        ]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temporary.cleanup()

    def test_not_modified_response_keeps_verified_file(self):
        client = FakeClient(SimpleNamespace(status_code=304, content=b"", headers={}))
        download_all(client)
        self.assertEqual(self.path.read_bytes(), self.original)
        headers = client.calls[0][1]["headers"]
        self.assertEqual(headers["If-Modified-Since"], self.record["source_last_modified"])
        self.assertEqual(headers["If-None-Match"], self.record["source_etag"])

    def test_changed_source_is_downloaded_and_catalogued(self):
        replacement = b"%PDF-replacement"
        response = SimpleNamespace(
            status_code=200,
            content=replacement,
            headers={
                "Content-Type": "application/pdf",
                "Last-Modified": "Tue, 02 Jan 2024 00:00:00 GMT",
                "ETag": '"new-etag"',
            },
        )
        client = FakeClient(response)
        download_all(client)
        self.assertEqual(self.path.read_bytes(), replacement)
        stored = read_json(self.catalog / "files.json")[0]
        self.assertEqual(stored["sha256"], sha256_bytes(replacement))
        self.assertEqual(stored["source_etag"], '"new-etag"')

    def test_corrupt_local_file_is_replaced_without_conditional_request(self):
        self.path.write_bytes(b"corrupt")
        replacement = b"%PDF-replacement"
        response = SimpleNamespace(
            status_code=200,
            content=replacement,
            headers={"Content-Type": "application/pdf"},
        )
        client = FakeClient(response)
        download_all(client)
        self.assertEqual(self.path.read_bytes(), replacement)
        self.assertEqual(client.calls[0][1]["headers"], {})


if __name__ == "__main__":
    unittest.main()
