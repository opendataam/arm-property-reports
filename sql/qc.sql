INSERT INTO qc_summary
SELECT 'catalogued_documents', CASE WHEN count(*) > 0 THEN 'PASS' ELSE 'ERROR' END, count(*)::VARCHAR
FROM meta_document;

INSERT INTO qc_summary
SELECT 'downloaded_pdf_files',
       CASE WHEN count(*) = (SELECT count(*) FROM meta_document)
                 AND count(*) FILTER (WHERE sha256 IS NULL OR size_bytes IS NULL) = 0
            THEN 'PASS' ELSE 'ERROR' END,
       count(*)::VARCHAR || ' files; ' || sum(size_bytes)::BIGINT::VARCHAR || ' bytes'
FROM meta_file;

INSERT INTO qc_summary
SELECT 'extracted_pdf_files',
       CASE WHEN count(*) FILTER (WHERE extraction_status = 'ok') = (SELECT count(*) FROM meta_document)
            THEN 'PASS' ELSE 'ERROR' END,
       count(*) FILTER (WHERE extraction_status = 'ok')::VARCHAR || '/' || (SELECT count(*) FROM meta_document)::VARCHAR
FROM meta_file;

INSERT INTO qc_summary
SELECT 'table_extraction_errors',
       CASE WHEN sum(extraction_error_count) = 0 THEN 'PASS' ELSE 'ERROR' END,
       sum(extraction_error_count)::VARCHAR || ' table detection/extraction errors in '
           || count(*) FILTER (WHERE extraction_error_count > 0)::VARCHAR || ' files'
FROM meta_file;

INSERT INTO qc_summary
SELECT 'pdf_pages', CASE WHEN sum(page_count) > 0 THEN 'PASS' ELSE 'ERROR' END,
       sum(page_count)::VARCHAR || ' pages in this snapshot'
FROM meta_file;

INSERT INTO qc_summary
SELECT 'source_tables', CASE WHEN count(*) > 0 THEN 'PASS' ELSE 'ERROR' END, count(*)::VARCHAR FROM source_table;

INSERT INTO qc_summary
SELECT 'source_cells', CASE WHEN count(*) > 0 THEN 'PASS' ELSE 'ERROR' END, count(*)::VARCHAR FROM source_cell;

INSERT INTO qc_summary
SELECT 'market_observations', CASE WHEN count(*) > 0 THEN 'PASS' ELSE 'ERROR' END, count(*)::VARCHAR FROM market_observation;

INSERT INTO qc_summary
SELECT 'document_periods',
       CASE WHEN count(*) FILTER (WHERE period_type = 'unknown' OR period_start_month IS NULL OR period_end_month IS NULL) = 0
            THEN 'PASS' ELSE 'ERROR' END,
       count(*) FILTER (WHERE period_type = 'unknown')::VARCHAR || ' unknown periods'
FROM meta_document;

INSERT INTO qc_summary
SELECT 'observation_period_range',
       CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'ERROR' END,
       count(*)::VARCHAR || ' observations outside 2002 through their report year'
FROM market_observation o JOIN meta_document d USING (document_id)
WHERE o.observation_year < 2002 OR o.observation_year > d.reference_year;

INSERT INTO qc_summary
SELECT 'observation_integrity',
       CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'ERROR' END, count(*)::VARCHAR || ' orphan/invalid observations'
FROM market_observation o
LEFT JOIN source_cell c ON c.table_id = o.table_id AND c.row_num = o.row_num AND c.col_num = o.col_num
LEFT JOIN meta_document d USING (document_id)
WHERE c.table_id IS NULL OR d.document_id IS NULL OR o.value IS NULL
   OR c.value_number IS NULL OR c.value_number <> o.value;

INSERT INTO qc_summary
SELECT 'numeric_layer_conflicts',
       CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*)::VARCHAR || ' cells with different embedded/OCR numbers; both values retained'
FROM source_cell WHERE numeric_conflict;

INSERT INTO qc_summary
SELECT 'low_confidence_observations', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*)::VARCHAR || ' observations with mean OCR confidence below 50'
FROM market_observation WHERE ocr_confidence < 50;

INSERT INTO qc_summary
SELECT 'ocr_unmatched_words', CASE WHEN sum(ocr_unmatched_words) = 0 THEN 'PASS' ELSE 'WARN' END,
       sum(ocr_unmatched_words)::VARCHAR || ' table-region words not assigned to a cell'
FROM source_table;

INSERT INTO qc_summary
SELECT 'files_without_detected_tables', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*)::VARCHAR || ' PDF files without ruled tables; OCR text and words remain available'
FROM meta_file WHERE table_count = 0;

INSERT INTO qc_summary
SELECT 'geography_tag_coverage', 'PASS',
       round(100.0 * count(*) FILTER (WHERE geography_code IS NOT NULL) / count(*), 2)::VARCHAR || '% tagged'
FROM market_observation;

