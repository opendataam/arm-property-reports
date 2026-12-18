import csv
import io
import logging
import os
import shutil
import subprocess

from . import config
from .http import Client
from .utils import clean_text, sha256_bytes, sha256_file, utc_now, write_json

log = logging.getLogger(__name__)
MODEL_REVISION = "87416418657359cb625c412a48b6e1d6d41c29bd"
MODEL_URL = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/{revision}/{lang}.traineddata"
MODELS = {"hye": "Armenian", "eng": "English"}
MODEL_SHA256 = {
    "hye": "b701d0d95799a716143dedb0197504e56f27a1bb133d6607ff5778c6988cb67c",
    "eng": "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2",
}


def ensure_models(client: Client | None = None) -> None:
    if not shutil.which("tesseract"):
        raise RuntimeError("Tesseract is required: brew install tesseract on macOS or apt install tesseract-ocr on Debian/Ubuntu")
    client = client or Client()
    config.TESSDATA_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    for lang, name in MODELS.items():
        path = config.TESSDATA_DIR / f"{lang}.traineddata"
        valid = path.exists() and sha256_file(path) == MODEL_SHA256[lang]
        if path.exists() and not valid:
            log.warning("OCR model checksum changed, downloading %s again", path)
        url = MODEL_URL.format(revision=MODEL_REVISION, lang=lang)
        if not valid:
            response = client.get(url)
            if sha256_bytes(response.content) != MODEL_SHA256[lang]:
                raise ValueError(f"OCR model SHA-256 does not match the pinned {lang} model")
            temporary = path.with_suffix(".part")
            temporary.write_bytes(response.content)
            temporary.replace(path)
        manifest.append({
            "lang": lang,
            "name": name,
            "url": url,
            "revision": MODEL_REVISION,
            "size_bytes": path.stat().st_size,
            "sha256": sha256_file(path),
            "fetched_at": utc_now(),
        })
    write_json(config.CATALOG_DIR / "ocr_models.json", manifest)
    log.info("Tesseract models ready: %s", ", ".join(MODELS))


def version() -> str:
    result = subprocess.run(["tesseract", "--version"], capture_output=True, text=True, check=True)
    return result.stdout.splitlines()[0]


def ocr_pixmap(pixmap, clip, scale: float) -> list[dict]:
    command = [
        "tesseract", "stdin", "stdout",
        "--tessdata-dir", str(config.TESSDATA_DIR),
        "-l", "hye+eng",
        "--psm", "3",
        "-c", "tessedit_create_tsv=1",
    ]
    environment = dict(os.environ, OMP_THREAD_LIMIT="1")
    result = subprocess.run(
        command,
        input=pixmap.tobytes("png"),
        capture_output=True,
        check=True,
        timeout=180,
        env=environment,
    )
    rows = csv.DictReader(io.StringIO(result.stdout.decode("utf-8")), delimiter="\t")
    words = []
    for row in rows:
        text = clean_text(row.get("text"))
        if not text:
            continue
        left = int(row["left"]) / scale + clip.x0
        top = int(row["top"]) / scale + clip.y0
        right = left + int(row["width"]) / scale
        bottom = top + int(row["height"]) / scale
        words.append({
            "text": text,
            "bbox": [round(left, 3), round(top, 3), round(right, 3), round(bottom, 3)],
            "confidence": round(float(row["conf"]), 2),
            "line": [int(row["block_num"]), int(row["par_num"]), int(row["line_num"])],
        })
    return words


def lines_from_words(words: list[dict]) -> list[dict]:
    groups = {}
    for word in words:
        groups.setdefault(tuple(word["line"]), []).append(word)
    lines = []
    for index, (_, members) in enumerate(sorted(groups.items())):
        members = sorted(members, key=lambda word: word["bbox"][0])
        boxes = [word["bbox"] for word in members]
        lines.append({
            "block_index": index,
            "bbox": [
                round(min(box[0] for box in boxes), 3),
                round(min(box[1] for box in boxes), 3),
                round(max(box[2] for box in boxes), 3),
                round(max(box[3] for box in boxes), 3),
            ],
            "text": clean_text(" ".join(word["text"] for word in members)),
            "confidence": round(sum(word["confidence"] for word in members) / len(members), 2),
        })
    return lines
