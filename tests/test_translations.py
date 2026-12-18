import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from arm_property_reports import translations
from arm_property_reports.utils import stable_id


class TranslationTests(unittest.TestCase):
    def test_override_is_not_persisted_and_review_flag_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            labels = root / "labels.csv"
            overrides = root / "overrides.csv"
            source = "Ընդամենը"
            other = "Բնակարան"
            stored = {
                source: {
                    "text_id": stable_id("text", source),
                    "hy": source,
                    "en": "Total",
                    "ru": "Итого",
                    "method": "google_en+google_ru",
                    "reviewed": "false",
                }
            }
            with (
                patch.object(translations, "LABELS_PATH", labels),
                patch.object(translations, "OVERRIDES_PATH", overrides),
                patch.object(translations, "required_texts", return_value=[source, other]),
                patch.object(translations, "Client", return_value=object()),
                patch(
                    "arm_property_reports.translations.translate_many",
                    side_effect=lambda client, texts, lang: [f"{lang} translation" for _ in texts],
                ),
            ):
                translations.write_labels(stored)
                with overrides.open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=translations.FIELDS)
                    writer.writeheader()
                    writer.writerow({
                        "text_id": "",
                        "hy": source,
                        "en": "Overall",
                        "ru": "Всего",
                        "method": "curated",
                        "reviewed": "false",
                    })
                translations.translate()
                persisted = translations.read_csv(labels)
                self.assertEqual(persisted[source]["en"], "Total")
                self.assertEqual(persisted[other]["en"], "en translation")
                self.assertEqual(persisted[other]["ru"], "ru translation")
                effective = translations.translation_map()[source]
                self.assertEqual(effective["en"], "Overall")
                self.assertEqual(effective["method"], "curated")
                self.assertEqual(effective["reviewed"], "false")
                overrides.unlink()
                self.assertEqual(translations.translation_map()[source]["en"], "Total")


if __name__ == "__main__":
    unittest.main()
