from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PAGES_DIR = RAW_DIR / "pages"
FILES_DIR = RAW_DIR / "files"
CATALOG_DIR = DATA_DIR / "catalog"
TRANSLATIONS_DIR = DATA_DIR / "translations"
EXTRACTED_DIR = DATA_DIR / "extracted"
TESSDATA_DIR = DATA_DIR / "tessdata"
SQL_DIR = ROOT / "sql"
DUCKDB_PATH = DATA_DIR / "arm_property_reports.duckdb"
SOURCE_URL = "https://cadastre.gov.am/շուկայի-վերլուծություն"
USER_AGENT = "arm-property-reports/0.1 (public data preservation; https://cadastre.gov.am)"
HTTP_DELAY = 0.25
HTTP_RETRIES = 4
HTTP_TIMEOUT = 120
LANGUAGES = ("hy", "en", "ru")
