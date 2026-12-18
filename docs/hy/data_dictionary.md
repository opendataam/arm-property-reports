# Տվյալների բառարան

Կազմված է DuckDB-ի ընթացիկ սխեմայից և աղբյուրների մանիֆեստներից։

## `dim_geography`

`table`

Curated country, marz, Yerevan district and selected community names used for automatic geographic tagging.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `geography_code` | `VARCHAR` |  |
| `parent_code` | `VARCHAR` |  |
| `level` | `VARCHAR` |  |
| `name_hy` | `VARCHAR` |  |
| `name_en` | `VARCHAR` |  |
| `name_ru` | `VARCHAR` |  |

## `dim_measure`

`table`

Generic measure classes inferred from source labels; other means no safe specific classification.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `measure_code` | `VARCHAR` |  |
| `name_hy` | `VARCHAR` |  |
| `name_en` | `VARCHAR` |  |
| `name_ru` | `VARCHAR` |  |

## `dim_property_type`

`table`

Curated property types used for automatic observation tagging.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `property_type_code` | `VARCHAR` |  |
| `name_hy` | `VARCHAR` |  |
| `name_en` | `VARCHAR` |  |
| `name_ru` | `VARCHAR` |  |

## `dim_transaction_type`

`table`

Curated transaction and registration types used for automatic observation tagging.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `transaction_type_code` | `VARCHAR` |  |
| `name_hy` | `VARCHAR` |  |
| `name_en` | `VARCHAR` |  |
| `name_ru` | `VARCHAR` |  |

## `dim_unit`

`table`

Published units. Numeric values are never implicitly rescaled.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `unit_code` | `VARCHAR` |  |
| `name_hy` | `VARCHAR` |  |
| `name_en` | `VARCHAR` |  |
| `name_ru` | `VARCHAR` |  |

## `market_observation`

`table`

Long-format numeric table facts with row/column context and conservative semantic tags. Chart numbers remain in raw_word.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `observation_id` | `VARCHAR` |  |
| `table_id` | `VARCHAR` |  |
| `row_num` | `INTEGER` |  |
| `col_num` | `INTEGER` |  |
| `document_id` | `VARCHAR` |  |
| `observation_year` | `INTEGER` | Year explicitly present in the column context; otherwise derived from the report year and marked by classification_method. |
| `observation_period_type` | `VARCHAR` |  |
| `observation_start_month` | `INTEGER` |  |
| `observation_end_month` | `INTEGER` |  |
| `row_label_hy` | `VARCHAR` |  |
| `column_label_hy` | `VARCHAR` |  |
| `row_text_id` | `VARCHAR` |  |
| `column_text_id` | `VARCHAR` |  |
| `geography_code` | `VARCHAR` |  |
| `property_type_code` | `VARCHAR` |  |
| `transaction_type_code` | `VARCHAR` |  |
| `measure_code` | `VARCHAR` |  |
| `unit_code` | `VARCHAR` |  |
| `value` | `DOUBLE` |  |
| `classification_method` | `VARCHAR` | source_context for explicit period labels; source_period+inferred_year when the label names a single month, quarter or half-year without a valid year (a period after the report period is assigned to the previous year; +invalid_source_year marks an impossible number read as a year); report_period for inherited periods; tags use curated_regex; percent_sign_ocr_repair when a percentage read as 16.976 was restored to 16.9. |
| `ocr_confidence` | `DOUBLE` |  |

## `meta_document`

`table`

One catalogue entry per published report. period_type is month, quarter, half_year, ytd or year.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `document_id` | `VARCHAR` |  |
| `source_sequence` | `INTEGER` | Original top-to-bottom order on the source page; not a chronological rank. |
| `title_hy` | `VARCHAR` |  |
| `title_en` | `VARCHAR` |  |
| `title_ru` | `VARCHAR` |  |
| `reference_year` | `INTEGER` |  |
| `period_type` | `VARCHAR` |  |
| `period_start_month` | `INTEGER` |  |
| `period_end_month` | `INTEGER` |  |
| `report_family` | `VARCHAR` |  |
| `is_current` | `BOOLEAN` |  |
| `source_page_url` | `VARCHAR` |  |
| `first_catalogued_at` | `TIMESTAMP WITH TIME ZONE` |  |
| `last_catalogued_at` | `TIMESTAMP WITH TIME ZONE` |  |

