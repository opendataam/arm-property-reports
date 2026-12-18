# Data quality

The original PDF is authoritative. OCR and semantic classification are derived, fallible layers. Every table cell retains native and OCR text, and every observation links to its page and cell.

Pay particular attention to `numeric_conflict`, low OCR confidence, `other` measures and `unknown` units. A warning is not evidence that the published value is wrong; it identifies where visual review is needed. Charts and unruled content are preserved as OCR words but are not normalized table facts.

## Recovery accounting and verified snapshot

`continuation_table_context` is deliberately scoped to continuation tables. In the current verified snapshot it reports 704 tables and 6,473 recovered cells. Across all source tables, 193,094 cells were recovered in 8,363 tables. The distinction can be checked directly:

```sql
SELECT count(*) FILTER (WHERE continuation_from_table_id IS NOT NULL) AS continuation_tables,
       sum(page_ocr_recovered_cells) FILTER (WHERE continuation_from_table_id IS NOT NULL)
           AS continuation_recovered_cells,
       sum(page_ocr_recovered_cells) AS all_recovered_cells,
       count(*) FILTER (WHERE page_ocr_recovered_cells > 0) AS tables_with_recovery
FROM source_table;
```

Repeated verification compared the corrected October 2026 and June 2026 values with their PDF pages, confirmed that the old Ashtarak/Aparan/Talin/Metsamor misassignments are absent, recomputed CSV and Parquet spot checks, and matched both DuckDB and compressed-snapshot SHA-256 values to the manifest. The snapshot has 1,293,520 observations, 50,986/50,986 required translations, 22 Parquet objects and no QC ERROR. All 30 regression tests pass. WARN rows below remain source/OCR review indicators rather than build failures.

<!-- GENERATED_QC -->

## Automated checks

| Check | Status | Details |
|---|---|---|
| `catalogued_documents` | **PASS** | 467 |
| `continuation_table_context` | **PASS** | 704 continuation tables; 6473 cells recovered from page OCR |
| `document_periods` | **PASS** | 0 unknown periods |
| `downloaded_pdf_files` | **PASS** | 467 files; 2386688816 bytes |
| `extracted_pdf_files` | **PASS** | 467/467 |
| `files_without_detected_tables` | **PASS** | 0 PDF files without ruled tables; OCR text and words remain available |
| `geography_hierarchy_conflicts` | **PASS** | 0 observations assigned to a parent despite a specific geography in the row label |
| `geography_tag_coverage` | **PASS** | 80.99% tagged |
| `invalid_ocr_year_fallbacks` | **WARN** | 10518 observations inherited the report period after rejecting an impossible OCR year |
| `low_confidence_observations` | **WARN** | 6910 observations with mean OCR confidence below 50 |
| `market_observations` | **PASS** | 1293520 |
| `measure_tag_coverage` | **PASS** | 68.89% classified above other |
| `numeric_layer_conflicts` | **WARN** | 26996 cells with different embedded/OCR numbers; both values retained |
| `observation_integrity` | **PASS** | 0 orphan/invalid observations |
| `observation_period_range` | **PASS** | 0 observations outside 2002 through their report year |
| `ocr_unmatched_words` | **WARN** | 6214 table-region words not assigned to a cell |
| `ocr_words_including_charts` | **PASS** | 3977558 positioned words, including chart and map labels |
| `oversized_table_matrices` | **WARN** | 43 tables above 2000 matrix cells; review table detection before analysis |
| `pdf_pages` | **PASS** | 16036 pages in this snapshot |
| `source_cells` | **PASS** | 5415901 |
| `source_tables` | **PASS** | 15940 |
| `table_extraction_errors` | **PASS** | 0 table detection/extraction errors in 0 files |
| `translation_memory` | **PASS** | 54011 persistent records |
| `trilingual_coverage` | **PASS** | 50986/50986 texts complete; 0 missing English or Russian |
