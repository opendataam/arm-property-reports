# Качество данных

Авторитетным источником является исходный PDF. OCR и семантическая классификация — производные слои, допускающие ошибки. Каждая ячейка сохраняет оба текстовых слоя, а каждое наблюдение связано со страницей и ячейкой.

Особого внимания требуют `numeric_conflict`, низкая OCR-уверенность, показатели `other` и единицы `unknown`. Предупреждение не означает ошибку в опубликованном значении, а указывает на необходимость визуальной проверки. Диаграммы и нетабличный контент сохранены как OCR-слова, но не нормализованы в табличные факты.

## Учёт восстановлений и проверенный снимок

`continuation_table_context` намеренно относится только к таблицам-продолжениям. В текущем проверенном снимке он показывает 704 таблицы и 6 473 восстановленные ячейки. Во всех исходных таблицах восстановлены 193 094 ячейки в 8 363 таблицах. Различие можно проверить напрямую:

```sql
SELECT count(*) FILTER (WHERE continuation_from_table_id IS NOT NULL) AS continuation_tables,
       sum(page_ocr_recovered_cells) FILTER (WHERE continuation_from_table_id IS NOT NULL)
           AS continuation_recovered_cells,
       sum(page_ocr_recovered_cells) AS all_recovered_cells,
       count(*) FILTER (WHERE page_ocr_recovered_cells > 0) AS tables_with_recovery
FROM source_table;
```

Повторная проверка сопоставила исправленные значения за октябрь и июнь 2026 года со страницами PDF, подтвердила отсутствие прежних неправильных привязок Аштарака, Апарана, Талина и Мецамора, выполнила точечные проверки CSV и Parquet и сверила SHA-256 DuckDB и сжатого снимка с манифестом. Снимок содержит 1 293 520 наблюдений, переводы 50 986/50 986, 22 Parquet-объекта и не имеет QC ERROR. Все 30 regression-тестов проходят. Нижеследующие WARN остаются индикаторами проверки источника/OCR, а не сбоями сборки.

<!-- GENERATED_QC -->

## Автоматические проверки

| Проверка | Статус | Сведения |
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