## `meta_document_issue`

`table`

Curated source defects from data/catalog/document_issues.csv, such as one PDF published under two report titles. Flagged documents stay in every table and in v_document/v_market_observation; exclude_from_latest removes them from the *_latest views.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `document_id` | `VARCHAR` |  |
| `issue` | `VARCHAR` |  |
| `related_document_id` | `VARCHAR` |  |
| `exclude_from_latest` | `BOOLEAN` |  |
| `note` | `VARCHAR` |  |

## `meta_file`

`table`

Downloaded PDF provenance, checksums and extraction outcomes.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `file_id` | `VARCHAR` |  |
| `document_id` | `VARCHAR` |  |
| `source_lang` | `VARCHAR` |  |
| `url` | `VARCHAR` |  |
| `original_filename` | `VARCHAR` |  |
| `media_type` | `VARCHAR` |  |
| `ext` | `VARCHAR` |  |
| `size_bytes` | `BIGINT` |  |
| `sha256` | `VARCHAR` |  |
| `source_last_modified` | `VARCHAR` |  |
| `source_etag` | `VARCHAR` |  |
| `downloaded_at` | `TIMESTAMP WITH TIME ZONE` |  |
| `local_path` | `VARCHAR` |  |
| `extraction_status` | `VARCHAR` |  |
| `extraction_error_count` | `INTEGER` |  |
| `extraction_errors` | `JSON` |  |
| `extracted_at` | `TIMESTAMP WITH TIME ZONE` |  |
| `page_count` | `INTEGER` |  |
| `table_count` | `INTEGER` |  |
| `word_count` | `INTEGER` |  |
| `observation_count` | `INTEGER` |  |
| `pymupdf_version` | `VARCHAR` |  |
| `tesseract_version` | `VARCHAR` |  |
| `ocr_models` | `JSON` |  |
| `pdf_metadata` | `JSON` |  |

## `meta_language`

`table`

Languages of the consolidated database.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `lang` | `VARCHAR` |  |
| `name_en` | `VARCHAR` |  |
| `name_native` | `VARCHAR` |  |

## `meta_page`

`table`

Armenian source page and its English/Russian endpoints, including translation availability.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `lang` | `VARCHAR` |  |
| `url` | `VARCHAR` |  |
| `title` | `VARCHAR` |  |
| `translation_status` | `VARCHAR` |  |
| `asset_count` | `INTEGER` |  |
| `fetched_at` | `TIMESTAMP WITH TIME ZONE` |  |
| `sha256` | `VARCHAR` |  |
| `local_path` | `VARCHAR` |  |

## `qc_summary`

`table`

Coverage, integrity, OCR and translation quality checks produced on every build.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `check_name` | `VARCHAR` |  |
| `status` | `VARCHAR` |  |
| `details` | `VARCHAR` |  |

## `raw_page`

`table`

Every PDF page with its original embedded text and OCR extraction counts.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `file_id` | `VARCHAR` |  |
| `page_number` | `INTEGER` |  |
| `width` | `DOUBLE` |  |
| `height` | `DOUBLE` |  |
| `rotation` | `INTEGER` |  |
| `native_text` | `VARCHAR` |  |
| `line_count` | `INTEGER` |  |
| `word_count` | `INTEGER` |  |
| `table_count` | `INTEGER` |  |

## `raw_text_line`

`table`

Visible text lines recognized with Armenian+English OCR; coordinates are PDF points.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `file_id` | `VARCHAR` |  |
| `page_number` | `INTEGER` |  |
| `line_index` | `INTEGER` |  |
| `bbox` | `DOUBLE[4]` |  |
| `text_hy` | `VARCHAR` |  |
| `ocr_confidence` | `DOUBLE` |  |

## `raw_word`

`table`

