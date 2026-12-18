# Maintenance

## Full rebuild

Install Python 3.11+, Tesseract, `zstd` and `make`. On macOS: `brew install tesseract zstd`. `make install` uses the frozen `uv.lock` with `uv`, or the pinned `requirements.lock` with pip. Run `make lock` after intentional dependency changes. `make install` recreates `.venv`; this also replaces an environment created by WSL with a native Windows one, or vice versa. `make lab` performs this setup automatically when the expected interpreter is missing. Then run:

```bash
make install
make all
```

The pipeline order is catalogue → PDF download → OCR models → extraction cache → initial DuckDB → missing translations → final DuckDB with strict translation coverage → documentation → executed notebooks → snapshots → quality checks.

Network access is needed only for `catalog`, `fetch`, missing OCR models and missing translations. `make build` and `make docs` are local operations.

## Incremental update

```bash
make catalog       # discover new assets without removing disappeared assets from existing raw files
make fetch         # verify local checksums and conditionally check sources for changes
make extract       # process only new/changed PDFs; WORKERS=4 by default
make build
make translate     # translate only missing strings and checkpoint labels.csv regularly
make build-final   # fail if any required English/Russian label is missing
make docs
make notebook
make qc
```

Use `make extract FORCE=1` only after intentionally changing the extraction algorithm. Extraction caches are keyed by PDF SHA-256, extractor schema version, OCR model hashes and PyMuPDF/Tesseract versions. Models are pinned to a specific revision and verified by SHA-256. Do not edit generated `data/extracted/*.json.gz` files by hand. Table detection/extraction failures are retained in the cache with page/table coordinates, mark the file `partial` and fail the final database QC.

## Table continuation and OCR recovery

During database build, compatible top-of-page continuation tables inherit the previous table's semantic context and column headers. Empty table cells are supplemented from saved page-level OCR without replacing existing table OCR. `qc_summary.continuation_table_context` reports continuation tables and their recovered-cell subset; total recovery across all tables is available from `sum(source_table.page_ocr_recovered_cells)`. `geography_hierarchy_conflicts` is a WARN for two-component hierarchical labels assigned to a parent despite a different specific community or district; malformed multi-geography OCR lines are excluded from that check.

## Translation review

`data/translations/labels.csv` is the persistent translation memory. It is safe to edit reviewed translations directly, but the preferred override path is `data/translations/overrides.csv`:

```csv
text_id,hy,en,ru,method,reviewed
,Ընդամենը,Total,Итого,manual_override,true
```

An override takes precedence over machine translation without being copied into `labels.csv`; removing it restores the underlying translation memory. Its `method` and `reviewed` values are preserved. Leave `text_id` blank for a new source string; the build derives the stable identifier. Do not mark machine output as reviewed without checking it. Proper names and narrative are not automatically translated.

For translation-only updates after an initial build, `arm_property_reports.build.finalize_translations()` copies the working database, refreshes translations and document titles, recalculates the complete QC suite with strict translation coverage, and atomically replaces the working file only when no ERROR remains. A normal `make build-final` still performs a complete normalization rebuild.

## Source defects

The build compares PDF checksums across catalogue entries. If several documents share one PDF, `duplicate_source_files` is an ERROR until the defect is recorded in `data/catalog/document_issues.csv` (`document_id,issue,related_document_id,exclude_from_latest,note`). A recorded document keeps all its tables and observations and appears with `source_issue` in `v_document`; with `exclude_from_latest = true` it is left out of `v_latest_document` and `v_market_observation_latest`, and the check reports WARN. The file currently records the first-half 2026 entry, whose link serves the first-quarter 2026 PDF. Re-check it after `make catalog` and remove the row once the source page is corrected.

## Quality and releases

`make qc` prints `qc_summary` and exits unsuccessfully on an ERROR. WARN rows describe retained source/extraction limitations, especially OCR confidence and numeric-layer conflicts. Inspect the source PDF before correcting a conflict.

`make snapshot` exports tables/views to Parquet and creates a checksummed ZStandard DuckDB snapshot. Publication is recoverable: an interrupted replacement restores the previous consistent Parquet/manifest/compressed set on failure or on the next `snapshot`/`decompress` run. `make decompress` restores the working database without overwriting an existing file. `make clean` removes only working DuckDB files, not sources, translations or snapshots.

Run `make lint` and `make test` for static and regression checks.

The notebooks share templates in `scripts/generate_notebooks.py`. After changing templates, run `make notebooks-generate && make notebook`; outputs are stored in all three language versions.