INSERT INTO qc_summary
SELECT 'measure_tag_coverage', 'PASS',
       round(100.0 * count(*) FILTER (WHERE measure_code <> 'other') / count(*), 2)::VARCHAR || '% classified above other'
FROM market_observation;

INSERT INTO qc_summary
SELECT 'translation_memory', 'PASS', count(*)::VARCHAR || ' persistent records' FROM translation;

INSERT INTO qc_summary
SELECT 'invalid_ocr_year_fallbacks',
       CASE WHEN count(*) FILTER (WHERE classification_method LIKE 'report_period+%') = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*) FILTER (WHERE classification_method LIKE 'report_period+%')::VARCHAR
           || ' observations inherited the report period after rejecting an impossible OCR year, '
           || count(*) FILTER (WHERE classification_method LIKE 'source_period+%')::VARCHAR
           || ' kept the single period named in their header'
FROM market_observation WHERE classification_method LIKE '%invalid_source_year%';

INSERT INTO qc_summary
SELECT 'oversized_table_matrices', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*)::VARCHAR || ' tables above 2000 matrix cells; review table detection before analysis'
FROM source_table WHERE row_count * column_count > 2000;

INSERT INTO qc_summary
SELECT 'ocr_words_including_charts', CASE WHEN count(*) > 0 THEN 'PASS' ELSE 'ERROR' END,
       count(*)::VARCHAR || ' positioned words, including chart and map labels'
FROM raw_word;

INSERT INTO qc_summary
SELECT 'continuation_table_context', 'PASS',
       count(*)::VARCHAR || ' continuation tables; '
           || coalesce(sum(t.page_ocr_recovered_cells), 0)::VARCHAR || ' cells recovered from page OCR'
FROM source_table t
WHERE t.continuation_from_table_id IS NOT NULL;

INSERT INTO qc_summary
SELECT 'geography_hierarchy_conflicts',
       CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*)::VARCHAR || ' observations assigned to a parent despite a specific geography in the row label'
           || coalesce(' examples: ' || string_agg(DISTINCT o.row_label_hy, ' | '), '')
FROM market_observation o
JOIN dim_geography assigned ON assigned.geography_code = o.geography_code
WHERE assigned.level IN ('marz', 'city_marz')
  AND length(o.row_label_hy) < 100
  AND array_length(string_split(o.row_label_hy, ' | ')) = 2
  AND EXISTS (
      SELECT 1 FROM dim_geography specific
      WHERE specific.level IN ('community', 'yerevan_district')
        AND specific.name_hy <> assigned.name_hy
        AND strpos(o.row_label_hy, specific.name_hy) > 0
  );

INSERT INTO qc_summary
WITH groups AS (
    SELECT f.sha256, count(*) AS documents,
           count(*) FILTER (WHERE i.exclude_from_latest) AS excluded
    FROM meta_file f
    LEFT JOIN meta_document_issue i USING (document_id)
    GROUP BY f.sha256
    HAVING count(*) > 1
)
SELECT 'duplicate_source_files',
       CASE WHEN count(*) FILTER (WHERE excluded < documents - 1) > 0 THEN 'ERROR'
            WHEN count(*) > 0 THEN 'WARN' ELSE 'PASS' END,
       count(*)::VARCHAR || ' groups of documents sharing one PDF, '
           || coalesce(sum(excluded), 0)::VARCHAR || ' curated duplicates excluded from the latest views, '
           || count(*) FILTER (WHERE excluded < documents - 1)::VARCHAR
           || ' unresolved (record them in data/catalog/document_issues.csv)'
FROM groups;

INSERT INTO qc_summary
SELECT 'implausible_values',
       CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*)::VARCHAR || ' observations outside plausible ranges: '
           || count(*) FILTER (WHERE measure_code = 'change_pct')::VARCHAR || ' change_pct above 1000% in absolute value, '
           || count(*) FILTER (WHERE measure_code = 'share_pct')::VARCHAR || ' share_pct outside 0-100%, '
           || count(*) FILTER (WHERE value < 0 AND measure_code NOT IN ('change_pct', 'share_pct'))::VARCHAR
           || ' negative counts, areas, values or prices, '
           || count(*) FILTER (WHERE value >= 0 AND measure_code LIKE '%price_sqm')::VARCHAR
           || ' prices per m2 above 10M AMD, 10,000 thousand AMD or 25,000 USD'
FROM market_observation
WHERE (measure_code = 'change_pct' AND abs(value) > 1000)
   OR (measure_code = 'share_pct' AND (value < 0 OR value > 100.5))
   OR (measure_code IN ('transaction_count', 'area_sqm', 'area_ha', 'area', 'total_value', 'average_price',
                        'average_price_sqm', 'price_sqm', 'min_price_sqm', 'max_price_sqm') AND value < 0)
   OR (measure_code LIKE '%price_sqm' AND (
          (unit_code = 'amd_per_sqm' AND value > 10000000)
       OR (unit_code = 'thousand_amd_per_sqm' AND value > 10000)
       OR (unit_code = 'usd_per_sqm' AND value > 25000)));