OCR words, including chart labels and values, with page coordinates and confidence.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `file_id` | `VARCHAR` |  |
| `page_number` | `INTEGER` |  |
| `word_index` | `INTEGER` |  |
| `text` | `VARCHAR` |  |
| `bbox` | `DOUBLE[4]` |  |
| `ocr_confidence` | `DOUBLE` |  |
| `block_num` | `INTEGER` |  |
| `paragraph_num` | `INTEGER` |  |
| `line_num` | `INTEGER` |  |

## `source_cell`

`table`

Lossless table matrix, including blank cells and both embedded/OCR text. Values are parsed without scaling.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `table_id` | `VARCHAR` |  |
| `row_num` | `INTEGER` |  |
| `col_num` | `INTEGER` |  |
| `bbox` | `DOUBLE[4]` |  |
| `raw_text` | `VARCHAR` |  |
| `native_text` | `VARCHAR` |  |
| `ocr_text` | `VARCHAR` |  |
| `text_id` | `VARCHAR` |  |
| `value_number` | `DOUBLE` |  |
| `native_value_number` | `DOUBLE` |  |
| `ocr_value_number` | `DOUBLE` |  |
| `numeric_conflict` | `BOOLEAN` | Embedded and OCR layers both contain numbers but their parsed values differ. |
| `ocr_confidence` | `DOUBLE` |  |

## `source_table`

`table`

Ruled tables detected on PDF pages. title_hy is a nearby OCR caption; context_hy retains nearby narrative for classification.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `table_id` | `VARCHAR` |  |
| `file_id` | `VARCHAR` |  |
| `page_number` | `INTEGER` |  |
| `table_index` | `INTEGER` |  |
| `title_hy` | `VARCHAR` |  |
| `context_hy` | `VARCHAR` | Up to fourteen nearby OCR lines used as semantic context. Continuation tables may inherit this narrative from the previous page. |
| `bbox` | `DOUBLE[4]` |  |
| `row_count` | `INTEGER` |  |
| `column_count` | `INTEGER` |  |
| `ocr_word_count` | `INTEGER` |  |
| `ocr_unmatched_words` | `INTEGER` |  |
| `continuation_from_table_id` | `VARCHAR` | Previous-page table whose semantic context and column headers were inherited. |
| `page_ocr_recovered_cells` | `INTEGER` | Empty table cells recovered from saved page-level OCR words during database build. |

## `translation`

`table`

Persistent translation memory for report titles, table captions and meaningful table labels. Full narrative remains in raw_text_line.

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `text_id` | `VARCHAR` |  |
| `hy` | `VARCHAR` |  |
| `en` | `VARCHAR` |  |
| `ru` | `VARCHAR` |  |
| `method` | `VARCHAR` |  |
| `reviewed` | `BOOLEAN` |  |

## `v_document`

`view`

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `document_id` | `VARCHAR` |  |
| `source_sequence` | `INTEGER` |  |
| `title_hy` | `VARCHAR` |  |
| `title_en` | `VARCHAR` |  |
| `title_ru` | `VARCHAR` |  |
| `reference_year` | `INTEGER` |  |
| `period_type` | `VARCHAR` |  |
| `period_start_month` | `INTEGER` |  |
| `period_end_month` | `INTEGER` |  |
| `report_family` | `VARCHAR` |  |
| `is_current` | `BOOLEAN` |  |
| `source_page_url` | `VARCHAR` |  |
| `first_catalogued_at` | `TIMESTAMP WITH TIME ZONE` |  |
| `last_catalogued_at` | `TIMESTAMP WITH TIME ZONE` |  |
| `file_url` | `VARCHAR` |  |
| `original_filename` | `VARCHAR` |  |
| `size_bytes` | `BIGINT` |  |
| `sha256` | `VARCHAR` |  |
| `page_count` | `INTEGER` |  |
| `table_count` | `INTEGER` |  |
| `observation_count` | `INTEGER` |  |
| `extraction_status` | `VARCHAR` |  |
| `source_issue` | `VARCHAR` |  |
| `source_issue_note` | `VARCHAR` |  |

## `v_latest_document`

