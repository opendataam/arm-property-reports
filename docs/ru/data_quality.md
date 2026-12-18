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

Повторная проверка сопоставила исправленные значения за октябрь и июнь 2026 года со страницами PDF, подтвердила отсутствие прежних неправильных привязок Аштарака, Апарана, Талина и Мецамора, выполнила точечные проверки CSV и Parquet и сверила SHA-256 DuckDB и сжатого снимка с манифестом. Ревизия в декабре 2026 года исправила систематические ошибки нормализации, после чего снимок был пересобран:

- дроби с нулевой целой частью больше не умножаются на 1000: `0.125` — это 0,125, а не 125 (2 505 значений, в основном площади в гектарах);
- проценты, у которых OCR прочитал `%` как две цифры, восстановлены: `16.976` превращается в 16,9 (3 809 значений, прежде доходивших до 420 076%);
- удалены 3 055 ложных наблюдений: отдельные OCR-фрагменты, склеенные в одно число (`5 5` → 55), и текстовые подписи вроде `մակերես`, заменённые ошибочно прочитанными цифрами; исправлены 363 значения, собранные из склеенных фрагментов;
- заголовок, называющий месяц, квартал или полугодие без года, теперь сохраняет этот период (`source_period+inferred_year`); 3 373 колонки предыдущих периодов прежде получали период доклада, например декабрь в январском докладе;
- подписи строк сохраняют ценовые зоны (`Գոտի`), средние (`միջին`) и номера сносок, а названия месяцев больше не превращаются в населённые пункты (`մայիս` → Մասիս);
- страница источника отдаёт PDF за I квартал 2026 года и под названием доклада за I полугодие 2026 года; эта запись внесена в `data/catalog/document_issues.csv` и исключена из представлений последних редакций;
- показатель и единица определяются прежде всего по заголовку колонки: процент никогда не бывает количеством или ценой, колонки `Միավոր`/`Քանակ` содержат количества, площади с пометкой `(հա)` — гектары (`area_ha`, 72 346 значений, прежде записанных как квадратные метры), площади без указанной единицы — `area` с единицей `unknown`, а валюта из заголовка имеет приоритет над текстом вокруг таблицы;
- `N-ով ավել` и `N-ով պակաս` (на N больше, на N меньше) сохраняются как `change_abs` +N и −N (1 105 значений; уже имевшиеся читались как отрицательные), а диапазоны вроде `150,000-300,000` и два числа в одной ячейке больше не считаются значениями (удалено 103);
- заголовок с единственным периодом рядом со случайным числом, принятым за невозможный год, сохраняет этот период (347 значений).

Значений вне правдоподобных диапазонов (`implausible_values`) стало 3 207 вместо 12 522; большинство оставшихся — ошибки OCR вроде потерянной десятичной точки (`671%`) или цены земли без указанной основы площади. Снимок содержит 1 291 496 наблюдений, переводы 52 974/52 974, 23 Parquet-объекта и не имеет QC ERROR. Все 55 regression-тестов проходят. `invalid_ocr_year_fallbacks` показывает 12 215 наблюдений, которые по-прежнему наследуют период доклада, потому что в заголовке нет пригодного периода. Нижеследующие WARN остаются индикаторами проверки источника/OCR, а не сбоями сборки.

<!-- GENERATED_QC -->

## Автоматические проверки

| Проверка | Статус | Сведения |
|---|---|---|
| `catalogued_documents` | **PASS** | 467 |
| `continuation_table_context` | **PASS** | 704 continuation tables; 6473 cells recovered from page OCR |
| `document_periods` | **PASS** | 0 unknown periods |
| `downloaded_pdf_files` | **PASS** | 467 files; 2386688816 bytes |
| `duplicate_source_files` | **WARN** | 1 groups of documents sharing one PDF, 1 curated duplicates excluded from the latest views, 0 unresolved (record them in data/catalog/document_issues.csv) |
| `extracted_pdf_files` | **PASS** | 467/467 |
| `files_without_detected_tables` | **PASS** | 0 PDF files without ruled tables; OCR text and words remain available |
| `geography_hierarchy_conflicts` | **PASS** | 0 observations assigned to a parent despite a specific geography in the row label |
| `geography_tag_coverage` | **PASS** | 81.07% tagged |
| `implausible_values` | **WARN** | 3207 observations outside plausible ranges: 335 change_pct above 1000% in absolute value, 718 share_pct outside 0-100%, 76 negative counts, areas, values or prices, 2078 prices per m2 above 10M AMD, 10,000 thousand AMD or 25,000 USD |
| `invalid_ocr_year_fallbacks` | **WARN** | 12215 observations inherited the report period after rejecting an impossible OCR year, 347 kept the single period named in their header |
| `low_confidence_observations` | **WARN** | 6119 observations with mean OCR confidence below 50 |
| `market_observations` | **PASS** | 1291496 |
| `measure_tag_coverage` | **PASS** | 70.45% classified above other |
| `numeric_layer_conflicts` | **WARN** | 26457 cells with different embedded/OCR numbers; both values retained |
| `observation_integrity` | **PASS** | 0 orphan/invalid observations |
| `observation_period_range` | **PASS** | 0 observations outside 2002 through their report year |
| `ocr_unmatched_words` | **WARN** | 6214 table-region words not assigned to a cell |
| `ocr_words_including_charts` | **PASS** | 3977558 positioned words, including chart and map labels |
| `oversized_table_matrices` | **WARN** | 43 tables above 2000 matrix cells; review table detection before analysis |
| `pdf_pages` | **PASS** | 16036 pages in this snapshot |
| `source_cells` | **PASS** | 5415901 |
| `source_tables` | **PASS** | 15940 |
| `table_extraction_errors` | **PASS** | 0 table detection/extraction errors in 0 files |
| `translation_memory` | **PASS** | 56899 persistent records |
| `trilingual_coverage` | **PASS** | 52974/52974 texts complete; 0 missing English or Russian |
