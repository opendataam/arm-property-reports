from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]

TEXT = {
    "en": {
        "title": "Armenia real-estate market reports: DuckDB examples",
        "intro": "This notebook uses the collected Armenian PDF publications. Labels are available in Armenian, English and Russian. Machine translation and OCR are derived layers; the source PDF is authoritative.",
        "setup": "Open the database read-only and display automated quality checks.",
        "catalogue": "Catalogue coverage",
        "catalogue_text": "All publication editions are counted here, including repeated periods. The chart shows the number of source PDFs by reference year.",
        "latest": "Latest editions and trilingual titles",
        "latest_text": "`v_latest_document` removes duplicate editions within the same year, period and report family, and documents with a curated source defect (`exclude_from_latest`). All editions remain in `v_document`, where `source_issue` explains any flag.",
        "measures": "Main numeric data",
        "measures_text": "`market_observation` is a long-format representation of numeric table cells. `other` is an explicit unclassified category, not a zero value.",
        "transactions": "Transactions in the latest monthly report",
        "transactions_text": "These are individual matching source cells, not an aggregated official total. Page and URL fields allow visual verification; duplicate table contexts are intentionally retained.",
        "geography": "Geographic labels",
        "geography_text": "Exact canonical geography labels are compared across matching cells. Minimum, maximum and source-cell count expose repeated or inconsistent mappings without hiding them in an average.",
        "prices": "Prices and special reports",
        "prices_text": "Price-per-area observations retain their published AMD/USD units. The second query demonstrates the new-apartment and individual-house families.",
        "translations": "Trilingual translation memory",
        "translations_text": "Search the persistent translation memory. `reviewed = false` means machine translation has not been manually reviewed.",
        "ocr": "Charts, OCR and lineage",
        "ocr_text": "Chart values are positioned OCR words rather than normalized observations. Numeric conflicts preserve both embedded and OCR interpretations for review.",
        "provenance": "Trace one observation to its source cell",
        "trend": "Transaction trends",
        "trend_text": "The exact Armenia purchase-sale label series with the most monthly periods is selected automatically. Points are medians of matching source cells; the line is a three-observation rolling median. Missing periods remain missing, and this is not an official aggregate index.",
        "seasonality": "Seasonality by calendar month",
        "seasonality_text": "Bars show the median of the selected transaction series for each calendar month. Labels also report the number of available periods, so sparse months are not mistaken for a strong seasonal pattern.",
        "price_trend": "Apartment price trends",
        "price_trend_text": "Up to four exact geography/label series with the most monthly periods since 2018 are plotted. One published `unit_code` is selected for the whole chart; currencies and incompatible units are never mixed. Each panel has an independent y-axis. Medians summarize repeated matching cells without hiding their count.",
        "anomalies": "Robust anomaly candidates",
        "anomalies_text": "For the longest selected price series, changes between consecutive available periods are compared with their median and median absolute deviation (MAD); comparisons across calendar gaps are skipped. Current-period points with |robust z| > 3.5 are highlighted on both the level and change panels. These are candidates for visual source review: market changes, sparse periods, classification problems and OCR issues can all produce outliers.",
        "quality_charts": "Extraction quality over time",
        "quality_charts_text": "The chart compares native/OCR numeric-conflict rates with the share of low-confidence observations by report year. These are extraction-quality indicators, not measures of error in the published market values.",
        "year": "Year", "documents": "Documents", "observations": "Observations", "period": "Period",
        "value": "Value", "median": "Median", "rolling": "Three-observation rolling median", "month": "Month",
        "source_cells": "Source cells", "published_unit": "Selected published unit", "robust_z": "Robust z-score",
        "example_page": "Example page", "example_source": "Example source URL",
        "conflict_rate": "Native/OCR numeric conflicts", "low_confidence_rate": "Low-confidence observations",
        "no_anomalies": "No observations exceed the robust z-score threshold.",
        "close": "Close the read-only connection.",
    },
    "ru": {
        "title": "Доклады о рынке недвижимости Армении: примеры DuckDB",
        "intro": "Тетрадь использует собранные армянские PDF. Подписи доступны на армянском, английском и русском. Машинный перевод и OCR — производные слои; авторитетный источник — исходный PDF.",
        "setup": "Откроем базу только для чтения и выведем автоматические проверки качества.",
        "catalogue": "Покрытие каталога",
        "catalogue_text": "Здесь учитываются все редакции, включая повторные периоды. График показывает количество исходных PDF по отчётным годам.",
        "latest": "Последние редакции и трёхъязычные названия",
        "latest_text": "`v_latest_document` убирает повторные редакции одного года, периода и серии, а также документы с курируемым дефектом источника (`exclude_from_latest`). Все редакции остаются в `v_document`, где `source_issue` объясняет пометку.",
        "measures": "Основные числовые данные",
        "measures_text": "`market_observation` — длинный формат числовых ячеек таблиц. `other` — явно неклассифицированная категория, а не нулевое значение.",
        "transactions": "Сделки в последнем месячном докладе",
        "transactions_text": "Это отдельные подходящие ячейки, а не агрегированный официальный итог. Страница и URL позволяют проверить источник; повторные табличные контексты сохранены.",
        "geography": "Географические подписи",
        "geography_text": "Сравниваются ячейки с точными каноническими географическими названиями. Минимум, максимум и число ячеек показывают повторы и расхождения без скрытого усреднения.",
        "prices": "Цены и специальные доклады",
        "prices_text": "Наблюдения цены за площадь сохраняют опубликованные единицы AMD/USD. Второй запрос показывает серии новостроек и индивидуальных домов.",
        "translations": "Трёхъязычная память переводов",
        "translations_text": "Поиск по постоянной памяти переводов. `reviewed = false` означает отсутствие ручной проверки машинного перевода.",
        "ocr": "Диаграммы, OCR и происхождение",
        "ocr_text": "Числа диаграмм — OCR-слова с координатами, а не нормализованные наблюдения. При числовых конфликтах сохраняются встроенное и OCR-прочтения.",
        "provenance": "Прослеживание наблюдения до исходной ячейки",
        "trend": "Динамика сделок",
        "trend_text": "Автоматически выбирается точная серия подписей купли-продажи по Армении с наибольшим числом месячных периодов. Точки — медианы совпадающих исходных ячеек, линия — скользящая медиана трёх наблюдений. Пропущенные периоды не заполняются; это не официальный сводный индекс.",
        "seasonality": "Сезонность по календарным месяцам",
        "seasonality_text": "Столбцы показывают медиану выбранной серии сделок для каждого календарного месяца. В подписях также указано число доступных периодов, чтобы малый объём данных не выглядел устойчивой сезонной закономерностью.",
        "price_trend": "Тренды цен на квартиры",
        "price_trend_text": "Показаны до четырёх точных географических и табличных серий с наибольшим числом месячных периодов с 2018 года. Для всего графика выбирается один опубликованный `unit_code`: валюты и несовместимые единицы не смешиваются. Шкалы Y на панелях независимы. Медианы агрегируют повторяющиеся ячейки, а их количество сохраняется в таблице.",
        "anomalies": "Кандидаты в аномалии по robust Z-оценке",
        "anomalies_text": "Для самой длинной выбранной ценовой серии изменения между соседними доступными периодами сравниваются с их медианой и медианным абсолютным отклонением (MAD); сравнения через календарные разрывы пропускаются. Точки текущего периода с |robust z| > 3,5 выделяются на панелях уровня и изменения. Это кандидаты для визуальной проверки источника: изменения рынка, редкие периоды, ошибки классификации и OCR также могут давать отклонения.",
        "quality_charts": "Качество извлечения по годам",
        "quality_charts_text": "График сравнивает долю числовых конфликтов native/OCR с долей наблюдений с низкой уверенностью OCR по годам доклада. Это показатели качества извлечения, а не доля ошибок в опубликованных рыночных значениях.",
        "year": "Год", "documents": "Документы", "observations": "Наблюдения", "period": "Период",
        "value": "Значение", "median": "Медиана", "rolling": "Скользящая медиана трёх наблюдений", "month": "Месяц",
        "source_cells": "Исходные ячейки", "published_unit": "Выбранная опубликованная единица", "robust_z": "Robust Z-оценка",
        "example_page": "Пример страницы", "example_source": "Пример URL источника",
        "conflict_rate": "Числовые конфликты native/OCR", "low_confidence_rate": "Наблюдения с низкой уверенностью OCR",
        "no_anomalies": "Наблюдения не превышают порог robust Z-оценки.",
        "close": "Закроем соединение, открытое только для чтения.",
    },
    "hy": {
        "title": "Հայաստանի անշարժ գույքի շուկայի զեկույցներ՝ DuckDB օրինակներ",
        "intro": "Այս նոթբուքը օգտագործում է հավաքված հայերեն PDF հրապարակումները։ Պիտակները հասանելի են հայերեն, անգլերեն և ռուսերեն։ Մեքենայական թարգմանությունն ու OCR-ը ածանցյալ շերտեր են. հեղինակավոր աղբյուրը բնօրինակ PDF-ն է։",
        "setup": "Բացենք բազան միայն կարդալու ռեժիմով և ցուցադրենք որակի ինքնաշխատ ստուգումները։",
        "catalogue": "Ցանկի ծածկույթ",
        "catalogue_text": "Հաշվված են բոլոր թողարկումները՝ ներառյալ կրկնվող ժամանակաշրջանները։ Գծապատկերը ցույց է տալիս բնօրինակ PDF-ների քանակը ըստ հաշվետու տարու։",
        "latest": "Վերջին թողարկումներ և եռալեզու վերնագրեր",
        "latest_text": "`v_latest_document`-ը բաց է թողնում նույն տարու, ժամանակաշրջանի և ընտանիքի կրկնությունները, ինչպես նաև աղբյուրի խմբագրված թերություն ունեցող փաստաթղթերը (`exclude_from_latest`)։ Բոլոր թողարկումները մնում են `v_document`-ում, որտեղ `source_issue`-ը բացատրում է նշումը։",
        "measures": "Հիմնական թվային տվյալներ",
        "measures_text": "`market_observation`-ը աղյուսակային թվային բջիջների երկար ձևաչափ է։ `other`-ը բացահայտ չդասակարգված կատեգորիա է, ոչ զրոյական արժեք։",
        "transactions": "Գործարքներ վերջին ամսական զեկույցում",
        "transactions_text": "Սրանք առանձին համապատասխան բջիջներ են, ոչ հավաքական պաշտոնական գումար։ Էջը և URL-ը թույլ են տալիս ստուգել աղբյուրը. կրկնվող համատեքստերը պահպանված են։",
        "geography": "Աշխարհագրական պիտակներ",
        "geography_text": "Համեմատվում են ճշգրիտ կանոնական աշխարհագրական պիտակներ ունեցող բջիջները։ Նվազագույնը, առավելագույնը և բջիջների քանակը ցույց են տալիս կրկնություններն ու տարբերությունները՝ առանց միջինացնելու։",
        "prices": "Գներ և հատուկ զեկույցներ",
        "prices_text": "Մակերեսի միավորի գները պահպանում են հրապարակված AMD/USD միավորները։ Երկրորդ հարցումը ցույց է տալիս նորակառույց և անհատական տների ընտանիքները։",
        "translations": "Եռալեզու թարգմանության հիշողություն",
        "translations_text": "Որոնում մշտական թարգմանության հիշողությունում։ `reviewed = false`-ը նշանակում է, որ մեքենայական թարգմանությունը ձեռքով չի ստուգված։",
        "ocr": "Գծապատկերներ, OCR և ծագում",
        "ocr_text": "Գծապատկերների թվերը կոորդինատներով OCR բառեր են, ոչ նորմալացված դիտարկումներ։ Թվային հակասություններում պահվում են ներդրված և OCR կարդացումները։",
        "provenance": "Դիտարկման կապը բնօրինակ բջջի հետ",
        "trend": "Գործարքների դինամիկա",
        "trend_text": "Ինքնաշխատ ընտրվում է Հայաստանի առուվաճառքի ճշգրիտ պիտակների ամենաերկար ամսական շարքը։ Կետերը համապատասխան բնօրինակ բջիջների մեդիաններն են, գիծը՝ երեք դիտարկումների շարժական մեդիանը։ Բաց ժամանակաշրջանները չեն լրացվում. սա պաշտոնական ամփոփ ինդեքս չէ։",
        "seasonality": "Սեզոնայնություն՝ ըստ օրացուցային ամիսների",
        "seasonality_text": "Սյուները ցույց են տալիս ընտրված գործարքների շարքի մեդիանը յուրաքանչյուր օրացուցային ամսվա համար։ Պիտակներում նշված է նաև հասանելի ժամանակաշրջանների թիվը, որպեսզի քիչ տվյալները չընդունվեն որպես կայուն սեզոնային օրինաչափություն։",
        "price_trend": "Բնակարանների գների միտումներ",
        "price_trend_text": "Ցուցադրվում են 2018 թվականից ամենաշատ ամսական ժամանակաշրջաններ ունեցող մինչև չորս ճշգրիտ աշխարհագրական/աղյուսակային շարքեր։ Ամբողջ գծապատկերի համար ընտրվում է մեկ հրապարակված `unit_code`. արժույթներն ու անհամատեղելի միավորները չեն խառնվում։ Յուրաքանչյուր վահանակ ունի Y-ի անկախ սանդղակ։ Մեդիանները ամփոփում են կրկնվող բջիջները՝ պահպանելով դրանց թիվը։",
        "anomalies": "Անոմալիաների թեկնածուներ՝ robust Z-գնահատականով",
        "anomalies_text": "Ընտրված ամենաերկար գնային շարքում հաջորդական հասանելի ժամանակաշրջանների փոփոխությունները համեմատվում են իրենց մեդիանի և մեդիանային բացարձակ շեղման (MAD) հետ. օրացուցային բացերը չեն համեմատվում։ |robust z| > 3.5 ունեցող ընթացիկ ժամանակաշրջանի կետերը ընդգծվում են արժեքի և փոփոխության վահանակներում։ Սրանք բնօրինակի տեսողական ստուգման թեկնածուներ են. շուկայի փոփոխությունները, հազվագյուտ ժամանակաշրջանները, դասակարգման և OCR-ի խնդիրները նույնպես կարող են շեղումներ առաջացնել։",
        "quality_charts": "Արդյունահանման որակը՝ ըստ տարիների",
        "quality_charts_text": "Գծապատկերը համեմատում է native/OCR թվային հակասությունների և OCR-ի ցածր վստահելիություն ունեցող դիտարկումների տեսակարար կշիռները՝ ըստ հաշվետու տարու։ Սրանք արդյունահանման որակի ցուցիչներ են, ոչ հրապարակված շուկայական արժեքների սխալների չափը։",
        "year": "Տարի", "documents": "Փաստաթղթեր", "observations": "Դիտարկումներ", "period": "Ժամանակաշրջան",
        "value": "Արժեք", "median": "Մեդիան", "rolling": "Երեք դիտարկումների շարժական մեդիան", "month": "Ամիս",
        "source_cells": "Բնօրինակ բջիջներ", "published_unit": "Ընտրված հրապարակված միավոր", "robust_z": "Robust Z-գնահատական",
        "example_page": "Օրինակի էջ", "example_source": "Օրինակի աղբյուրի URL",
        "conflict_rate": "Native/OCR թվային հակասություններ", "low_confidence_rate": "OCR-ի ցածր վստահելիություն ունեցող դիտարկումներ",
        "no_anomalies": "Ոչ մի դիտարկում չի գերազանցում robust Z-գնահատականի շեմը։",
        "close": "Փակենք միայն կարդալու ռեժիմի միացումը։",
    },
}


