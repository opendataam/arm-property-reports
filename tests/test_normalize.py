import unittest

from arm_property_reports.catalog import parse_period
from arm_property_reports.normalize import (
    canonical_geography_label,
    geography,
    inherit_table_context,
    observation_period,
    parse_number,
    select_cell,
    supplement_table_ocr,
)


class NormalizeTests(unittest.TestCase):
    def test_parse_number_preserves_decimal_and_grouping(self):
        self.assertEqual(parse_number("1 234,50"), 1234.5)
        self.assertEqual(parse_number("18,5%"), 18.5)
        self.assertEqual(parse_number("125-"), -125)

    def test_numeric_conflict_preserves_both_layers(self):
        result = select_cell("12,5", "12,6")
        self.assertTrue(result["numeric_conflict"])
        self.assertEqual(result["value_number"], 12.5)
        self.assertEqual(result["native_value_number"], 12.5)
        self.assertEqual(result["ocr_value_number"], 12.6)

    def test_parse_year_to_date_period(self):
        result = parse_period("հունվար - սեպտեմբեր 2024")
        self.assertEqual(result["period_type"], "ytd")
        self.assertEqual(result["period_start_month"], 1)
        self.assertEqual(result["period_end_month"], 9)

    def test_observation_period_uses_explicit_source_context(self):
        document = {
            "reference_year": 2024,
            "period_type": "year",
            "period_start_month": 1,
            "period_end_month": 12,
        }
        result = observation_period("2023 թ. հունվար", document)
        self.assertEqual(result, (2023, "month", 1, 1, "source_context"))

    def test_observation_period_rejects_future_ocr_year(self):
        document = {
            "reference_year": 2024,
            "period_type": "month",
            "period_start_month": 6,
            "period_end_month": 6,
        }
        result = observation_period("2099", document)
        self.assertEqual(result[:5], (2024, "month", 6, 6, "report_period+invalid_source_year"))

    def test_city_wins_over_parent_marz(self):
        records = [
            {"geography_code": "aragatsotn", "name_hy": "Արագածոտն", "level": "marz"},
            {"geography_code": "ashtarak", "name_hy": "Աշտարակ", "level": "community"},
        ]
        label = canonical_geography_label("Արագածոտն | Աշտարակ", records)
        document = {"report_family": "market"}
        self.assertEqual(geography(label, "մարզերի քաղաքներում", document, records), "ashtarak")

    def test_ocr_alias_recovers_sevan(self):
        records = [
            {"geography_code": "gegharkunik", "name_hy": "Գեղարքունիք", "level": "marz"},
            {"geography_code": "sevan", "name_hy": "Սևան", "level": "community"},
        ]
        label = canonical_geography_label("Գեղարքունիք | Սնան", records)
        self.assertEqual(label, "Գեղարքունիք | Սևան")
        self.assertEqual(geography(label, "քաղաքներում", {"report_family": "market"}, records), "sevan")

    def test_city_context_disambiguates_duplicate_marz_name(self):
        records = [
            {"geography_code": "ararat", "name_hy": "Արարատ", "level": "marz"},
            {"geography_code": "ararat_city", "name_hy": "Արարատ", "level": "community"},
        ]
        result = geography("Արարատ", "մարզերի քաղաքներում", {"report_family": "market"}, records)
        self.assertEqual(result, "ararat_city")

    def test_ambiguous_context_does_not_create_geography(self):
        records = [
            {"geography_code": "vayots_dzor", "name_hy": "Վայոց ձոր", "level": "marz"},
            {"geography_code": "aragatsotn", "name_hy": "Արագածոտն", "level": "marz"},
        ]
        context = "Վայոց ձոր և Արագածոտն մարզերում"
        self.assertIsNone(geography("Անհայտ", context, {"report_family": "market"}, records))

    def test_ocr_month_label_wins_over_native_year(self):
        result = select_cell("2026", "2026 թվականի մայիս")
        self.assertEqual(result["raw_text"], "2026 թվականի մայիս")
        self.assertIsNone(result["value_number"])

    def test_continuation_inherits_context_and_headers(self):
        previous = {
            "table_id": "previous",
            "column_count": 2,
            "bbox": [0, 500, 100, 800],
            "title_hy": "Աղյուսակ",
            "context_hy": "միջին գին 1մշ",
            "_normalized_headers": ["Քաղաքը", "2026 թվականի մայիս"],
        }
        table = {
            "table_id": "next",
            "column_count": 2,
            "bbox": [0, 30, 100, 700],
            "title_hy": None,
        }
        page = {"page_number": 2, "height": 842}
        previous_page = {"page_number": 1, "height": 842}
        self.assertTrue(inherit_table_context(table, previous, page, previous_page))
        self.assertEqual(table["inherited_headers"], previous["_normalized_headers"])
        self.assertEqual(table["continuation_from_table_id"], "previous")

    def test_page_ocr_recovers_empty_table_cell(self):
        table = {
            "row_count": 1,
            "column_count": 2,
            "bbox": [0, 0, 200, 50],
            "ocr": [["Ավան միջին", ""]],
            "confidence": [[90, None]],
            "bboxes": [[[0, 0, 100, 50], [100, 0, 200, 50]]],
        }
        words = [{"text": "533,000", "bbox": [120, 10, 180, 20], "confidence": 95, "line": [1, 1, 1]}]
        self.assertEqual(supplement_table_ocr(table, words), 1)
        self.assertEqual(table["ocr"][0][1], "533,000")


if __name__ == "__main__":
    unittest.main()
