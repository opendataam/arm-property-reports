CREATE TABLE meta_language (
    lang VARCHAR PRIMARY KEY,
    name_en VARCHAR NOT NULL,
    name_native VARCHAR NOT NULL
);
COMMENT ON TABLE meta_language IS 'Languages of the consolidated database.';

CREATE TABLE meta_page (
    lang VARCHAR PRIMARY KEY,
    url VARCHAR NOT NULL,
    title VARCHAR,
    translation_status VARCHAR NOT NULL,
    asset_count INTEGER NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL,
    sha256 VARCHAR NOT NULL,
    local_path VARCHAR NOT NULL
);
COMMENT ON TABLE meta_page IS 'Armenian source page and its English/Russian endpoints, including translation availability.';

CREATE TABLE meta_document (
    document_id VARCHAR PRIMARY KEY,
    source_sequence INTEGER NOT NULL,
    title_hy VARCHAR NOT NULL,
    title_en VARCHAR,
    title_ru VARCHAR,
    reference_year INTEGER NOT NULL,
    period_type VARCHAR NOT NULL,
    period_start_month INTEGER,
    period_end_month INTEGER,
    report_family VARCHAR NOT NULL,
    is_current BOOLEAN NOT NULL,
    source_page_url VARCHAR NOT NULL,
    first_catalogued_at TIMESTAMPTZ NOT NULL,
    last_catalogued_at TIMESTAMPTZ NOT NULL
);
COMMENT ON TABLE meta_document IS 'One catalogue entry per published report. period_type is month, quarter, half_year, ytd or year.';
COMMENT ON COLUMN meta_document.source_sequence IS 'Original top-to-bottom order on the source page; not a chronological rank.';

CREATE TABLE meta_document_issue (
    document_id VARCHAR PRIMARY KEY,
    issue VARCHAR NOT NULL,
    related_document_id VARCHAR,
    exclude_from_latest BOOLEAN NOT NULL,
    note VARCHAR NOT NULL
);
COMMENT ON TABLE meta_document_issue IS 'Curated source defects from data/catalog/document_issues.csv, such as one PDF published under two report titles. Flagged documents stay in every table and in v_document/v_market_observation; exclude_from_latest removes them from the *_latest views.';

CREATE TABLE meta_file (
    file_id VARCHAR PRIMARY KEY,
    document_id VARCHAR NOT NULL,
    source_lang VARCHAR NOT NULL,
    url VARCHAR NOT NULL,
    original_filename VARCHAR,
    media_type VARCHAR,
    ext VARCHAR NOT NULL,
    size_bytes BIGINT,
    sha256 VARCHAR,
    source_last_modified VARCHAR,
    source_etag VARCHAR,
    downloaded_at TIMESTAMPTZ,
    local_path VARCHAR NOT NULL,
    extraction_status VARCHAR,
    extraction_error_count INTEGER NOT NULL DEFAULT 0,
    extraction_errors JSON,
    extracted_at TIMESTAMPTZ,
    page_count INTEGER,
    table_count INTEGER,
    word_count INTEGER,
    observation_count INTEGER,
    pymupdf_version VARCHAR,
    tesseract_version VARCHAR,
    ocr_models JSON,
    pdf_metadata JSON
);
COMMENT ON TABLE meta_file IS 'Downloaded PDF provenance, checksums and extraction outcomes.';

CREATE TABLE raw_page (
    file_id VARCHAR NOT NULL,
    page_number INTEGER NOT NULL,
    width DOUBLE NOT NULL,
    height DOUBLE NOT NULL,
    rotation INTEGER NOT NULL,
    native_text VARCHAR,
    line_count INTEGER NOT NULL,
    word_count INTEGER NOT NULL,
    table_count INTEGER NOT NULL,
    PRIMARY KEY (file_id, page_number)
);
COMMENT ON TABLE raw_page IS 'Every PDF page with its original embedded text and OCR extraction counts.';

CREATE TABLE raw_text_line (
    file_id VARCHAR NOT NULL,
    page_number INTEGER NOT NULL,
    line_index INTEGER NOT NULL,
    bbox DOUBLE[4] NOT NULL,
    text_hy VARCHAR NOT NULL,
    ocr_confidence DOUBLE,
    PRIMARY KEY (file_id, page_number, line_index)
);
COMMENT ON TABLE raw_text_line IS 'Visible text lines recognized with Armenian+English OCR; coordinates are PDF points.';

CREATE TABLE raw_word (
    file_id VARCHAR NOT NULL,
    page_number INTEGER NOT NULL,
    word_index INTEGER NOT NULL,
    text VARCHAR NOT NULL,
    bbox DOUBLE[4] NOT NULL,
    ocr_confidence DOUBLE,
    block_num INTEGER,
    paragraph_num INTEGER,
    line_num INTEGER,
    PRIMARY KEY (file_id, page_number, word_index)
);
COMMENT ON TABLE raw_word IS 'OCR words, including chart labels and values, with page coordinates and confidence.';

