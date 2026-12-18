import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import duckdb

from arm_property_reports import config
from arm_property_reports.snapshot import decompress, publish, recover_snapshot, snapshot, snapshot_paths
from arm_property_reports.utils import write_json


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.data = self.root / "data"
        self.database = self.data / "arm_property_reports.duckdb"
        self.patches = [
            patch.object(config, "DATA_DIR", self.data),
            patch.object(config, "DUCKDB_PATH", self.database),
        ]
        for item in self.patches:
            item.start()
        self.paths = snapshot_paths()
        self.paths["parquet"].mkdir(parents=True)
        (self.paths["parquet"] / "manifest.json").write_text("old manifest", encoding="utf-8")
        self.paths["compressed"].write_bytes(b"old database")
        self.building = self.data / "parquet.building"
        self.building.mkdir()
        (self.building / "manifest.json").write_text("new manifest", encoding="utf-8")
        self.new_compressed = self.data / "arm_property_reports.duckdb.zst.tmp"
        self.new_compressed.write_bytes(b"new database")

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temporary.cleanup()

    def assert_old_snapshot_restored(self):
        self.assertEqual((self.paths["parquet"] / "manifest.json").read_text(encoding="utf-8"), "old manifest")
        self.assertEqual(self.paths["compressed"].read_bytes(), b"old database")
        self.assertFalse(self.paths["pending"].exists())
        self.assertFalse(self.paths["parquet_previous"].exists())
        self.assertFalse(self.paths["compressed_previous"].exists())

    def test_failed_publication_rolls_back_both_artifacts(self):
        original_replace = Path.replace

        def fail_new_compressed(path, target):
            if path == self.new_compressed:
                raise OSError("simulated publication failure")
            return original_replace(path, target)

        with (
            patch.object(Path, "replace", new=fail_new_compressed),
            self.assertRaisesRegex(OSError, "simulated"),
        ):
            publish(self.building, self.new_compressed)
        self.assert_old_snapshot_restored()

    def test_recovery_restores_old_snapshot_after_interrupted_publication(self):
        self.paths["parquet_previous"].mkdir(parents=True)
        self.paths["compressed_previous"].parent.mkdir(parents=True, exist_ok=True)
        (self.paths["parquet"] / "manifest.json").replace(self.paths["parquet_previous"] / "manifest.json")
        self.paths["compressed"].replace(self.paths["compressed_previous"])
        (self.building / "manifest.json").replace(self.paths["parquet"] / "manifest.json")
        self.new_compressed.replace(self.paths["compressed"])
        write_json(self.paths["pending"], {"had_parquet": True, "had_compressed": True})
        recover_snapshot()
        self.assert_old_snapshot_restored()

    def test_successful_publication_replaces_both_artifacts(self):
        publish(self.building, self.new_compressed)
        self.assertEqual((self.paths["parquet"] / "manifest.json").read_text(encoding="utf-8"), "new manifest")
        self.assertEqual(self.paths["compressed"].read_bytes(), b"new database")
        self.assertFalse(self.paths["pending"].exists())

    @unittest.skipUnless(shutil.which("zstd"), "zstd is required")
    def test_real_snapshot_roundtrip(self):
        connection = duckdb.connect(str(self.database))
        connection.execute("CREATE TABLE sample AS SELECT 42 AS value")
        connection.close()
        snapshot()
        self.database.unlink()
        decompress()
        connection = duckdb.connect(str(self.database), read_only=True)
        self.assertEqual(connection.execute("SELECT value FROM sample").fetchone()[0], 42)
        connection.close()


if __name__ == "__main__":
    unittest.main()
