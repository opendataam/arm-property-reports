import hashlib
import logging
import shutil
import subprocess
from pathlib import Path

import duckdb

from . import config
from .utils import read_json, sha256_file, utc_now, write_json

log = logging.getLogger(__name__)


def remove(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


def snapshot_paths() -> dict[str, Path]:
    parquet = config.DATA_DIR / "parquet"
    compressed = config.DUCKDB_PATH.with_suffix(".duckdb.zst")
    transient = config.DATA_DIR / "export" / "snapshot"
    return {
        "parquet": parquet,
        "compressed": compressed,
        "parquet_previous": config.DATA_DIR / "parquet.previous",
        "compressed_previous": transient / compressed.with_suffix(compressed.suffix + ".previous").name,
        "pending": transient / "pending.json",
    }


def recover_snapshot() -> None:
    paths = snapshot_paths()
    state = read_json(paths["pending"])
    if not state:
        return
    for name in ("parquet", "compressed"):
        current = paths[name]
        backup = paths[f"{name}_previous"]
        if backup.exists():
            remove(current)
            if backup.is_dir():
                shutil.copytree(backup, current)
            else:
                shutil.copy2(backup, current)
        elif state[f"had_{name}"]:
            if not current.exists():
                raise FileNotFoundError(f"Cannot restore missing snapshot artifact: {current}")
        else:
            remove(current)
    paths["pending"].unlink()
    remove(paths["parquet_previous"])
    remove(paths["compressed_previous"])


def publish(building: Path, temporary: Path) -> None:
    paths = snapshot_paths()
    remove(paths["parquet_previous"])
    remove(paths["compressed_previous"])
    state = {
        "had_parquet": paths["parquet"].exists(),
        "had_compressed": paths["compressed"].exists(),
    }
    write_json(paths["pending"], state)
    try:
        for name in ("parquet", "compressed"):
            if state[f"had_{name}"]:
                paths[name].replace(paths[f"{name}_previous"])
        building.replace(paths["parquet"])
        temporary.replace(paths["compressed"])
    except Exception:
        recover_snapshot()
        raise
    paths["pending"].unlink()
    remove(paths["parquet_previous"])
    remove(paths["compressed_previous"])


def objects(connection) -> list[tuple[str, str]]:
    return connection.execute("""
        SELECT table_name, 'table' FROM duckdb_tables() WHERE schema_name = 'main' AND NOT internal
        UNION ALL
        SELECT view_name, 'view' FROM duckdb_views() WHERE schema_name = 'main' AND NOT internal
        ORDER BY 1
    """).fetchall()


def quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def export_parquet(connection, building: Path) -> list[dict]:
    manifest = []
    for name, kind in objects(connection):
        path = building / f"{name}.parquet"
        relation = quote(name)
        connection.execute(f"COPY (SELECT * FROM {relation}) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)", [str(path)])
        source_count = connection.execute(f"SELECT count(*) FROM {relation}").fetchone()[0]
        exported_count = connection.execute("SELECT count(*) FROM read_parquet(?)", [str(path)]).fetchone()[0]
        difference = connection.execute("""
            SELECT count(*) FROM (
                (SELECT * FROM relation_placeholder EXCEPT ALL SELECT * FROM read_parquet(?))
                UNION ALL
                (SELECT * FROM read_parquet(?) EXCEPT ALL SELECT * FROM relation_placeholder)
            )
        """.replace("relation_placeholder", relation), [str(path), str(path)]).fetchone()[0]
        if source_count != exported_count or difference:
            raise ValueError(f"Parquet verification failed for {name}: {source_count=}, {exported_count=}, {difference=}")
        columns = [
            {"name": row[0], "type": row[1]}
            for row in connection.execute(f"DESCRIBE SELECT * FROM {relation}").fetchall()
        ]
        manifest.append({
            "object": name, "type": kind, "row_count": source_count, "columns": columns,
            "size_bytes": path.stat().st_size, "sha256": sha256_file(path),
        })
        log.info("Exported %s: %d rows", name, source_count)
    return manifest


def zstd_available() -> None:
    if not shutil.which("zstd"):
        raise RuntimeError("zstd is required: brew install zstd on macOS or apt install zstd on Debian/Ubuntu")


def verify_compressed(path: Path, expected_sha256: str) -> None:
    with subprocess.Popen(["zstd", "-d", "-c", str(path)], stdout=subprocess.PIPE) as process:
        digest = hashlib.sha256()
        while chunk := process.stdout.read(8 * 1024 * 1024):
            digest.update(chunk)
    if process.returncode != 0 or digest.hexdigest() != expected_sha256:
        raise ValueError("Compressed DuckDB verification failed")


def snapshot() -> None:
    zstd_available()
    recover_snapshot()
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError("Build the database first")
    building = config.DATA_DIR / "parquet.building"
    shutil.rmtree(building, ignore_errors=True)
    building.mkdir(parents=True)
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    try:
        manifest = export_parquet(connection, building)
    finally:
        connection.close()
    compressed = config.DUCKDB_PATH.with_suffix(".duckdb.zst")
    temporary = config.DATA_DIR / "arm_property_reports.duckdb.zst.tmp"
    subprocess.run(["zstd", "-19", "--long=27", "-f", str(config.DUCKDB_PATH), "-o", str(temporary)], check=True)
    duckdb_sha256 = sha256_file(config.DUCKDB_PATH)
    verify_compressed(temporary, duckdb_sha256)
    metadata = {
        "created_at": utc_now(),
        "duckdb": {
            "filename": config.DUCKDB_PATH.name,
            "size_bytes": config.DUCKDB_PATH.stat().st_size,
            "sha256": duckdb_sha256,
        },
        "compressed": {
            "filename": compressed.name,
            "size_bytes": temporary.stat().st_size,
            "sha256": sha256_file(temporary),
            "compression": "zstd level 19, long=27",
        },
        "objects": manifest,
    }
    write_json(building / "manifest.json", metadata)
    publish(building, temporary)
    log.info("Snapshot created: %d Parquet objects, %.1f MiB compressed DuckDB", len(manifest), compressed.stat().st_size / 1024**2)


def decompress() -> None:
    zstd_available()
    recover_snapshot()
    if config.DUCKDB_PATH.exists():
        raise FileExistsError(f"Refusing to overwrite {config.DUCKDB_PATH}; move it away or run make clean")
    compressed = config.DUCKDB_PATH.with_suffix(".duckdb.zst")
    metadata = read_json(config.DATA_DIR / "parquet" / "manifest.json")
    if not metadata:
        raise FileNotFoundError("Parquet manifest is missing")
    if sha256_file(compressed) != metadata["compressed"]["sha256"]:
        raise ValueError("Compressed snapshot SHA-256 does not match the manifest")
    temporary = config.DATA_DIR / "arm_property_reports.decompressing.duckdb"
    temporary.unlink(missing_ok=True)
    subprocess.run(["zstd", "-d", str(compressed), "-o", str(temporary)], check=True)
    if sha256_file(temporary) != metadata["duckdb"]["sha256"]:
        temporary.unlink(missing_ok=True)
        raise ValueError("Restored DuckDB SHA-256 does not match the manifest")
    temporary.replace(config.DUCKDB_PATH)
    log.info("Restored %s", config.DUCKDB_PATH)
