import unittest

from arm_property_reports.catalog import parse_period
from arm_property_reports.normalize import (
    canonical_geography_label,
    geography,
    inherit_table_context,
    measure_and_unit,
    normalize_table,
    observation_period,
    parse_number,
    parse_relative_change,
    repair_percent_sign,
    select_cell,
    supplement_table_ocr,
)

GEOGRAPHY = [
    {"geography_code": "armenia", "name_hy": "Հայաստան", "level": "country"},
    {"geography_code": "yerevan", "name_hy": "Երևան", "level": "city_marz"},
    {"geography_code": "malatia_sebastia", "name_hy": "Մալաթիա-Սեբաստիա", "level": "yerevan_district"},
    {"geography_code": "kanaker_zeitun", "name_hy": "Քանաքեռ-Զեյթուն", "level": "yerevan_district"},
    {"geography_code": "masis", "name_hy": "Մասիս", "level": "community"},
    {"geography_code": "noyemberyan", "name_hy": "Նոյեմբերյան", "level": "community"},
    {"geography_code": "kapan", "name_hy": "Կապան", "level": "community"},
    {"geography_code": "ashtarak", "name_hy": "Աշտարակ", "level": "community"},
]


def report(year=2023, period_type="quarter", start=1, end=3):
    return {"reference_year": year, "period_type": period_type, "period_start_month": start, "period_end_month": end}


