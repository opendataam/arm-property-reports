CREATE OR REPLACE VIEW v_document AS
SELECT d.*, f.url AS file_url, f.original_filename, f.size_bytes, f.sha256,
       f.page_count, f.table_count, f.observation_count, f.extraction_status,
       i.issue AS source_issue, i.note AS source_issue_note
FROM meta_document d
JOIN meta_file f USING (document_id)
LEFT JOIN meta_document_issue i USING (document_id);

CREATE OR REPLACE VIEW v_latest_document AS
SELECT * EXCLUDE (edition_rank)
FROM (
    SELECT d.*, f.url AS file_url, f.original_filename, f.size_bytes, f.sha256,
           f.page_count, f.table_count, f.observation_count, f.extraction_status,
           f.source_last_modified, f.downloaded_at,
           row_number() OVER (
               PARTITION BY reference_year, period_type, period_start_month, period_end_month, report_family
               ORDER BY try_strptime(f.source_last_modified, '%a, %d %b %Y %H:%M:%S %Z') DESC NULLS LAST,
                        f.downloaded_at DESC, d.document_id
           ) AS edition_rank
    FROM meta_document d
    JOIN meta_file f USING (document_id)
    LEFT JOIN meta_document_issue i USING (document_id)
    WHERE d.is_current AND NOT coalesce(i.exclude_from_latest, FALSE)
) AS editions
WHERE edition_rank = 1;

CREATE OR REPLACE VIEW v_source_cell AS
SELECT c.table_id, c.row_num, c.col_num, t.file_id, t.page_number, t.table_index,
       d.reference_year, d.period_type, d.report_family,
       c.raw_text, c.native_text, c.ocr_text, c.value_number,
       c.native_value_number, c.ocr_value_number, c.numeric_conflict, c.ocr_confidence,
       tr.en AS text_en, tr.ru AS text_ru, tr.method AS translation_method, tr.reviewed AS translation_reviewed
FROM source_cell c
JOIN source_table t USING (table_id)
JOIN meta_file mf ON mf.file_id = t.file_id
JOIN meta_document d ON d.document_id = mf.document_id
LEFT JOIN translation tr ON tr.text_id = c.text_id;

CREATE OR REPLACE VIEW v_market_observation AS
SELECT o.observation_id, o.document_id, d.title_hy AS document_title_hy,
       d.title_en AS document_title_en, d.title_ru AS document_title_ru,
       d.reference_year AS report_year, d.period_type AS report_period_type,
       d.period_start_month AS report_start_month, d.period_end_month AS report_end_month,
       d.report_family, o.observation_year, o.observation_period_type,
       o.observation_start_month, o.observation_end_month,
       o.table_id, t.page_number, t.table_index, o.row_num, o.col_num,
       t.title_hy AS table_title_hy, tt.en AS table_title_en, tt.ru AS table_title_ru, t.context_hy AS table_context_hy,
       o.row_label_hy, rt.en AS row_label_en, rt.ru AS row_label_ru,
       o.column_label_hy, ct.en AS column_label_en, ct.ru AS column_label_ru,
       g.name_hy AS geography_hy, g.name_en AS geography_en, g.name_ru AS geography_ru,
       g.level AS geography_level, o.geography_code,
       p.name_hy AS property_type_hy, p.name_en AS property_type_en, p.name_ru AS property_type_ru,
       o.property_type_code,
       x.name_hy AS transaction_type_hy, x.name_en AS transaction_type_en, x.name_ru AS transaction_type_ru,
       o.transaction_type_code,
       m.name_hy AS measure_hy, m.name_en AS measure_en, m.name_ru AS measure_ru, o.measure_code,
       u.name_hy AS unit_hy, u.name_en AS unit_en, u.name_ru AS unit_ru, o.unit_code,
       o.value, o.classification_method, o.ocr_confidence,
       f.url AS source_url, f.original_filename, f.sha256 AS source_sha256
FROM market_observation o
JOIN meta_document d USING (document_id)
JOIN source_table t USING (table_id)
JOIN meta_file f ON f.file_id = t.file_id
LEFT JOIN translation tt ON tt.hy = t.title_hy
LEFT JOIN translation rt ON rt.text_id = o.row_text_id
LEFT JOIN translation ct ON ct.text_id = o.column_text_id
LEFT JOIN dim_geography g USING (geography_code)
LEFT JOIN dim_property_type p USING (property_type_code)
LEFT JOIN dim_transaction_type x USING (transaction_type_code)
JOIN dim_measure m USING (measure_code)
JOIN dim_unit u USING (unit_code);

CREATE OR REPLACE VIEW v_market_observation_latest AS
SELECT o.*
FROM v_market_observation o
JOIN v_latest_document d USING (document_id);
