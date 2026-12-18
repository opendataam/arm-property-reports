import logging
import re
from pathlib import Path
from urllib.parse import unquote

from . import config
from .http import Client
from .utils import read_json, sha256_bytes, sha256_file, utc_now, write_json

log = logging.getLogger(__name__)


def original_filename(content_disposition: str | None) -> str | None:
    if not content_disposition:
        return None
    match = re.search(r"filename\*\s*=\s*(?:UTF-8|utf-8)''([^;]+)", content_disposition)
    if match:
        return unquote(match.group(1).strip('"'))
    match = re.search(r'filename\s*=\s*"([^"]+)"', content_disposition)
    return match.group(1) if match else None


def download_all(client: Client | None = None) -> None:
    client = client or Client()
    files = read_json(config.CATALOG_DIR / "files.json", [])
    if not files:
        raise RuntimeError("The file catalog is empty; run the catalog command first")
    config.FILES_DIR.mkdir(parents=True, exist_ok=True)
    errors = []
    for index, record in enumerate(files, 1):
        path = config.ROOT / record["local_path"]
        cached = False
        try:
            if path.exists() and record.get("sha256"):
                cached = sha256_file(path) == record["sha256"]
                if not cached:
                    log.warning("[%d/%d] local checksum changed, downloading %s again", index, len(files), path.name)
            headers = {}
            if cached:
                if record.get("source_last_modified"):
                    headers["If-Modified-Since"] = record["source_last_modified"]
                if record.get("source_etag"):
                    headers["If-None-Match"] = record["source_etag"]
            response = client.get(record["url"], headers=headers)
            if response.status_code == 304:
                log.info("[%d/%d] kept %s (not modified)", index, len(files), path.name)
                continue
            raw = response.content
            media_type = response.headers.get("Content-Type", "").partition(";")[0].strip().lower()
            if not raw.startswith(b"%PDF-"):
                raise ValueError(f"Expected PDF, received {media_type or 'unknown media type'}")
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix(path.suffix + ".part")
            temporary.write_bytes(raw)
            temporary.replace(path)
            record.update(
                original_filename=original_filename(response.headers.get("Content-Disposition")),
                media_type=media_type,
                ext="pdf",
                size_bytes=len(raw),
                sha256=sha256_bytes(raw),
                source_last_modified=response.headers.get("Last-Modified"),
                source_etag=response.headers.get("ETag"),
                downloaded_at=utc_now(),
            )
            write_json(config.CATALOG_DIR / "files.json", files)
            log.info("[%d/%d] downloaded %s (%d bytes)", index, len(files), path.name, len(raw))
        except Exception as error:  # noqa: BLE001 - retain completed downloads and report every failure
            errors.append((record["file_id"], str(error)))
            log.error("[%d/%d] %s: %s", index, len(files), record["file_id"], error)
            write_json(config.CATALOG_DIR / "files.json", files)
    if errors:
        raise RuntimeError(f"Failed to download {len(errors)} files: {errors}")


def local_path(record: dict) -> Path:
    return config.ROOT / record["local_path"]
