from pathlib import Path

import duckdb

from . import config

TEXT = {
    "en": {
        "inventory": "Inventory", "summary": "Collected snapshot", "documents": "Documents", "pages": "Pages",
        "tables": "Tables", "observations": "Observations", "year": "Year", "family": "Report family",
        "period": "Period", "count": "Count", "files": "Source files", "title": "Title", "size_mb": "MiB",
        "checks": "Automated checks", "check": "Check", "status": "Status", "details": "Details",
        "dictionary": "Data dictionary", "object": "Object", "column": "Column", "type": "Type",
        "description": "Description", "generated": "Generated from the current DuckDB schema and source manifests.",
    },
    "ru": {
        "inventory": "Инвентаризация", "summary": "Собранный снимок", "documents": "Документы", "pages": "Страницы",
        "tables": "Таблицы", "observations": "Наблюдения", "year": "Год", "family": "Серия доклада",
        "period": "Период", "count": "Количество", "files": "Исходные файлы", "title": "Название", "size_mb": "МиБ",
        "checks": "Автоматические проверки", "check": "Проверка", "status": "Статус", "details": "Сведения",
        "dictionary": "Словарь данных", "object": "Объект", "column": "Колонка", "type": "Тип",
        "description": "Описание", "generated": "Сформировано по текущей схеме DuckDB и манифестам источников.",
    },
    "hy": {
        "inventory": "Գույքագրում", "summary": "Պահպանված պատճեն", "documents": "Փաստաթղթեր", "pages": "Էջեր",
        "tables": "Աղյուսակներ", "observations": "Դիտարկումներ", "year": "Տարի", "family": "Զեկուցման ընտանիք",
        "period": "Ժամանակաշրջան", "count": "Քանակ", "files": "Աղբյուրի ֆայլեր", "title": "Վերնագիր", "size_mb": "ՄիԲ",
        "checks": "Ինքնաշխատ ստուգումներ", "check": "Ստուգում", "status": "Կարգավիճակ", "details": "Մանրամասներ",
        "dictionary": "Տվյալների բառարան", "object": "Օբյեկտ", "column": "Սյուն", "type": "Տեսակ",
        "description": "Նկարագրություն", "generated": "Կազմված է DuckDB-ի ընթացիկ սխեմայից և աղբյուրների մանիֆեստներից։",
    },
}


def esc(value) -> str:
    return str(value if value is not None else "").replace("|", "\\|").replace("\n", " ")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def inventory(connection, lang: str) -> str:
    t = TEXT[lang]
    totals = connection.execute("""
        SELECT count(*), sum(f.page_count), sum(f.table_count), sum(f.observation_count)
        FROM meta_document d JOIN meta_file f USING (document_id)
    """).fetchone()
    lines = [
        f"# {t['inventory']}", "", f"## {t['summary']}", "",
        f"- **{t['documents']}:** {totals[0]:,}",
        f"- **{t['pages']}:** {totals[1]:,}",
        f"- **{t['tables']}:** {totals[2]:,}",
        f"- **{t['observations']}:** {totals[3]:,}", "",
        f"## {t['family']}", "", f"| {t['family']} | {t['count']} |", "|---|---:|",
    ]
    for name, count in connection.execute("SELECT report_family, count(*) FROM meta_document GROUP BY ALL ORDER BY 2 DESC").fetchall():
        lines.append(f"| `{name}` | {count:,} |")
    lines.extend(["", f"## {t['period']}", "", f"| {t['period']} | {t['count']} |", "|---|---:|"])
    for name, count in connection.execute("SELECT period_type, count(*) FROM meta_document GROUP BY ALL ORDER BY 2 DESC").fetchall():
        lines.append(f"| `{name}` | {count:,} |")
    lines.extend([
        "", f"## {t['year']}", "",
        f"| {t['year']} | {t['documents']} | {t['pages']} | {t['tables']} | {t['observations']} |", "|---:|---:|---:|---:|---:|",
    ])
    rows = connection.execute("""
        SELECT reference_year, count(*), sum(page_count), sum(table_count), sum(observation_count)
        FROM meta_document JOIN meta_file USING (document_id)
        GROUP BY ALL ORDER BY reference_year DESC
    """).fetchall()
    lines.extend(f"| {year} | {docs:,} | {pages:,} | {tables:,} | {observations:,} |" for year, docs, pages, tables, observations in rows)
    return "\n".join(lines)


