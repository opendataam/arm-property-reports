import unittest

import pandas as pd

from scripts.plot_average_price_comparisons import select_main_rows


class PriceComparisonTests(unittest.TestCase):
    def test_district_average_excludes_price_zones(self):
        frame = pd.DataFrame([
            {
                "period": pd.Timestamp("2026-10-01"),
                "geography_code": "avan",
                "geography_hy": "Ավան",
                "geography": "Аван",
                "row_label_hy": "Ավան միջին",
                "median_value": 533000.0,
                "source_cells": 1,
                "example_page": 41,
                "example_source_url": "https://example.test/source",
            },
            {
                "period": pd.Timestamp("2026-10-01"),
                "geography_code": "avan",
                "geography_hy": "Ավան",
                "geography": "Аван",
                "row_label_hy": "Ավան (Գոտի 5)",
                "median_value": 586400.0,
                "source_cells": 1,
                "example_page": 41,
                "example_source_url": "https://example.test/source",
            },
        ])
        result = select_main_rows("yerevan_district", frame)
        self.assertEqual(len(result), 1)
        self.assertEqual(result.iloc[0]["median_value"], 533000.0)
        self.assertEqual(result.iloc[0]["row_label_hy"], "Ավան միջին")


if __name__ == "__main__":
    unittest.main()