CREATE TABLE source_table (
    table_id VARCHAR PRIMARY KEY,
    file_id VARCHAR NOT NULL,
    page_number INTEGER NOT NULL,
    table_index INTEGER NOT NULL,
    title_hy VARCHAR,
    context_hy VARCHAR,
    bbox DOUBLE[4] NOT NULL,
    row_count INTEGER NOT NULL,
    column_count INTEGER NOT NULL,
    ocr_word_count INTEGER NOT NULL,
    ocr_unmatched_words INTEGER NOT NULL,
    continuation_from_table_id VARCHAR,
    page_ocr_recovered_cells INTEGER NOT NULL DEFAULT 0,
    UNIQUE (file_id, page_number, table_index)
);
COMMENT ON TABLE source_table IS 'Ruled tables detected on PDF pages. title_hy is a nearby OCR caption; context_hy retains nearby narrative for classification.';
COMMENT ON COLUMN source_table.context_hy IS 'Up to fourteen nearby OCR lines used as semantic context. Continuation tables may inherit this narrative from the previous page.';
COMMENT ON COLUMN source_table.continuation_from_table_id IS 'Previous-page table whose semantic context and column headers were inherited.';
COMMENT ON COLUMN source_table.page_ocr_recovered_cells IS 'Empty table cells recovered from saved page-level OCR words during database build.';

CREATE TABLE source_cell (
    table_id VARCHAR NOT NULL,
    row_num INTEGER NOT NULL,
    col_num INTEGER NOT NULL,
    bbox DOUBLE[4],
    raw_text VARCHAR,
    native_text VARCHAR,
    ocr_text VARCHAR,
    text_id VARCHAR,
    value_number DOUBLE,
    native_value_number DOUBLE,
    ocr_value_number DOUBLE,
    numeric_conflict BOOLEAN NOT NULL,
    ocr_confidence DOUBLE,
    PRIMARY KEY (table_id, row_num, col_num)
);
COMMENT ON TABLE source_cell IS 'Lossless table matrix, including blank cells and both embedded/OCR text. Values are parsed without scaling.';
COMMENT ON COLUMN source_cell.numeric_conflict IS 'Embedded and OCR layers both contain numbers but their parsed values differ.';

CREATE TABLE translation (
    text_id VARCHAR PRIMARY KEY,
    hy VARCHAR NOT NULL UNIQUE,
    en VARCHAR,
    ru VARCHAR,
    method VARCHAR,
    reviewed BOOLEAN NOT NULL DEFAULT FALSE
);
COMMENT ON TABLE translation IS 'Persistent translation memory for report titles, table captions and meaningful table labels. Full narrative remains in raw_text_line.';

CREATE TABLE dim_geography (
    geography_code VARCHAR PRIMARY KEY,
    parent_code VARCHAR,
    level VARCHAR NOT NULL,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL
);
COMMENT ON TABLE dim_geography IS 'Curated country, marz, Yerevan district and selected community names used for automatic geographic tagging.';

CREATE TABLE dim_property_type (
    property_type_code VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL
);
COMMENT ON TABLE dim_property_type IS 'Curated property types used for automatic observation tagging.';

CREATE TABLE dim_transaction_type (
    transaction_type_code VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL
);
COMMENT ON TABLE dim_transaction_type IS 'Curated transaction and registration types used for automatic observation tagging.';

CREATE TABLE dim_measure (
    measure_code VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL
);
COMMENT ON TABLE dim_measure IS 'Generic measure classes inferred from source labels; other means no safe specific classification.';

CREATE TABLE dim_unit (
    unit_code VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL
);
COMMENT ON TABLE dim_unit IS 'Published units. Numeric values are never implicitly rescaled.';

CREATE TABLE market_observation (
    observation_id VARCHAR PRIMARY KEY,
    table_id VARCHAR NOT NULL,
    row_num INTEGER NOT NULL,
    col_num INTEGER NOT NULL,
    document_id VARCHAR NOT NULL,
    observation_year INTEGER,
    observation_period_type VARCHAR,
    observation_start_month INTEGER,
    observation_end_month INTEGER,
    row_label_hy VARCHAR,
    column_label_hy VARCHAR,
    row_text_id VARCHAR,
    column_text_id VARCHAR,
    geography_code VARCHAR,
    property_type_code VARCHAR,
    transaction_type_code VARCHAR,
    measure_code VARCHAR NOT NULL,
    unit_code VARCHAR NOT NULL,
    value DOUBLE NOT NULL,
    classification_method VARCHAR NOT NULL,
    ocr_confidence DOUBLE,
    UNIQUE (table_id, row_num, col_num)
);
COMMENT ON TABLE market_observation IS 'Long-format numeric table facts with row/column context and conservative semantic tags. Chart numbers remain in raw_word.';
COMMENT ON COLUMN market_observation.observation_year IS 'Year explicitly present in the column context; otherwise derived from the report year and marked by classification_method.';
COMMENT ON COLUMN market_observation.classification_method IS 'source_context for explicit period labels; source_period+inferred_year when the label names a single month, quarter or half-year without a valid year (a period after the report period is assigned to the previous year; +invalid_source_year marks an impossible number read as a year); report_period for inherited periods; tags use curated_regex; percent_sign_ocr_repair when a percentage read as 16.976 was restored to 16.9.';

CREATE TABLE qc_summary (
    check_name VARCHAR PRIMARY KEY,
    status VARCHAR NOT NULL,
    details VARCHAR
);
COMMENT ON TABLE qc_summary IS 'Coverage, integrity, OCR and translation quality checks produced on every build.';