class NormalizeTests(unittest.TestCase):
    def test_parse_number_preserves_decimal_and_grouping(self):
        self.assertEqual(parse_number("1 234,50"), 1234.5)
        self.assertEqual(parse_number("1 234 567"), 1234567)
        self.assertEqual(parse_number("18,5%"), 18.5)
        self.assertEqual(parse_number("125-"), -125)
        self.assertEqual(parse_number("1.250"), 1250)

    def test_parse_number_reads_zero_integer_part_as_fraction(self):
        self.assertEqual(parse_number("0.125"), 0.125)
        self.assertEqual(parse_number("0,002"), 0.002)
        self.assertEqual(parse_number("-0.476"), -0.476)
        self.assertEqual(parse_number(",5"), 0.5)

    def test_parse_number_rejects_separate_ocr_fragments(self):
        self.assertIsNone(parse_number("5 5"))
        self.assertIsNone(parse_number("2 2 5"))
        self.assertIsNone(parse_number("9 0.0%"))
        self.assertIsNone(parse_number("0. 0 0"))

    def test_parse_number_rejects_two_grouped_numbers(self):
        self.assertIsNone(parse_number("349,200 758,850"))
        self.assertIsNone(parse_number("560,000 624,994"))

    def test_relative_change_words_carry_the_sign(self):
        self.assertEqual(parse_relative_change("12-ով պակաս"), -12)
        self.assertEqual(parse_relative_change("2-ով ավել"), 2)
        self.assertEqual(parse_relative_change("1-պակաս"), -1)
        self.assertIsNone(parse_relative_change("100 քմ-ից ավելի"))
        result = select_cell("2-", "2-ով ավել")
        self.assertEqual((result["value_number"], result["raw_text"]), (2, "2-ով ավել"))
        self.assertEqual(select_cell("ով պակաս -", "13-ով պակաս")["value_number"], -13)

    def test_number_range_is_not_a_value(self):
        for native, ocr in (("300,000 -", "150,000-300,000"), ("75-100 քմ", ""), ("", "5 - 7")):
            self.assertIsNone(select_cell(native, ocr)["value_number"], (native, ocr))
        self.assertEqual(select_cell("300,000 -", "150,000-300,000")["raw_text"], "150,000-300,000")

    def test_trailing_minus_without_other_meaning_stays_negative(self):
        self.assertEqual(select_cell("21.3% -", "794 -21.3% 1,009")["value_number"], -21.3)
        self.assertEqual(select_cell("60.6 -", "-60.6%")["value_number"], -60.6)
        self.assertEqual(select_cell("12", "1-2")["value_number"], 12)

    def test_ocr_number_does_not_replace_embedded_word_label(self):
        for native, ocr in (("մակերես", "5"), ("Միջին", "2 5"), ("հա", "8"), ("(հ) մակերես", "3")):
            result = select_cell(native, ocr)
            self.assertEqual(result["raw_text"], native)
            self.assertIsNone(result["value_number"])

    def test_ocr_number_with_the_same_words_still_wins(self):
        result = select_cell("ան գամ", "3.9 անգամ")
        self.assertEqual(result["value_number"], 3.9)
        self.assertEqual(result["raw_text"], "3.9 անգամ")

    def test_percent_sign_read_as_digits_is_repaired_only_for_percentages(self):
        self.assertEqual(repair_percent_sign("16.976", "change_pct"), 16.9)
        self.assertEqual(repair_percent_sign("-4.174", "change_pct"), -4.1)
        self.assertEqual(repair_percent_sign("0.876", "share_pct"), 0.8)
        self.assertIsNone(repair_percent_sign("16.976", "transaction_count"))
        self.assertIsNone(repair_percent_sign("16.9", "change_pct"))

    def test_normalize_table_keeps_cell_and_repaired_fact_consistent(self):
        table = {
            "table_id": "table",
            "row_count": 2,
            "column_count": 2,
            "native": [["", ""], ["", ""]],
            "ocr": [["Մարզ", "փոփոխություն"], ["Երևան", "16.976"]],
            "confidence": [[90, 90], [90, 90]],
            "bboxes": [[[0, 0, 50, 10], [50, 0, 100, 10]], [[0, 10, 50, 20], [50, 10, 100, 20]]],
            "title_hy": None,
            "context_hy": "",
        }
        document = {**report(), "document_id": "document", "title_hy": "շուկա", "report_family": "market"}
        cells, observations = normalize_table(table, document, {"geography": GEOGRAPHY})
        self.assertEqual(len(observations), 1)
        observation = observations[0]
        cell = next(cell for cell in cells if (cell["row_num"], cell["col_num"]) == (2, 2))
        self.assertEqual(observation["measure_code"], "change_pct")
        self.assertEqual(observation["value"], 16.9)
        self.assertEqual(cell["value_number"], 16.9)
        self.assertEqual(cell["ocr_value_number"], 16976)
        self.assertTrue(observation["classification_method"].endswith("+percent_sign_ocr_repair"))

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

    def test_observation_period_keeps_label_period_without_year(self):
        method = "source_period+inferred_year"
        self.assertEqual(
            observation_period("թվականի | չորրորդ | եռամսյակ", report(2023, "quarter", 1, 3)),
            (2022, "quarter", 10, 12, method),
        )
        self.assertEqual(
            observation_period("թվականի | առաջին | եռամսյակ", report(2024, "quarter", 4, 6)),
            (2024, "quarter", 1, 3, method),
        )
        self.assertEqual(observation_period("թվականի փետրվար", report(2024, "month", 3, 3)), (2024, "month", 2, 2, method))
        self.assertEqual(observation_period("թվականի դեկտեմբեր", report(2024, "month", 1, 1)), (2023, "month", 12, 12, method))
        self.assertEqual(
            observation_period("երկրորդ | կիսամյակ", report(2020, "half_year", 1, 6)),
            (2019, "half_year", 7, 12, method),
        )

    def test_observation_period_ignores_stray_number_read_as_year(self):
        self.assertEqual(
            observation_period("2087 | թվականի մայիս", report(2023, "month", 6, 6)),
            (2023, "month", 5, 5, "source_period+inferred_year+invalid_source_year"),
        )
        chart_residue = "2000 1500 2019թ.չորրորդ եռամսյակ 1037 2020թ.երրորդ եռամսյակ 791"
        self.assertEqual(
            observation_period(chart_residue, report(2020, "quarter", 10, 12))[4], "report_period+invalid_source_year",
        )

    def test_observation_period_without_period_words_uses_report_period(self):
        self.assertEqual(observation_period("Քանակ", report(2024, "month", 3, 3)), (2024, "month", 3, 3, "report_period"))
        self.assertEqual(observation_period("կիսամյակ", report(2024, "quarter", 4, 6)), (2024, "quarter", 4, 6, "report_period"))

    def test_geography_canonicalization_keeps_zone_and_average_qualifiers(self):
        self.assertEqual(canonical_geography_label("Մալաթիա-Սեբաստիա (Գոտի 6)", GEOGRAPHY), "Մալաթիա-Սեբաստիա (Գոտի 6)")
        self.assertEqual(canonical_geography_label("Քանաքեռ-Ջեյթուն (Գոտի 6)", GEOGRAPHY), "Քանաքեռ-Զեյթուն (Գոտի 6)")
        self.assertEqual(canonical_geography_label("Քանաքեռ-Զեյթուն 7 գոտի", GEOGRAPHY), "Քանաքեռ-Զեյթուն 7 գոտի")
        self.assertEqual(canonical_geography_label("Քանաքեռ-Ջեյթուն միջին", GEOGRAPHY), "Քանաքեռ-Զեյթուն միջին")
        self.assertEqual(canonical_geography_label("Երնան", GEOGRAPHY), "Երևան")
        self.assertEqual(canonical_geography_label("Աշտարա", GEOGRAPHY), "Աշտարակ")
        self.assertEqual(canonical_geography_label("Մալաթիա-Սեբաստիա (Գոտի) )", GEOGRAPHY), "Մալաթիա-Սեբաստիա (Գոտի) )")
        zone = canonical_geography_label("Մալաթիա-Սեբաստիա (Գոտի 6)", GEOGRAPHY)
        self.assertEqual(geography(zone, "", {"report_family": "market"}, GEOGRAPHY), "malatia_sebastia")

    def test_footnote_number_does_not_hide_specific_community(self):
        records = [
            {"geography_code": "vayots_dzor", "name_hy": "Վայոց ձոր", "level": "marz"},
            {"geography_code": "yeghegnadzor", "name_hy": "Եղեգնաձոր", "level": "community"},
        ]
        label = canonical_geography_label("Վայոց ձոր | Եղեգնաձոր 7", records)
        self.assertEqual(label, "Վայոց ձոր | Եղեգնաձոր 7")
        self.assertEqual(geography(label, "", {"report_family": "market"}, records), "yeghegnadzor")

    def test_geography_canonicalization_leaves_months_and_fragments(self):
        for label in ("մայիս", "նոյեմբեր", "նոյեմբե", "եմբեր", "բեր", "կական", "Ընդամենը", "մայիսին", "նոյեմբերի"):
            self.assertEqual(canonical_geography_label(label, GEOGRAPHY), label)

    def test_misread_place_name_resembling_a_month_is_still_matched(self):
        self.assertEqual(canonical_geography_label("Նոյեմբերան", GEOGRAPHY), "Նոյեմբերյան")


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


