import unittest

import duckdb

from arm_property_reports import config


class BuildQualityTests(unittest.TestCase):
    def test_partial_table_extraction_is_an_error(self):
        connection = duckdb.connect(":memory:")
        connection.execute((config.SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        connection.execute("""
            INSERT INTO meta_file (
                file_id, document_id, source_lang, url, ext, local_path,
                extraction_status, extraction_error_count
            ) VALUES ('file', 'document', 'hy', 'https://example.test/file.pdf', 'pdf',
                      'data/raw/files/file.pdf', 'partial', 2)
        """)
        statement = next(
            part for part in (config.SQL_DIR / "qc.sql").read_text(encoding="utf-8").split(";")
            if "'table_extraction_errors'" in part
        )
        connection.execute(statement)
        result = connection.execute(
            "SELECT status, details FROM qc_summary WHERE check_name = 'table_extraction_errors'"
        ).fetchone()
        connection.close()
        self.assertEqual(result, ("ERROR", "2 table detection/extraction errors in 1 files"))

    def test_parent_geography_conflict_is_a_warning(self):
        connection = duckdb.connect(":memory:")
        connection.execute((config.SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        connection.execute("""
            INSERT INTO dim_geography VALUES
                ('aragatsotn', 'armenia', 'marz', 'Արագածոտն', 'Aragatsotn', 'Арагацотн'),
                ('ashtarak', 'aragatsotn', 'community', 'Աշտարակ', 'Ashtarak', 'Аштарак');
            INSERT INTO market_observation (
                observation_id, table_id, row_num, col_num, document_id, row_label_hy,
                geography_code, measure_code, unit_code, value, classification_method
            ) VALUES ('observation', 'table', 1, 1, 'document', 'Արագածոտն | Աշտարակ',
                      'aragatsotn', 'average_price_sqm', 'unknown_per_sqm', 1, 'test');
        """)
        statement = next(
            part for part in (config.SQL_DIR / "qc.sql").read_text(encoding="utf-8").split(";")
            if "'geography_hierarchy_conflicts'" in part
        )
        connection.execute(statement)
        status = connection.execute(
            "SELECT status FROM qc_summary WHERE check_name = 'geography_hierarchy_conflicts'"
        ).fetchone()[0]
        connection.close()
        self.assertEqual(status, "WARN")


if __name__ == "__main__":
    unittest.main()
