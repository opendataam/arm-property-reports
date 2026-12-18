# Database

The working database is `data/arm_property_reports.duckdb`. Open it read-only with DuckDB, pandas or the supplied notebooks.

## Grain and lineage

| Object | One row represents |
|---|---|
| `meta_page` | A language version of the source catalogue page, including unavailable translations. |
| `meta_document` | A catalogue publication with its Armenian title, translated titles and reporting period. |
| `meta_document_issue` | A curated source defect of a publication, such as one PDF published under two report titles; recorded in `data/catalog/document_issues.csv`. |
| `meta_file` | The PDF behind a publication: URL, original filename, bytes, SHA-256, ETag, extraction counts/errors and OCR tool/model provenance. |
| `raw_page` | A PDF page, including the original embedded text. |
| `raw_text_line` | A visible OCR line with a bounding box and confidence. |
| `raw_word` | A visible OCR word, including chart labels and chart values. |
| `source_table` | A ruled table detected on a page, its caption, nearby Armenian context and bounding box. |
| `source_cell` | One table cell, including blanks, native text, OCR text and both numeric interpretations. |
| `market_observation` | One non-header numeric table cell with row/column context, period, unit and semantic tags. |
| `translation` | A persistent exact Armenian text with English/Russian translations, method and review status. |
| `dim_*` | Curated multilingual geography, property, transaction, measure and unit codebooks. |
| `qc_summary` | Quality checks calculated on every build. |

`file_id` currently equals `document_id` because the catalogue has one PDF per publication. They remain separate entities so a future publication can have multiple attachments. `table_id` is stable for a file/page/table position. `observation_id` additionally identifies the source row and column.

## Analytical views

- `v_document` joins publication and file metadata, including any curated `source_issue`.
- `v_latest_document` keeps one latest edition per year, period and report family and leaves out documents whose curated issue sets `exclude_from_latest`. Repeated and flagged publications remain available in `meta_document`.
- `v_source_cell` exposes cell provenance and any available translation.
- `v_market_observation` joins facts to translated labels and codebooks, source URL, page and checksum.
- `v_market_observation_latest` restricts facts to `v_latest_document`.

Use the `*_hy`, `*_en` and `*_ru` fields for multilingual output. A NULL translation is never silently replaced with a reviewed translation; raw Armenian labels remain available.

## Periods

Report fields (`report_year`, `report_period_type`, `report_start_month`, `report_end_month`) describe the publication. Observation fields describe the period inferred from the column header. If the header names a month, quarter or half-year but its year was lost (OCR or a merged header), that period is kept and the year is derived from the report: a period ending after the report period, such as December in a January report or the fourth quarter in a first-quarter report, belongs to the previous year, and `classification_method` contains `source_period+inferred_year`. When the only period named in such a header comes with an impossible number read as a year (for example a count `2087`), that period is still used and `classification_method` adds `invalid_source_year`. If no explicit period is present, the report period is inherited and `classification_method` contains `report_period`.

Percentage-change cells describe the current report period. A comparison base is not guessed: headers often place year and month in merged cells, and the two change columns can refer to different bases. Consult the source page before interpreting a particular comparison. OCR years outside 2002 through the report year are not trusted: the report period is inherited and `classification_method` contains `invalid_source_year`.

Period types are `month`, `quarter`, `half_year`, `ytd` (January through the stated month) and `year`. Months are inclusive numbers 1–12.

## Values and classification

`value` is stored exactly as published, without scaling. For example, `thousand_amd` is not multiplied by 1,000. Percent values use percentage points (`18.5` means 18.5%, not 0.185). `unknown` and `other` deliberately mark uncertain units and measures. `unknown_per_sqm` means that the area basis is explicit but the currency is absent from the table context.

Cell text is parsed conservatively. A zero integer part is always a decimal fraction (`0.125` is 0.125, not 125). Digits that remain separated by spaces after thousands-group spaces are removed (`5 5`, `9 0.0%`) are several OCR fragments and are not parsed as one number. An embedded word label such as `մակերես` or `Միջին` is never replaced by a number misread by OCR. In percentage columns, a trailing `%` read by OCR as `76`, `74`, `96` or `94` (`16.976`) is restored to `16.9`; the cell keeps its original text and OCR value, and `classification_method` contains `percent_sign_ocr_repair`. Two separator-grouped numbers in one cell (`349,200 758,850`) are not joined, and a range such as `150,000-300,000` is not a value. `N-ով ավել` and `N-ով պակաս` (N more, N fewer) are stored as `change_abs` +N and −N; otherwise a trailing hyphen remains a minus sign, because some embedded text layers print `60.6 -` for −60.6%. `qc_summary.implausible_values` counts the remaining out-of-range values for review.

Measures and units come from the column header first and from the wider table context only as a fallback. A percentage cell is always `change_pct` or `share_pct`, and a column containing negative percentages holds changes. A column headed `Միավոր` or `Քանակ` holds counts, and counts never receive a currency. An area takes its unit from its own row and column labels: `area_ha` (hectares) for `(հա)`, `area_sqm` for square metres and `area` with unit `unknown` when no unit is printed there. The currency and scale printed in a column header (`/դրամ/`, `հազ. դրամ`, `դոլար`) take precedence over the table narrative.

Geography, property, transaction and measure tags are produced by documented curated rules, not by an official machine-readable classification from the Committee. Hierarchical labels such as `marz | city` are evaluated from right to left, so a specific community or Yerevan district takes precedence over its parent marz. Duplicate city/marz names are disambiguated by city context, and ambiguous multi-geography context is not used as a fallback. Curated OCR aliases and conservative similarity matching canonicalize labels against `dim_geography`, which currently contains 72 records, including 48 communities/cities. Canonicalization keeps trailing qualifiers such as price zones `(Գոտի 6)`, `7 գոտի` and the district average `միջին`, and never matches month names or their OCR fragments to places. The untouched text remains in `source_cell`.

Not every number is an analytical observation: four-digit years and serial-number columns are excluded. All other numeric cells remain available in `source_cell`, including values that lack enough context for `market_observation`.

## Table continuation and OCR recovery

A table at the top of an adjacent page, with no caption and the same column count as a preceding bottom-of-page table, inherits that table's caption, semantic context and column headers. This preserves both the measure and historical periods. `source_table.continuation_from_table_id` records the link, and observations include `continuation_context` in `classification_method`.

Empty table cells are supplemented from saved page-level OCR words whose centres fall inside cell bounding boxes. Existing table OCR is not overwritten. `source_table.page_ocr_recovered_cells` records the count. For year cells, a textual OCR header containing both year and month takes precedence over a native year-only value so the month is not discarded.

## Charts and narrative

Chart values are retained as positioned OCR words in `raw_word`; they are not promoted to `market_observation`, because this would require chart-specific semantic mapping. Full OCR narrative is in `raw_text_line`, and embedded PDF text is in `raw_page.native_text`.

Translation covers publication titles, table captions and meaningful table/observation labels. Full narrative and `table_context_hy` remain Armenian. Machine translations are marked `google_en`/`google_ru`; only `reviewed = true` records are manually reviewed.

## Trace a value

```sql
SELECT o.value, o.row_label_hy, o.column_label_hy,
       o.page_number, o.row_num, o.col_num,
       o.source_url, o.source_sha256,
       c.native_text, c.ocr_text, c.numeric_conflict
FROM v_market_observation o
JOIN source_cell c USING (table_id, row_num, col_num)
WHERE o.observation_id = 'OBSERVATION_ID';
```

Open `source_url` at `page_number` to verify the visible source. `row_num` and `col_num` are one-based coordinates in the detected table, not Excel references.
