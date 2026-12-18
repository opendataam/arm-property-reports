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

    def duplicate_file_database(self, curated: bool):
        connection = duckdb.connect(":memory:")
        connection.execute((config.SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        for document_id, period, start, end in (("quarter", "quarter", 1, 3), ("half", "half_year", 1, 6)):
            connection.execute("""
                INSERT INTO meta_document VALUES (?, 1, 'title', NULL, NULL, 2026, ?, ?, ?, 'market', TRUE,
                                                  'https://example.test', now(), now())
            """, [document_id, period, start, end])
            connection.execute("""
                INSERT INTO meta_file (file_id, document_id, source_lang, url, ext, sha256, local_path)
                VALUES (?, ?, 'hy', 'https://example.test/file.pdf', 'pdf', 'same', 'data/raw/files/file.pdf')
            """, [document_id, document_id])
        if curated:
            connection.execute("INSERT INTO meta_document_issue VALUES ('half', 'duplicate_source_file', 'quarter', TRUE, 'note')")
        connection.execute((config.SQL_DIR / "views.sql").read_text(encoding="utf-8"))
        statement = next(
            part for part in (config.SQL_DIR / "qc.sql").read_text(encoding="utf-8").split(";")
            if "'duplicate_source_files'" in part
        )
        connection.execute(statement)
        return connection

    def test_unresolved_duplicate_source_file_is_an_error(self):
        connection = self.duplicate_file_database(curated=False)
        status = connection.execute("SELECT status FROM qc_summary WHERE check_name = 'duplicate_source_files'").fetchone()[0]
        latest = connection.execute("SELECT count(*) FROM v_latest_document").fetchone()[0]
        connection.close()
        self.assertEqual((status, latest), ("ERROR", 2))

    def test_curated_duplicate_source_file_leaves_latest_views(self):
        connection = self.duplicate_file_database(curated=True)
        status = connection.execute("SELECT status FROM qc_summary WHERE check_name = 'duplicate_source_files'").fetchone()[0]
        latest = connection.execute("SELECT document_id FROM v_latest_document").fetchall()
        issue = connection.execute("SELECT source_issue FROM v_document WHERE document_id = 'half'").fetchone()[0]
        connection.close()
        self.assertEqual((status, latest, issue), ("WARN", [("quarter",)], "duplicate_source_file"))

    def test_implausible_values_are_a_warning(self):
        connection = duckdb.connect(":memory:")
        connection.execute((config.SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        rows = [
            ("a", "change_pct", "percent", 16976), ("b", "change_pct", "percent", 16.9),
            ("c", "share_pct", "percent", 671), ("d", "transaction_count", "count", -3),
            ("e", "average_price_sqm", "usd_per_sqm", 102900), ("f", "average_price_sqm", "amd_per_sqm", 525300),
        ]
        for index, (observation_id, measure, unit, value) in enumerate(rows, 1):
            connection.execute("""
                INSERT INTO market_observation (observation_id, table_id, row_num, col_num, document_id,
                                                measure_code, unit_code, value, classification_method)
                VALUES (?, 'table', ?, 1, 'document', ?, ?, ?, 'test')
            """, [observation_id, index, measure, unit, value])
        statement = next(
            part for part in (config.SQL_DIR / "qc.sql").read_text(encoding="utf-8").split(";")
            if "'implausible_values'" in part
        )
        connection.execute(statement)
        status, details = connection.execute(
            "SELECT status, details FROM qc_summary WHERE check_name = 'implausible_values'"
        ).fetchone()
        connection.close()
        self.assertEqual(status, "WARN")
        self.assertTrue(details.startswith("4 observations outside plausible ranges: 1 change_pct"), details)


if __name__ == "__main__":
    unittest.main()
