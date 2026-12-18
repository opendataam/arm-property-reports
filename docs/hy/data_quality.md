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

Կրկնակի ստուգումը համեմատել է 2026 թվականի հոկտեմբերի և հունիսի ուղղված արժեքները PDF էջերի հետ, հաստատել Աշտարակի, Ապարանի, Թալինի և Մեծամորի նախկին սխալ կապերի բացակայությունը, կատարել CSV և Parquet կետային ստուգումներ և համեմատել DuckDB-ի ու սեղմված պատճենի SHA-256-ը մանիֆեստի հետ։ 2026 թվականի դեկտեմբերի վերանայումը ուղղել է նորմալացման համակարգային սխալները, որից հետո պատճենը վերահավաքվել է՝

- զրո ամբողջ մասով կոտորակներն այլևս չեն բազմապատկվում 1000-ով. `0.125`-ը 0.125 է, ոչ 125 (2 505 արժեք, հիմնականում հեկտարով մակերեսներ),
- վերականգնվել են այն տոկոսները, որոնց `%`-ը OCR-ը կարդացել էր որպես երկու թվանշան. `16.976`-ը դառնում է 16.9 (3 809 արժեք, որոնք նախկինում հասնում էին 420 076%-ի),
- հեռացվել են 3 055 կեղծ դիտարկումներ՝ OCR-ի առանձին հատվածներ, որոնք միացվել էին մեկ թվի (`5 5` → 55), և `մակերես`-ի նման բառային պիտակներ, որոնք փոխարինվել էին սխալ կարդացված թվանշաններով. ուղղվել են միացված հատվածներից կազմված 363 արժեք,
- առանց տարվա ամիս, եռամսյակ կամ կիսամյակ նշող վերնագիրն այժմ պահպանում է այդ ժամանակաշրջանը (`source_period+inferred_year`). նախորդ ժամանակաշրջանների 3 373 սյուն նախկինում ստանում էր զեկուցման ժամանակաշրջանը, օրինակ՝ դեկտեմբերը հունվարյան զեկույցում,
- տողերի պիտակները պահպանում են գնային գոտիները (`Գոտի`), միջինները (`միջին`) և ծանոթագրությունների համարները, իսկ ամիսների անուններն այլևս չեն վերածվում բնակավայրերի (`մայիս` → Մասիս),
- աղբյուրի էջը 2026 թվականի առաջին եռամսյակի PDF-ը տալիս է նաև 2026 թվականի առաջին կիսամյակի վերնագրով. այդ գրառումը գրանցված է `data/catalog/document_issues.csv`-ում և բացառված է վերջին թողարկումների ներկայացումներից։

Պատճենը պարունակում է 1 290 494 դիտարկում, 52 618/52 618 թարգմանություն, 23 Parquet օբյեկտ և QC ERROR չունի։ Բոլոր 44 regression թեստերը անցնում են։ `implausible_values`-ը հաշվում է հավանական սահմաններից դուրս մնացած արժեքները, որոնք հիմնականում առաջանում են ցուցանիշի և միավորի էվրիստիկ դասակարգումից։ Մոտ 200 դիտարկում դեռ ժառանգում է զեկուցման ժամանակաշրջանը, քանի որ վերնագրում պատահական թիվը կարդացվել է որպես անհնար տարի (`invalid_ocr_year_fallbacks`)։ Ստորև բերված WARN-երը մնում են աղբյուրի/OCR-ի վերանայման ցուցիչներ, ոչ հավաքման ձախողումներ։

<!-- GENERATED_QC -->

## Ինքնաշխատ ստուգումներ

| Ստուգում | Կարգավիճակ | Մանրամասներ |
|---|---|---|
| `catalogued_documents` | **PASS** | 467 |
| `continuation_table_context` | **PASS** | 704 continuation tables; 6473 cells recovered from page OCR |
| `document_periods` | **PASS** | 0 unknown periods |
| `downloaded_pdf_files` | **PASS** | 467 files; 2386688816 bytes |
| `duplicate_source_files` | **WARN** | 1 groups of documents sharing one PDF, 1 curated duplicates excluded from the latest views, 0 unresolved (record them in data/catalog/document_issues.csv) |
| `extracted_pdf_files` | **PASS** | 467/467 |
| `files_without_detected_tables` | **PASS** | 0 PDF files without ruled tables; OCR text and words remain available |
| `geography_hierarchy_conflicts` | **PASS** | 0 observations assigned to a parent despite a specific geography in the row label |
| `geography_tag_coverage` | **PASS** | 81.08% tagged |
| `implausible_values` | **WARN** | 12522 observations outside plausible ranges: 333 change_pct above 1000% in absolute value, 4818 share_pct outside 0-100%, 4945 negative counts, areas, values or prices, 2426 prices per m2 above 10M AMD, 10,000 thousand AMD or 25,000 USD |
| `invalid_ocr_year_fallbacks` | **WARN** | 12554 observations inherited the report period after rejecting an impossible OCR year |
| `low_confidence_observations` | **WARN** | 6109 observations with mean OCR confidence below 50 |
| `market_observations` | **PASS** | 1290494 |
| `measure_tag_coverage` | **PASS** | 69.49% classified above other |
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
| `translation_memory` | **PASS** | 56418 persistent records |
| `trilingual_coverage` | **PASS** | 52618/52618 texts complete; 0 missing English or Russian |