def files(connection, lang: str) -> str:
    t = TEXT[lang]
    lines = [
        f"# {t['files']}", "", t["generated"], "",
        f"| {t['year']} | {t['period']} | {t['title']} | {t['pages']} | {t['size_mb']} | SHA-256 | PDF |",
        "|---:|---|---|---:|---:|---|---|",
    ]
    rows = connection.execute("""
        SELECT reference_year, period_type, title_hy, title_en, title_ru,
               page_count, size_bytes, sha256, file_url
        FROM v_document
        ORDER BY reference_year, period_start_month, period_end_month, source_sequence
    """).fetchall()
    for year, period, hy, en, ru, pages, size, sha256, url in rows:
        title = {"hy": hy, "en": en or hy, "ru": ru or hy}[lang]
        lines.append(f"| {year} | `{period}` | {esc(title)} | {pages} | {size / 1024**2:.2f} | `{sha256[:16]}…` | [PDF]({url}) |")
    return "\n".join(lines)


def quality(connection, lang: str) -> str:
    path = config.ROOT / "docs" / lang / "data_quality.md"
    base = path.read_text(encoding="utf-8").split("<!-- GENERATED_QC -->", 1)[0].rstrip()
    t = TEXT[lang]
    lines = [base, "", "<!-- GENERATED_QC -->", "", f"## {t['checks']}", "",
             f"| {t['check']} | {t['status']} | {t['details']} |", "|---|---|---|"]
    for name, status, details in connection.execute("SELECT * FROM qc_summary ORDER BY check_name").fetchall():
        lines.append(f"| `{name}` | **{status}** | {esc(details)} |")
    return "\n".join(lines)


def dictionary(connection, lang: str) -> str:
    t = TEXT[lang]
    objects = connection.execute("""
        SELECT table_name, 'table', coalesce(comment, '') FROM duckdb_tables() WHERE schema_name = 'main' AND NOT internal
        UNION ALL
        SELECT view_name, 'view', '' FROM duckdb_views() WHERE schema_name = 'main' AND NOT internal
        ORDER BY 1
    """).fetchall()
    columns = connection.execute("""
        SELECT table_name, column_name, data_type, coalesce(comment, '')
        FROM duckdb_columns() WHERE schema_name = 'main' AND NOT internal ORDER BY table_name, column_index
    """).fetchall()
    by_object = {}
    for table, column, data_type, comment in columns:
        by_object.setdefault(table, []).append((column, data_type, comment))
    lines = [f"# {t['dictionary']}", "", t["generated"], ""]
    for name, kind, comment in objects:
        lines.extend([f"## `{name}`", "", f"`{kind}`", ""])
        if comment:
            lines.extend([comment, ""])
        lines.extend([f"| {t['column']} | {t['type']} | {t['description']} |", "|---|---|---|"])
        for column, data_type, description in by_object.get(name, []):
            lines.append(f"| `{column}` | `{data_type}` | {esc(description)} |")
        lines.append("")
    return "\n".join(lines)


def generate() -> None:
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError("Build the database first")
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    try:
        for lang in config.LANGUAGES:
            write(config.ROOT / "docs" / lang / "inventory.md", inventory(connection, lang))
            write(config.ROOT / "docs" / lang / "files.md", files(connection, lang))
            write(config.ROOT / "docs" / lang / "data_quality.md", quality(connection, lang))
            content = dictionary(connection, lang)
            write(config.ROOT / "docs" / lang / "data_dictionary.md", content)
            if lang == "en":
                write(config.ROOT / "docs" / "data_dictionary.md", content)
    finally:
        connection.close()