def generate(lang: str):
    t = TEXT[lang]
    nb = nbformat.v4.new_notebook()
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nb.metadata["language_info"] = {"name": "python", "version": "3.11"}

    def md(text):
        nb.cells.append(nbformat.v4.new_markdown_cell(text))

    def code(text):
        nb.cells.append(nbformat.v4.new_code_cell(text.strip()))

    md(f"# {t['title']}\n\n{t['intro']}\n\nSource: [Cadastre Committee](https://cadastre.gov.am/շուկայի-վերլուծություն).")
    md(f"## {t['setup']}")
    code("""
from pathlib import Path
from textwrap import shorten
import duckdb
import pandas as pd
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter

root = Path.cwd().resolve()
while not (root / "data" / "arm_property_reports.duckdb").exists() and root != root.parent:
    root = root.parent
db_path = root / "data" / "arm_property_reports.duckdb"
if not db_path.exists():
    raise FileNotFoundError("Run make build or make decompress first")
con = duckdb.connect(str(db_path), read_only=True)
pd.set_option("display.max_colwidth", 100)
COLORS = ["#2563EB", "#F59E0B", "#059669", "#7C3AED", "#DC2626", "#0891B2"]
plt.rcParams.update({
    "figure.figsize": (12, 5),
    "figure.dpi": 120,
    "savefig.dpi": 160,
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "axes.labelcolor": "#334155",
    "axes.edgecolor": "#CBD5E1",
    "axes.prop_cycle": plt.cycler(color=COLORS),
    "font.size": 10,
    "legend.frameon": False,
    "xtick.color": "#475569",
    "ytick.color": "#475569",
})

def style_axes(ax, grid_axis="y"):
    ax.grid(True, axis=grid_axis, color="#E2E8F0", linewidth=0.8, alpha=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    return ax

def finish_figure(fig):
    fig.tight_layout()
    plt.show()
    plt.close(fig)

def date_axis(ax):
    locator = mdates.AutoDateLocator(minticks=5, maxticks=10)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))

def matching_series(frame, keys, key):
    mask = pd.Series(True, index=frame.index)
    for column, expected in zip(keys, key, strict=True):
        mask &= frame[column].isna() if pd.isna(expected) else frame[column].eq(expected)
    return frame.loc[mask].sort_values("period").copy()

def longest_series(frame, keys):
    sizes = frame.groupby(keys, dropna=False)["period"].nunique()
    key = sizes.idxmax()
    return matching_series(frame, keys, key), int(sizes.max())

def gap_safe(frame, value_columns, max_gap_days=100):
    blocks = frame["period"].diff().dt.days.gt(max_gap_days).cumsum()
    pieces = []
    for _, block in frame.groupby(blocks):
        if pieces:
            spacer = block.iloc[[0]].copy()
            spacer[value_columns] = float("nan")
            pieces.append(spacer)
        pieces.append(block)
    return pd.concat(pieces, ignore_index=True)

def robust_z(values):
    median = values.median()
    scale = (values - median).abs().median()
    if scale == 0:
        scale = (values.quantile(0.75) - values.quantile(0.25)) / 1.349
    if scale == 0:
        return median, scale, pd.Series(0.0, index=values.index)
    return median, scale, 0.6745 * (values - median) / scale

qc = con.execute("SELECT * FROM qc_summary ORDER BY check_name").df()
display(qc)
assert not (qc["status"] == "ERROR").any()
""")
    md(f"## {t['catalogue']}\n\n{t['catalogue_text']}")
    code(f"""
coverage = con.execute('''
    SELECT reference_year, count(*) AS documents, sum(page_count) AS pages,
           sum(table_count) AS tables, sum(observation_count) AS observations
    FROM v_document
    GROUP BY ALL ORDER BY reference_year
''').df()
display(coverage)
fig, ax = plt.subplots()
positions = range(len(coverage))
bars = ax.bar(positions, coverage["documents"], color=COLORS[0], width=0.75)
ax.bar_label(bars, labels=[f"{{value:,.0f}}" for value in coverage["documents"]], padding=3, fontsize=8)
ax.set_xticks(list(positions), coverage["reference_year"].astype(str), rotation=45, ha="right")
ax.set(title={t['catalogue']!r}, xlabel={t['year']!r}, ylabel={t['documents']!r})
ax.yaxis.set_major_formatter(StrMethodFormatter("{{x:,.0f}}"))
ax.margins(y=0.12)
style_axes(ax)
finish_figure(fig)
""")
    md(f"## {t['latest']}\n\n{t['latest_text']}")
    code(f"""
latest_documents = con.execute('''
    SELECT reference_year, period_type, title_hy, title_en, title_ru,
           report_family, page_count, table_count, observation_count, file_url
    FROM v_latest_document
    ORDER BY reference_year DESC, period_end_month DESC, report_family
    LIMIT 20
''').df()
display(latest_documents)
latest = con.execute('''
    SELECT document_id, title_{lang} AS title, reference_year, period_end_month
    FROM v_document
    WHERE report_family = 'market' AND period_type = 'month'
    ORDER BY reference_year DESC, period_end_month DESC LIMIT 1
''').df().iloc[0]
latest_id = latest["document_id"]
display(latest.to_frame())
""")
    md(f"## {t['measures']}\n\n{t['measures_text']}")
    code(f"""
measures = con.execute('''
    SELECT measure_code, measure_{lang} AS measure, unit_code, count(*) AS observations
    FROM v_market_observation
    GROUP BY ALL ORDER BY observations DESC
''').df()
display(measures)
measure_totals = con.execute('''
    SELECT m.name_{lang} AS measure, count(*) AS observations
    FROM v_market_observation o JOIN dim_measure m USING (measure_code)
    GROUP BY ALL ORDER BY observations DESC
''').df()
plot_data = measure_totals.head(15).sort_values("observations")
fig, ax = plt.subplots(figsize=(12, 7))
bars = ax.barh(plot_data["measure"], plot_data["observations"], color=COLORS[0])
ax.bar_label(bars, labels=[f"{{value:,.0f}}" for value in plot_data["observations"]], padding=4, fontsize=9)
ax.set(title={t['measures']!r}, xlabel={t['observations']!r}, ylabel="")
ax.xaxis.set_major_formatter(StrMethodFormatter("{{x:,.0f}}"))
ax.margins(x=0.14)
style_axes(ax, grid_axis="x")
finish_figure(fig)
""")
    md(f"## {t['transactions']}\n\n{t['transactions_text']}")
    code(f"""
transactions = con.execute('''
    SELECT transaction_type_{lang} AS transaction_type, row_label_{lang} AS row_label,
           column_label_{lang} AS column_label, value, unit_code,
           page_number, row_num, col_num, source_url
    FROM v_market_observation
    WHERE document_id = ? AND measure_code = 'transaction_count'
      AND transaction_type_code IS NOT NULL AND geography_code = 'armenia'
      AND observation_year = report_year
      AND observation_start_month = report_start_month
    ORDER BY table_id, row_num, col_num
    LIMIT 100
''', [latest_id]).df()
display(transactions)
""")
    md(f"## {t['trend']}\n\n{t['trend_text']}")
    code(f"""
transaction_series = con.execute('''
    SELECT make_date(observation_year, observation_start_month, 1) AS period,
           geography_code, geography_{lang} AS geography, property_type_code, transaction_type_code,
           transaction_type_{lang} AS transaction_type, row_label_hy, row_label_{lang} AS row_label,
           median(value) AS median_value, count(*) AS source_cells
    FROM v_market_observation_latest
    WHERE measure_code = 'transaction_count' AND transaction_type_code = 'purchase_sale'
      AND property_type_code = 'real_estate' AND geography_code = 'armenia'
      AND unit_code = 'count' AND observation_period_type = 'month'
    GROUP BY ALL
''').df()
trend_keys = ["geography_code", "property_type_code", "transaction_type_code", "row_label_hy"]
transaction_trend, trend_periods = longest_series(transaction_series, trend_keys)
transaction_trend["rolling_median"] = transaction_trend["median_value"].rolling(3, center=True, min_periods=1).median()
transaction_plot = gap_safe(transaction_trend, ["median_value", "rolling_median"])
display(transaction_trend[[
    "period", "geography", "row_label", "median_value", "rolling_median", "source_cells"
]].tail(12))
fig, ax = plt.subplots(figsize=(13, 5.5))
series_title = shorten(
    f"{{transaction_trend['row_label'].iloc[0]}} · {{transaction_trend['transaction_type'].iloc[0]}}",
    width=100,
    placeholder="…",
)
ax.plot(
    transaction_plot["period"], transaction_plot["median_value"],
    color=COLORS[0], alpha=0.35, marker="o", markersize=4, linewidth=1.2, label={t['median']!r},
)
ax.plot(
    transaction_plot["period"], transaction_plot["rolling_median"],
    color=COLORS[0], linewidth=2.4, label={t['rolling']!r},
)
ax.set(title=f"{t['trend']}: {{series_title}}", xlabel={t['period']!r}, ylabel={t['value']!r})
ax.yaxis.set_major_formatter(StrMethodFormatter("{{x:,.0f}}"))
ax.legend(loc="upper left")
date_axis(ax)
style_axes(ax)
finish_figure(fig)
""")
    md(f"## {t['seasonality']}\n\n{t['seasonality_text']}")
    code(f"""
seasonal = (
    transaction_trend.assign(month=transaction_trend["period"].dt.month)
    .groupby("month")
    .agg(median_value=("median_value", "median"), observations=("median_value", "size"))
    .reindex(range(1, 13))
)
display(seasonal)
fig, ax = plt.subplots()
bars = ax.bar(seasonal.index, seasonal["median_value"], color=COLORS[2], width=0.72)
for patch, (_, row) in zip(bars, seasonal.iterrows(), strict=True):
    if pd.notna(row["median_value"]):
        ax.text(
            patch.get_x() + patch.get_width() / 2,
            patch.get_height(),
            f"{{row['median_value']:,.0f}} (n={{int(row['observations'])}})",
            ha="center", va="bottom", fontsize=8,
        )
ax.set(title={t['seasonality']!r}, xlabel={t['month']!r}, ylabel={t['median']!r})
ax.set_xticks(range(1, 13))
ax.yaxis.set_major_formatter(StrMethodFormatter("{{x:,.0f}}"))
ax.margins(y=0.18)
style_axes(ax)
finish_figure(fig)
""")
    md(f"## {t['geography']}\n\n{t['geography_text']}")
    code(f"""
geography = con.execute('''
    SELECT geography_{lang} AS geography, geography_level,
           count(*) AS source_cells, min(value) AS min_value, max(value) AS max_value
    FROM v_market_observation
    WHERE document_id = ? AND measure_code = 'transaction_count'
      AND row_label_hy = geography_hy
      AND observation_year = report_year
      AND observation_start_month = report_start_month
    GROUP BY ALL HAVING count(*) > 0
    ORDER BY geography_level, geography
''', [latest_id]).df()
display(geography)
""")
    md(f"## {t['prices']}\n\n{t['prices_text']}")
    code(f"""
prices = con.execute('''
    SELECT observation_year, observation_period_type, geography_{lang} AS geography,
           property_type_{lang} AS property_type, row_label_{lang} AS row_label,
           column_label_{lang} AS column_label, value, unit_{lang} AS unit,
           page_number, source_url
    FROM v_market_observation_latest
    WHERE unit_code IN ('amd_per_sqm', 'thousand_amd_per_sqm', 'usd_per_sqm', 'unknown_per_sqm')
    ORDER BY observation_year DESC, observation_start_month DESC, geography
    LIMIT 50
''').df()
display(prices)
special = con.execute('''
    SELECT reference_year, period_type, report_family, title_{lang} AS title,
           page_count, table_count, observation_count, file_url
    FROM v_document WHERE report_family <> 'market'
    ORDER BY reference_year DESC, report_family
''').df()
display(special)
""")
    md(f"## {t['price_trend']}\n\n{t['price_trend_text']}")
    code(f"""
price_series = con.execute('''
    SELECT make_date(observation_year, observation_start_month, 1) AS period,
           geography_code, geography_{lang} AS geography, property_type_code,
           row_label_hy, row_label_{lang} AS row_label,
           unit_code, median(value) AS median_value, count(*) AS source_cells,
           min(page_number) AS example_page, min(source_url) AS example_source_url
    FROM v_market_observation_latest
    WHERE measure_code = 'average_price_sqm' AND property_type_code = 'apartment'
      AND observation_period_type = 'month' AND observation_year >= 2018
      AND geography_code IS NOT NULL
      AND unit_code IN ('amd_per_sqm', 'thousand_amd_per_sqm', 'unknown_per_sqm')
    GROUP BY ALL
''').df()
selected_unit = price_series.groupby("unit_code").size().idxmax()
price_series = price_series.loc[price_series["unit_code"].eq(selected_unit)].copy()
price_keys = ["geography_code", "property_type_code", "row_label_hy", "unit_code"]
price_counts = price_series.groupby(price_keys, dropna=False)["period"].nunique().nlargest(4)
print(f"{t['published_unit']}: {{selected_unit}}")
display(price_counts.rename("periods").to_frame())
selected_series = [gap_safe(matching_series(price_series, price_keys, key), ["median_value"]) for key in price_counts.index]
fig, axes = plt.subplots(2, 2, figsize=(13, 8), sharex=True)
for index, (ax, series) in enumerate(zip(axes.flat, selected_series, strict=False)):
    label = shorten(f"{{series['geography'].iloc[0]}} · {{series['row_label'].iloc[0]}}", width=55, placeholder="…")
    ax.plot(
        series["period"], series["median_value"],
        color=COLORS[index], marker="o", markersize=3.5, linewidth=1.8,
    )
    ax.set_title(label, fontsize=11, fontweight="normal")
    ax.yaxis.set_major_formatter(StrMethodFormatter("{{x:,.0f}}"))
    ax.set_xlabel({t['period']!r})
    date_axis(ax)
    style_axes(ax)
for ax in axes.flat[len(selected_series):]:
    ax.axis("off")
fig.suptitle({t['price_trend']!r}, fontsize=15, fontweight="bold")
fig.supylabel(f"{t['value']} · {{selected_unit}}")
finish_figure(fig)
""")
    md(f"## {t['anomalies']}\n\n{t['anomalies_text']}")
    code(f"""
anomaly_series, anomaly_periods = longest_series(price_series, price_keys)
anomaly_median = anomaly_series["median_value"].median()
anomaly_series["period_change"] = anomaly_series["median_value"].diff()
long_gaps = anomaly_series["period"].diff().dt.days.gt(100)
anomaly_series.loc[long_gaps, "period_change"] = float("nan")
valid_changes = anomaly_series["period_change"].dropna()
change_median, change_scale, change_z = robust_z(valid_changes)
anomaly_series["robust_z"] = change_z.reindex(anomaly_series.index)
anomalies = anomaly_series.loc[anomaly_series["robust_z"].abs().gt(3.5)].copy()
anomaly_plot = gap_safe(anomaly_series, ["median_value", "period_change"])
fig, (ax, change_ax) = plt.subplots(
    2, 1, figsize=(13, 8), sharex=True, gridspec_kw={{"height_ratios": [2, 1]}},
)
ax.plot(
    anomaly_plot["period"], anomaly_plot["median_value"],
    color=COLORS[0], marker="o", markersize=4, linewidth=1.8, label={t['value']!r},
)
ax.axhline(anomaly_median, color="#475569", linestyle="--", linewidth=1.4, label={t['median']!r})
change_ax.plot(
    anomaly_plot["period"], anomaly_plot["period_change"],
    color=COLORS[0], linewidth=1.4, label="Δ",
)
change_ax.axhline(change_median, color="#475569", linestyle="--", linewidth=1.2)
if change_scale > 0:
    threshold = 3.5 * change_scale / 0.6745
    change_ax.axhline(change_median + threshold, color=COLORS[4], linestyle=":", linewidth=1.2)
    change_ax.axhline(
        change_median - threshold, color=COLORS[4], linestyle=":", linewidth=1.2, label="±3.5 robust z",
    )
if not anomalies.empty:
    for target, value_column in ((ax, "median_value"), (change_ax, "period_change")):
        target.scatter(
            anomalies["period"], anomalies[value_column],
            color=COLORS[4], edgecolor="white", linewidth=0.8, s=70, zorder=5, label={t['anomalies']!r},
        )
    annotated = anomalies.assign(abs_z=anomalies["robust_z"].abs()).nlargest(5, "abs_z")
    for _, row in annotated.iterrows():
        ax.annotate(
            row["period"].strftime("%Y-%m"),
            (row["period"], row["median_value"]),
            xytext=(0, 12), textcoords="offset points", ha="center", fontsize=9,
        )
ax.set(title={t['anomalies']!r}, ylabel=f"{t['value']} · {{selected_unit}}")
change_ax.set(xlabel={t['period']!r}, ylabel=f"Δ · {{selected_unit}}")
for target in (ax, change_ax):
    target.yaxis.set_major_formatter(StrMethodFormatter("{{x:,.0f}}"))
    target.legend(loc="upper left")
    style_axes(target)
date_axis(change_ax)
finish_figure(fig)
anomaly_columns = [
    "period", "geography", "row_label", "median_value", "period_change", "source_cells",
    "robust_z", "example_page", "example_source_url",
]
if anomalies.empty:
    print({t['no_anomalies']!r})
else:
    anomalies["robust_z"] = anomalies["robust_z"].round(2)
    display(anomalies[anomaly_columns].sort_values("period", ascending=False))
""")
    md(f"## {t['translations']}\n\n{t['translations_text']}")
    code("""
translations = con.execute('''
    SELECT hy, en, ru, method, reviewed
    FROM translation
    WHERE hy LIKE '%բնակարան%'
    ORDER BY length(hy), hy LIMIT 40
''').df()
display(translations)
""")
    md(f"## {t['ocr']}\n\n{t['ocr_text']}")
    code("""
chart_words = con.execute('''
    SELECT page_number, text, bbox, ocr_confidence
    FROM raw_word
    WHERE file_id = ? AND regexp_matches(text, '[0-9]')
    ORDER BY page_number, word_index LIMIT 50
''', [latest_id]).df()
display(chart_words)
conflicts = con.execute('''
    SELECT page_number, row_num, col_num, native_text, ocr_text,
           native_value_number, ocr_value_number, ocr_confidence
    FROM v_source_cell WHERE numeric_conflict LIMIT 30
''').df()
display(conflicts)
""")
    md(f"## {t['quality_charts']}\n\n{t['quality_charts_text']}")
    code(f"""
quality_by_year = con.execute('''
    WITH cell_quality AS (
        SELECT d.reference_year, count(*) AS source_cells,
               100.0 * count(*) FILTER (WHERE c.numeric_conflict) / count(*) AS conflict_pct
        FROM source_cell c
        JOIN source_table t USING (table_id)
        JOIN meta_file f ON f.file_id = t.file_id
        JOIN meta_document d ON d.document_id = f.document_id
        GROUP BY ALL
    ),
    observation_quality AS (
        SELECT d.reference_year,
               100.0 * count(*) FILTER (WHERE o.ocr_confidence < 50) / count(*) AS low_confidence_pct
        FROM market_observation o
        JOIN meta_document d USING (document_id)
        GROUP BY ALL
    )
    SELECT c.reference_year, c.source_cells,
           round(c.conflict_pct, 3) AS conflict_pct,
           round(o.low_confidence_pct, 3) AS low_confidence_pct
    FROM cell_quality c JOIN observation_quality o USING (reference_year)
    ORDER BY reference_year
''').df()
display(quality_by_year)
fig, ax = plt.subplots(figsize=(13, 5.5))
ax.plot(
    quality_by_year["reference_year"], quality_by_year["conflict_pct"],
    color=COLORS[1], marker="o", linewidth=1.8, label={t['conflict_rate']!r},
)
ax.plot(
    quality_by_year["reference_year"], quality_by_year["low_confidence_pct"],
    color=COLORS[3], marker="o", linewidth=1.8, label={t['low_confidence_rate']!r},
)
ax.set(title={t['quality_charts']!r}, xlabel={t['year']!r}, ylabel="%")
ax.set_xticks(quality_by_year["reference_year"])
ax.tick_params(axis="x", rotation=45)
ax.yaxis.set_major_formatter(StrMethodFormatter("{{x:.2f}}%"))
ax.legend(loc="upper left")
style_axes(ax)
finish_figure(fig)
""")
    md(f"## {t['provenance']}")
    code("""
lineage = con.execute('''
    SELECT o.observation_id, o.value, o.row_label_hy, o.column_label_hy,
           o.page_number, o.row_num, o.col_num, o.source_url, o.source_sha256,
           c.native_text, c.ocr_text, c.numeric_conflict
    FROM v_market_observation o
    JOIN source_cell c USING (table_id, row_num, col_num)
    WHERE o.document_id = ?
    ORDER BY o.table_id, o.row_num, o.col_num LIMIT 1
''', [latest_id]).df()
display(lineage.T)
""")
    md(t["close"])
    code("con.close()")
    return nb


if __name__ == "__main__":
    for language in ("en", "hy", "ru"):
        path = ROOT / "docs" / language / "examples.ipynb"
        path.parent.mkdir(parents=True, exist_ok=True)
        notebook = generate(language)
        nbformat.write(notebook, path)
        print(f"{path}: {len(notebook.cells)} cells")