`view`

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `document_id` | `VARCHAR` |  |
| `source_sequence` | `INTEGER` |  |
| `title_hy` | `VARCHAR` |  |
| `title_en` | `VARCHAR` |  |
| `title_ru` | `VARCHAR` |  |
| `reference_year` | `INTEGER` |  |
| `period_type` | `VARCHAR` |  |
| `period_start_month` | `INTEGER` |  |
| `period_end_month` | `INTEGER` |  |
| `report_family` | `VARCHAR` |  |
| `is_current` | `BOOLEAN` |  |
| `source_page_url` | `VARCHAR` |  |
| `first_catalogued_at` | `TIMESTAMP WITH TIME ZONE` |  |
| `last_catalogued_at` | `TIMESTAMP WITH TIME ZONE` |  |
| `file_url` | `VARCHAR` |  |
| `original_filename` | `VARCHAR` |  |
| `size_bytes` | `BIGINT` |  |
| `sha256` | `VARCHAR` |  |
| `page_count` | `INTEGER` |  |
| `table_count` | `INTEGER` |  |
| `observation_count` | `INTEGER` |  |
| `extraction_status` | `VARCHAR` |  |
| `source_last_modified` | `VARCHAR` |  |
| `downloaded_at` | `TIMESTAMP WITH TIME ZONE` |  |

## `v_market_observation`

`view`

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `observation_id` | `VARCHAR` |  |
| `document_id` | `VARCHAR` |  |
| `document_title_hy` | `VARCHAR` |  |
| `document_title_en` | `VARCHAR` |  |
| `document_title_ru` | `VARCHAR` |  |
| `report_year` | `INTEGER` |  |
| `report_period_type` | `VARCHAR` |  |
| `report_start_month` | `INTEGER` |  |
| `report_end_month` | `INTEGER` |  |
| `report_family` | `VARCHAR` |  |
| `observation_year` | `INTEGER` |  |
| `observation_period_type` | `VARCHAR` |  |
| `observation_start_month` | `INTEGER` |  |
| `observation_end_month` | `INTEGER` |  |
| `table_id` | `VARCHAR` |  |
| `page_number` | `INTEGER` |  |
| `table_index` | `INTEGER` |  |
| `row_num` | `INTEGER` |  |
| `col_num` | `INTEGER` |  |
| `table_title_hy` | `VARCHAR` |  |
| `table_title_en` | `VARCHAR` |  |
| `table_title_ru` | `VARCHAR` |  |
| `table_context_hy` | `VARCHAR` |  |
| `row_label_hy` | `VARCHAR` |  |
| `row_label_en` | `VARCHAR` |  |
| `row_label_ru` | `VARCHAR` |  |
| `column_label_hy` | `VARCHAR` |  |
| `column_label_en` | `VARCHAR` |  |
| `column_label_ru` | `VARCHAR` |  |
| `geography_hy` | `VARCHAR` |  |
| `geography_en` | `VARCHAR` |  |
| `geography_ru` | `VARCHAR` |  |
| `geography_level` | `VARCHAR` |  |
| `geography_code` | `VARCHAR` |  |
| `property_type_hy` | `VARCHAR` |  |
| `property_type_en` | `VARCHAR` |  |
| `property_type_ru` | `VARCHAR` |  |
| `property_type_code` | `VARCHAR` |  |
| `transaction_type_hy` | `VARCHAR` |  |
| `transaction_type_en` | `VARCHAR` |  |
| `transaction_type_ru` | `VARCHAR` |  |
| `transaction_type_code` | `VARCHAR` |  |
| `measure_hy` | `VARCHAR` |  |
| `measure_en` | `VARCHAR` |  |
| `measure_ru` | `VARCHAR` |  |
| `measure_code` | `VARCHAR` |  |
| `unit_hy` | `VARCHAR` |  |
| `unit_en` | `VARCHAR` |  |
| `unit_ru` | `VARCHAR` |  |
| `unit_code` | `VARCHAR` |  |
| `value` | `DOUBLE` |  |
| `classification_method` | `VARCHAR` |  |
| `ocr_confidence` | `DOUBLE` |  |
| `source_url` | `VARCHAR` |  |
| `original_filename` | `VARCHAR` |  |
| `source_sha256` | `VARCHAR` |  |

