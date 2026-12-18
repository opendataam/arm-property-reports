import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from arm_property_reports import config, ocr
from arm_property_reports.utils import sha256_bytes


class FakeClient:
    def __init__(self, content):
        self.content = content
        self.calls = []

    def get(self, url):
        self.calls.append(url)
        return SimpleNamespace(content=self.content)


class OcrModelTests(unittest.TestCase):
    def test_invalid_download_does_not_replace_existing_model(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tessdata = root / "tessdata"
            tessdata.mkdir()
            expected = b"valid model"
            path = tessdata / "hye.traineddata"
            path.write_bytes(b"old model")
            client = FakeClient(b"wrong model")
            with (
                patch.object(config, "TESSDATA_DIR", tessdata),
                patch.object(config, "CATALOG_DIR", root / "catalog"),
                patch.object(ocr, "MODELS", {"hye": "Armenian"}),
                patch.object(ocr, "MODEL_SHA256", {"hye": sha256_bytes(expected)}),
                patch("arm_property_reports.ocr.shutil.which", return_value="tesseract"),
                self.assertRaisesRegex(ValueError, "SHA-256"),
            ):
                ocr.ensure_models(client)
            self.assertEqual(path.read_bytes(), b"old model")

    def test_verified_model_is_downloaded_from_pinned_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            expected = b"valid model"
            client = FakeClient(expected)
            with (
                patch.object(config, "TESSDATA_DIR", root / "tessdata"),
                patch.object(config, "CATALOG_DIR", root / "catalog"),
                patch.object(ocr, "MODELS", {"hye": "Armenian"}),
                patch.object(ocr, "MODEL_SHA256", {"hye": sha256_bytes(expected)}),
                patch("arm_property_reports.ocr.shutil.which", return_value="tesseract"),
            ):
                ocr.ensure_models(client)
            self.assertIn(ocr.MODEL_REVISION, client.calls[0])
            self.assertEqual((root / "tessdata" / "hye.traineddata").read_bytes(), expected)


if __name__ == "__main__":
    unittest.main()
