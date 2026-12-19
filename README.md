# Armenia real-estate market reports

**English** | [Հայերեն](README.hy.md) | [Русский](README.ru.md)

A reproducible collector, OCR/table extraction pipeline and trilingual [DuckDB](https://duckdb.org/) database for the real-estate market analysis reports published by the [Cadastre Committee of the Republic of Armenia](https://cadastre.gov.am/շուկայի-վերլուծություն).

The snapshot contains **467 PDF publications (2003–October 2026), 16,036 pages and 2.39 GB of original files**: 461 general market reports, four new-apartment studies and two individual-house studies. Monthly, quarterly, half-year, year-to-date and annual publications are included. The English/Russian catalogue endpoints have no translated report list; source PDFs are Armenian.

The built database contains **1,291,496 numeric observations, 5,415,901 table cells and 3,977,558 positioned OCR words**. All **52,974 required Armenian strings** have English and Russian translations.

## Deliverables

- `data/arm_property_reports.duckdb` — working trilingual database;
- `data/raw/` — original HTML and all PDF files;
- `data/catalog/` — source URLs, periods, original filenames, byte sizes, SHA-256 checksums and curated source defects (`document_issues.csv`);
- `data/extracted/` — cached, checksum-linked OCR output (generated locally and ignored by git);
- `data/translations/` — persistent Armenian–English–Russian translation memory and manual overrides;
- `data/parquet/` — every table/view as Parquet plus a verification manifest;
- `data/arm_property_reports.duckdb.zst` — compressed, checksummed DuckDB snapshot;
- `docs/en/`, `docs/hy/`, `docs/ru/` — documentation, inventories, data dictionaries and executed notebooks.

## Download the data

Large data files are not stored in Git. Each [GitHub release](https://github.com/opendataam/arm-property-reports/releases) contains the compressed DuckDB database, the Parquet export, all original HTML/PDF sources (split into parts below GitHub's 2 GiB asset limit), the offline rebuild cache with OCR output, models, translations, catalogue and dimensions, and `SHA256SUMS.txt`:

```bash
gh release download --repo opendataam/arm-property-reports --dir release
cd release && sha256sum -c SHA256SUMS.txt
```

The release notes show how to restore each archive into `data/`. `make decompress` then restores the working database from `data/arm_property_reports.duckdb.zst`.

## Build

Python 3.11+, Tesseract, `make` and `zstd` are required. On macOS, install system tools with `brew install tesseract zstd`. `make install` uses `uv sync --frozen` when `uv` is available and the pinned `requirements.lock` otherwise. After intentional dependency changes, regenerate both lock files with `make lock`.

```bash
make install
make all
make qc
```

`make all` runs catalogue → download → local OCR models → extraction → initial database → translation → strict final database → documentation → notebooks → snapshots → QC. The full first OCR run is time-consuming; subsequent runs reuse caches keyed by PDF checksums, extractor schema, OCR model hashes and tool versions.

The translation step uses the public Google Translate endpoint for missing labels, without credentials, and saves results in `data/translations/labels.csv`. Translations are marked as machine-generated unless manually reviewed. Add curated terminology to `data/translations/overrides.csv`.

For offline rebuilds from the collected extraction cache:

```bash
make build
make translate OFFLINE=1
make build-final
make docs
```

To restore the ready-made database instead of rebuilding:

```bash
make decompress
make qc
```

`make decompress` refuses to overwrite an existing working database. `make clean` removes only working DuckDB files.

## Query

```sql
SELECT observation_year, geography_en, row_label_en, column_label_en,
       value, unit_en, page_number, source_url
FROM v_market_observation_latest
WHERE measure_code = 'average_price_sqm'
ORDER BY observation_year DESC, geography_en
LIMIT 50;
```

Every observation can be traced to its PDF, page, table and cell. `v_latest_document` and `v_market_observation_latest` remove repeated editions and curated source defects; `v_document` and `v_market_observation` retain all of them.

## Jupyter notebooks

- [English notebook](docs/en/examples.ipynb)
- [Հայերեն նոթբուք](docs/hy/examples.ipynb)
- [Русская тетрадь](docs/ru/examples.ipynb)

Each contains catalogue coverage, trilingual titles, numeric observations, transactions, geography, prices, special report families, translation search, OCR/chart data, quality checks and source-cell lineage. Outputs are saved in the notebooks.

```bash
make notebook          # execute all three without a browser
make lab LANG=en       # open JupyterLab; LANG=hy or LANG=ru is also supported
```

`make lab` supports native Windows and WSL. It invokes Jupyter through the virtual environment's Python, avoiding platform-specific entry-point launchers. If `.venv` is missing or was created on the other platform, it is recreated automatically with locked dependencies. Additional options can be passed as `LAB_ARGS`, for example `make lab LAB_ARGS=--no-browser`.

## Repository layout

```
├── Makefile
├── pyproject.toml
├── src/arm_property_reports/
│   ├── catalog.py       source pages, assets and reporting periods
│   ├── fetch.py         resumable PDF downloads and checksums
│   ├── ocr.py           local Armenian/English Tesseract models and TSV OCR
│   ├── extract.py       page words/lines and high-resolution table OCR
│   ├── normalize.py     cell values, periods, labels and curated classifications
│   ├── translations.py  persistent batched hy/en/ru translation memory
│   ├── build.py         atomic DuckDB rebuild and quality checks
│   ├── docs.py          inventories and data dictionaries
│   └── snapshot.py      verified Parquet and ZStandard snapshots
├── sql/                 schema, analytical views and QC
├── data/dimensions/     curated multilingual codebooks
├── scripts/             shared notebook generation and execution
└── docs/                English, Armenian and Russian documentation/notebooks
```

## Important caveats

- Original PDFs are authoritative. Native text and OCR text are both retained, with confidence and numeric-conflict flags.
- Values retain published units; no implicit scaling is applied. Percentages are percentage points (`18.5` means 18.5%).
- Table observations are normalized. Chart/map numbers are preserved as positioned OCR words in `raw_word`, not promoted to table facts.
- Titles, captions and meaningful labels are translated; full narrative and table context remain Armenian.
- Geography/property/transaction/measure tags are conservative derived classifications, not official machine-readable codes. `other` and `unknown` indicate uncertainty.
- A monthly report can contain previous-period columns and revisions. Use the `*_latest` views for the latest publication editions and inspect `classification_method` for inherited periods.
- The source page serves the first-quarter 2026 PDF under the first-half 2026 title as well. That entry is recorded in `data/catalog/document_issues.csv` and left out of the `*_latest` views; its tables are first-quarter figures.
- The mapping of `geography_code` to Yerevan districts, towns and enlarged communities, with codes shared by the other Open Data Armenia repositories, is kept in [arm-territories](https://github.com/opendataam/arm-territories) (`data/links/arm-property-reports.csv`). Dastakert, Agarak and Shamlugh occur in the price tables but are not yet in `data/dimensions/geography.csv`.

## Documentation

[Sources](docs/en/sources.md) · [Database](docs/en/database.md) · [Quality](docs/en/data_quality.md) · [Geographic prices](docs/en/geographic_prices.md) · [Inventory](docs/en/inventory.md) · [Files](docs/en/files.md) · [Maintenance](docs/en/maintenance.md)

Source-data rights remain with the original publisher. No licence for repository code has been selected.
