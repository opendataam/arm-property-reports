# Տվյալների որակ

Հեղինակավոր աղբյուրը բնօրինակ PDF-ն է։ OCR-ը և իմաստային դասակարգումը ածանցյալ, սխալվելու հնարավորություն ունեցող շերտեր են։ Ամեն բջիջ պահում է ներդրված և OCR տեքստերը, իսկ ամեն դիտարկում կապված է էջի ու բջջի հետ։

Հատուկ ուշադրություն պահանջում են `numeric_conflict`-ը, OCR-ի ցածր վստահելիությունը, `other` ցուցանիշները և `unknown` միավորները։ Նախազգուշացումը չի նշանակում, որ հրապարակված արժեքը սխալ է. այն ցույց է տալիս տեսողական ստուգման կարիքը։ Գծապատկերներն ու չաղյուսակված բովանդակությունը պահվում են որպես OCR բառեր, բայց չեն նորմալացվում որպես աղյուսակային փաստեր։

## Վերականգնումների հաշվառում և ստուգված պատճեն

`continuation_table_context`-ը միտումնավոր վերաբերում է միայն շարունակող աղյուսակներին։ Ընթացիկ ստուգված պատճենում այն ցույց է տալիս 704 աղյուսակ և 6 473 վերականգնված բջիջ։ Բոլոր բնօրինակ աղյուսակներում վերականգնված են 193 094 բջիջ՝ 8 363 աղյուսակներում։ Տարբերությունը կարելի է ստուգել ուղղակի՝

```sql
SELECT count(*) FILTER (WHERE continuation_from_table_id IS NOT NULL) AS continuation_tables,
       sum(page_ocr_recovered_cells) FILTER (WHERE continuation_from_table_id IS NOT NULL)
           AS continuation_recovered_cells,
       sum(page_ocr_recovered_cells) AS all_recovered_cells,
       count(*) FILTER (WHERE page_ocr_recovered_cells > 0) AS tables_with_recovery
FROM source_table;
```

Կրկնակի ստուգումը համեմատել է 2026 թվականի հոկտեմբերի և հունիսի ուղղված արժեքները PDF էջերի հետ, հաստատել Աշտարակի, Ապարանի, Թալինի և Մեծամորի նախկին սխալ կապերի բացակայությունը, կատարել CSV և Parquet կետային ստուգումներ և համեմատել DuckDB-ի ու սեղմված պատճենի SHA-256-ը մանիֆեստի հետ։ Պատճենը պարունակում է 1 293 520 դիտարկում, 50 986/50 986 թարգմանություն, 22 Parquet օբյեկտ և QC ERROR չունի։ Բոլոր 30 regression թեստերը անցնում են։ Ստորև բերված WARN-երը մնում են աղբյուրի/OCR-ի վերանայման ցուցիչներ, ոչ հավաքման ձախողումներ։

<!-- GENERATED_QC -->

## Ինքնաշխատ ստուգումներ

| Ստուգում | Կարգավիճակ | Մանրամասներ |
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