class MeasureTests(unittest.TestCase):
    def test_percentage_is_never_a_count_price_or_area(self):
        context = "Գործարքների քանակ | 1 քմ միջին գին դրամ"
        self.assertEqual(measure_and_unit("12.5%", context, "2020"), ("share_pct", "percent"))
        self.assertEqual(measure_and_unit("12.5%", context, "2020", negative_percent_column=True), ("change_pct", "percent"))

    def test_column_label_decides_area_unit_and_counts(self):
        context = "Հողերի վաճառք | մակերես | 1 քմ միջին գին դրամ"
        self.assertEqual(measure_and_unit("0.75", context, "Վաճառք | Մակերեսը /հա/"), ("area_ha", "hectare"))
        self.assertEqual(measure_and_unit("0.75", context, "Վաճառք | (հ) մակերես"), ("area_ha", "hectare"))
        self.assertEqual(measure_and_unit("120", context, "Վաճառք | Մակերես (քմ)"), ("area_sqm", "sqm"))
        self.assertEqual(measure_and_unit("12", context, "Վաճառք | Մակերես"), ("area", "unknown"))
        self.assertEqual(measure_and_unit("7", context, "Ուղղակի վաճառք | Միավոր"), ("transaction_count", "count"))

    def test_column_currency_wins_over_table_context(self):
        context = "միջին գինը 1 քմ ԱՄՆ դոլար"
        self.assertEqual(measure_and_unit("61800", context, "Միջին գները /դրամ/"), ("average_price_sqm", "amd_per_sqm"))
        self.assertEqual(measure_and_unit("650", context, "Միջին գին"), ("average_price_sqm", "usd_per_sqm"))

    def test_count_is_never_given_a_currency(self):
        self.assertEqual(measure_and_unit("15", "Գործարքների քանակ | արժեքը դրամ", "Քանակ"), ("transaction_count", "count"))

    def test_relative_change_is_an_absolute_change(self):
        self.assertEqual(measure_and_unit("2-ով ավել", "գործարքների քանակ", "փոփոխումը"), ("change_abs", "count"))


if __name__ == "__main__":
    unittest.main()