## `v_market_observation_latest`

`view`

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `observation_id` | `VARCHAR` |  |
| `document_id` | `VARCHAR` |  |
| `document_title_hy` | `VARCHAR` |  |
| `document_title_en` | `VARCHAR` |  |
| `document_title_ru` | `VARCHAR` |  |
| `report_year` | `INTEGER` |  |
| `report_period_type` | `VARCHAR` |  |
| `report_start_month` | `INTEGER` |  |
| `report_end_month` | `INTEGER` |  |
| `report_family` | `VARCHAR` |  |
| `observation_year` | `INTEGER` |  |
| `observation_period_type` | `VARCHAR` |  |
| `observation_start_month` | `INTEGER` |  |
| `observation_end_month` | `INTEGER` |  |
| `table_id` | `VARCHAR` |  |
| `page_number` | `INTEGER` |  |
| `table_index` | `INTEGER` |  |
| `row_num` | `INTEGER` |  |
| `col_num` | `INTEGER` |  |
| `table_title_hy` | `VARCHAR` |  |
| `table_title_en` | `VARCHAR` |  |
| `table_title_ru` | `VARCHAR` |  |
| `table_context_hy` | `VARCHAR` |  |
| `row_label_hy` | `VARCHAR` |  |
| `row_label_en` | `VARCHAR` |  |
| `row_label_ru` | `VARCHAR` |  |
| `column_label_hy` | `VARCHAR` |  |
| `column_label_en` | `VARCHAR` |  |
| `column_label_ru` | `VARCHAR` |  |
| `geography_hy` | `VARCHAR` |  |
| `geography_en` | `VARCHAR` |  |
| `geography_ru` | `VARCHAR` |  |
| `geography_level` | `VARCHAR` |  |
| `geography_code` | `VARCHAR` |  |
| `property_type_hy` | `VARCHAR` |  |
| `property_type_en` | `VARCHAR` |  |
| `property_type_ru` | `VARCHAR` |  |
| `property_type_code` | `VARCHAR` |  |
| `transaction_type_hy` | `VARCHAR` |  |
| `transaction_type_en` | `VARCHAR` |  |
| `transaction_type_ru` | `VARCHAR` |  |
| `transaction_type_code` | `VARCHAR` |  |
| `measure_hy` | `VARCHAR` |  |
| `measure_en` | `VARCHAR` |  |
| `measure_ru` | `VARCHAR` |  |
| `measure_code` | `VARCHAR` |  |
| `unit_hy` | `VARCHAR` |  |
| `unit_en` | `VARCHAR` |  |
| `unit_ru` | `VARCHAR` |  |
| `unit_code` | `VARCHAR` |  |
| `value` | `DOUBLE` |  |
| `classification_method` | `VARCHAR` |  |
| `ocr_confidence` | `DOUBLE` |  |
| `source_url` | `VARCHAR` |  |
| `original_filename` | `VARCHAR` |  |
| `source_sha256` | `VARCHAR` |  |

## `v_source_cell`

`view`

| Սյուն | Տեսակ | Նկարագրություն |
|---|---|---|
| `table_id` | `VARCHAR` |  |
| `row_num` | `INTEGER` |  |
| `col_num` | `INTEGER` |  |
| `file_id` | `VARCHAR` |  |
| `page_number` | `INTEGER` |  |
| `table_index` | `INTEGER` |  |
| `reference_year` | `INTEGER` |  |
| `period_type` | `VARCHAR` |  |
| `report_family` | `VARCHAR` |  |
| `raw_text` | `VARCHAR` |  |
| `native_text` | `VARCHAR` |  |
| `ocr_text` | `VARCHAR` |  |
| `value_number` | `DOUBLE` |  |
| `native_value_number` | `DOUBLE` |  |
| `ocr_value_number` | `DOUBLE` |  |
| `numeric_conflict` | `BOOLEAN` |  |
| `ocr_confidence` | `DOUBLE` |  |
| `text_en` | `VARCHAR` |  |
| `text_ru` | `VARCHAR` |  |
| `translation_method` | `VARCHAR` |  |
| `translation_reviewed` | `BOOLEAN` |  |
