import math
import re
from difflib import SequenceMatcher
from functools import lru_cache

from .catalog import MONTHS, QUARTERS, parse_period, period_words
from .utils import clean_text, stable_id

ARMENIAN_RE = re.compile(r"[Ա-Ֆա-ֆև]")
NUMBER_RE = re.compile(r"^[+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)(?:\s*%|(?:\s*անգամ))?$")
# Tesseract often reads a trailing "%" as 76, 74, 96 or 94: "16.9%" becomes "16.976".
PERCENT_SIGN_OCR_RE = re.compile(r"^([+-]?\d{1,3}[.,]\d)(?:76|74|96|94)$")
# "12-ով պակաս" (12 fewer) and "2-ով ավել" (2 more): the word, not the hyphen, carries the sign.
RELATIVE_CHANGE_RE = re.compile(r"(?:^|[\d\s-])(?:ով\s*)?(?:ավել|պակաս)")
RELATIVE_CHANGE_NUMBER_RE = re.compile(r"^([+-]?\d[\d\s.,]*?)\s*[-–]?\s*(?:ով\s*)?(ավել|պակաս)")
# "150,000-300,000", "75-100 քմ" or "5 - 7": a range of two numbers is not one value. A dash spaced on one
# side only ("794 -21.3%") starts a negative number in OCR text that spans neighbouring cells.
NUMBER_RANGE_RE = re.compile(r"\d[-–—]\d|\d\s+[-–—]\s+\d")


def armenian_length(value: str) -> int:
    return len(ARMENIAN_RE.findall(value or ""))


def parse_number(value) -> float | None:
    text = clean_text(value)
    if not text:
        return None
    text = text.replace("|", " ").replace("−", "-").replace("–", "-").replace("—", "-")
    text = re.sub(r"\s*([.,])\s*", r"\1", text)
    if re.search(r"\d[.,]\d{3}\s+\d", text):
        # "349,200 758,850": a separator-grouped number followed by more digits is two numbers in one cell.
        return None
    text = re.sub(r"(?<=\d)\s+(?=\d{3}(?:\D|$))", "", text)
    text = text.replace("\u00a0", " ").strip()
    trailing_negative = bool(re.search(r"-\s*$", text))
    text = re.sub(r"-\s*$", "", text).strip()
    match = re.fullmatch(r"([+-]?)\s*([\d\s.,]+)\s*(%|անգամ)?", text)
    if not match:
        return None
    sign, number, suffix = match.groups()
    number = number.strip()
    if re.search(r"\d\s+\d", number):
        # Digits still separated after removing thousands-group spaces are several OCR fragments, not one number.
        return None
    number = number.replace(" ", "")
    if not number or not re.search(r"\d", number):
        return None
    if "," in number and "." in number:
        if number.rfind(",") > number.rfind("."):
            number = number.replace(".", "").replace(",", ".")
        else:
            number = number.replace(",", "")
    elif "," in number or "." in number:
        separator = "," if "," in number else "."
        parts = number.split(separator)
        # A zero or empty integer part cannot be a thousands group, so 0.125 is a decimal fraction.
        if len(parts) == 2 and (len(parts[1]) in (1, 2) or suffix == "%" or parts[0] in ("", "0")):
            number = ".".join(parts)
        else:
            number = "".join(parts)
    try:
        result = float(number)
    except ValueError:
        return None
    return -result if sign == "-" or trailing_negative else result


def parse_relative_change(value) -> float | None:
    """Parse "12-ով պակաս" as -12 and "2-ով ավել" as +2."""
    match = RELATIVE_CHANGE_NUMBER_RE.search(clean_text(value))
    if not match:
        return None
    number = parse_number(match.group(1).rstrip("-– "))
    if number is None:
        return None
    return -abs(number) if match.group(2) == "պակաս" else abs(number)


def is_year(value: str) -> bool:
    text = clean_text(value)
    return bool(re.fullmatch(r"(?:19|20)\d{2}", text))


def is_serial(value: str) -> bool:
    text = clean_text(value).casefold()
    return bool(re.fullmatch(r"(?:\d{1,3}|[0-9]+[a-z]|[a-z]{1,3}|[0-9]+[ա-ֆ]|[ա-ֆ]{1,3})[. ]*", text))


def select_cell(native: str, ocr: str) -> dict:
    native = clean_text(native).strip("|").strip()
    ocr = clean_text(ocr).strip("|").strip()
    native_number = parse_number(native)
    ocr_number = parse_number(ocr)
    source = "native" if native else "ocr"
    raw = native or ocr
    value = native_number if native_number is not None else ocr_number
    if is_year(native) and ocr_number is None and armenian_length(ocr) >= 2 and native in ocr:
        raw, value, source = ocr, None, "ocr"
    # An embedded word label such as "մակերես" or "Միջին" must not become a number misread by OCR.
    native_label = (
        native_number is None
        and armenian_length(native) >= 2
        and not re.search(r"\d", native)
        and armenian_length(ocr) < armenian_length(native)
    )
    if native_label:
        value = None
    elif ocr_number is not None and (native_number is None or ("%" in ocr and "%" not in native)):
        raw, value, source = ocr, ocr_number, "ocr"
    if native_number is not None and "%" in native and "%" not in ocr:
        raw, value, source = native, native_number, "native"
    if native_number is None and ocr_number is None and ocr and (
        not native
        or native in ("-", "–", "—")
        or (
            native
            and (
                (armenian_length(native) >= 12 and armenian_length(ocr) > armenian_length(native) * 1.15)
                or (armenian_length(native) >= 4 and armenian_length(ocr) >= armenian_length(native) * 1.4)
            )
        )
    ):
        raw, source = ocr, "ocr"
    # A hyphen after a number is a sign only when nothing else explains it: "2-" truncated from
    # "2-ով ավել" is +2, and "300,000 -" cut from "150,000-300,000" is the end of a range.
    relative = [(text, parse_relative_change(text)) for text in (native, ocr)]
    relative = [(text, number) for text, number in relative if number is not None]
    if relative:
        raw, value = relative[0]
        source = "native" if raw == native else "ocr"
    elif NUMBER_RANGE_RE.search(native):
        raw, value, source = native, None, "native"
    elif NUMBER_RANGE_RE.search(ocr) and (native_number is None or native.endswith("-")):
        # OCR noise must not erase a clean embedded number; a truncated "300,000 -" defers to the OCR range.
        raw, value, source = ocr, None, "ocr"
    conflict = (
        native_number is not None
        and ocr_number is not None
        and not math.isclose(native_number, ocr_number, rel_tol=1e-9, abs_tol=1e-9)
    )
    return {
        "raw_text": raw or None,
        "native_text": native or None,
        "ocr_text": ocr or None,
        "value_number": value,
        "native_value_number": native_number,
        "ocr_value_number": ocr_number,
        "numeric_conflict": conflict,
        "selected_source": source,
    }


def compact(matrix: list[list[str]]) -> tuple[list[list[str]], list[int], list[int]]:
    row_indices = [row for row, values in enumerate(matrix) if any(clean_text(value) for value in values)]
    column_indices = [
        column for column in range(max((len(row) for row in matrix), default=0))
        if any(clean_text(matrix[row][column]) for row in row_indices)
    ]
    return [[matrix[row][column] for column in column_indices] for row in row_indices], row_indices, column_indices


def first_data_row(matrix: list[list[str]], values: list[list[float | None]]) -> int:
    for row_index, row in enumerate(matrix):
        numeric_columns = [
            column for column, value in enumerate(values[row_index])
            if value is not None and not is_year(row[column]) and not (column == 0 and is_serial(row[column]))
        ]
        has_label = any(
            value is None and armenian_length(cell) >= 2
            for column, (cell, value) in enumerate(zip(row, values[row_index], strict=True))
        )
        if numeric_columns and (has_label or len(numeric_columns) >= 2):
            return row_index
    return len(matrix)


def column_headers(
    matrix: list[list[str]],
    data_start: int,
    bboxes: list[list[list[float] | None]],
    original_rows: list[int],
    original_columns: list[int],
    original_matrix: list[list[str]],
) -> list[str]:
    column_count = max((len(row) for row in matrix), default=0)
    headers = []
    for column in range(column_count):
        original_column = original_columns[column]
        target = next(
            (bboxes[original_rows[row]][original_column] for row in range(data_start, len(original_rows))
             if bboxes[original_rows[row]][original_column]),
            None,
        )
        direct = []
        if target:
            for compact_row in range(data_start):
                original_row = original_rows[compact_row]
                candidates = []
                for header_column, text in enumerate(original_matrix[original_row]):
                    header_bbox = bboxes[original_row][header_column]
                    text = clean_text(text)
                    if not text or not header_bbox:
                        continue
                    overlap = max(0.0, min(target[2], header_bbox[2]) - max(target[0], header_bbox[0]))
                    min_width = min(target[2] - target[0], header_bbox[2] - header_bbox[0])
                    if min_width > 0 and overlap / min_width >= 0.25:
                        candidates.append((header_column, text))
                direct.extend(text for _, text in sorted(candidates))
        if not direct:
            direct = [clean_text(matrix[row][column]) for row in range(data_start) if clean_text(matrix[row][column])]
        combined = " ".join(direct)
        inherited = []
        if "փոփոխ" not in combined.casefold() and not re.search(r"(?:19|20)\d{2}", combined):
            for left in range(column - 1, -1, -1):
                left_text = " ".join(clean_text(matrix[row][left]) for row in range(data_start))
                match = re.search(r"(?:19|20)\d{2}", left_text)
                if match:
                    inherited.append(match.group(0))
                    break
        if "փոփոխ" not in combined.casefold() and not any(month in combined for month in MONTHS):
            for left in range(column - 1, -1, -1):
                left_text = " ".join(clean_text(matrix[row][left]) for row in range(data_start))
                month = next((name for name in MONTHS if name in left_text), None)
                if month:
                    inherited.append(month)
                    break
        tokens = inherited + direct
        headers.append(clean_text(" | ".join(dict.fromkeys(token for token in tokens if token and token != "|"))))
    return headers


def row_labels(matrix: list[list[str]], values: list[list[float | None]], data_start: int) -> list[str]:
    result = []
    previous = ""
    for row_index in range(data_start, len(matrix)):
        row = matrix[row_index]
        numeric_columns = [
            column for column, value in enumerate(values[row_index])
            if value is not None and not is_year(row[column]) and not (column == 0 and is_serial(row[column]))
        ]
        boundary = min(numeric_columns) if numeric_columns else len(row)
        labels = [
            clean_text(cell) for column, cell in enumerate(row[:boundary])
            if values[row_index][column] is None and not is_serial(cell) and armenian_length(cell) >= 2
        ]
        if not labels and boundary < len(row):
            labels = [
                clean_text(cell) for cell in row[:boundary + 1]
                if parse_number(cell) is None and not is_serial(cell) and armenian_length(cell) >= 2
            ]
        label = clean_text(" | ".join(labels))
        if label:
            previous = label
        result.append(label or previous)
    return result


def single_period_expression(label: str) -> bool:
    months = {month for month in MONTHS if month in label}
    ordinals = {word for word in QUARTERS if word in label}
    spans = len(re.findall(r"եռամսյակ|կիսամյակ|կիսմյակ", label))
    return len(months) <= 1 and len(ordinals) <= 1 and spans <= 1


def observation_period(column_label: str, document: dict) -> tuple[int, str, int | None, int | None, str]:
    parsed = parse_period(column_label)
    if parsed["reference_year"] is not None and 2002 <= parsed["reference_year"] <= document["reference_year"]:
        year = parsed["reference_year"]
        if parsed["period_type"] in ("month", "quarter", "half_year", "ytd"):
            return year, parsed["period_type"], parsed["period_start_month"], parsed["period_end_month"], "source_context"
        month = next((number for name, number in MONTHS.items() if name in column_label), None)
        if month:
            return year, "month", month, month, "source_context"
        return year, document["period_type"], document["period_start_month"], document["period_end_month"], "source_context+report_granularity"
    words = period_words(column_label, require_ordinal=True)
    invalid_year = parsed["reference_year"] is not None
    if words and (not invalid_year or words["period_type"] == "ytd" or single_period_expression(column_label)):
        # The label names its own period but the year was lost (OCR, merged header) or is impossible, such as
        # a stray count "2087" read as a year. A period ending after the report period (December in a January
        # report, Q4 in a Q1 report) belongs to the previous year. Chart residue naming several periods is skipped.
        report_end_month = document["period_end_month"] or 12
        year = document["reference_year"] - (1 if words["period_end_month"] > report_end_month else 0)
        return (
            year, words["period_type"], words["period_start_month"], words["period_end_month"],
            "source_period+inferred_year" + ("+invalid_source_year" if invalid_year else ""),
        )
    return (
        document["reference_year"], document["period_type"], document["period_start_month"], document["period_end_month"],
        "report_period+invalid_source_year" if parsed["reference_year"] is not None else "report_period",
    )


GEOGRAPHY_OCR_ALIASES = {
    "սնան": "Սևան",
    "իջնան": "Իջևան",
    "շրազդան": "Հրազդան",
    "արառատ": "Արարատ",
    "երնան": "Երևան",
    "երեան": "Երևան",
    "իջեան": "Իջևան",
    "մեղըի": "Մեղրի",
}
GEOGRAPHY_LEVEL_RANK = {
    "country": 0,
    "marz": 1,
    "city_marz": 1,
    "community": 2,
    "yerevan_district": 2,
}


def geography_key(value: str) -> str:
    return re.sub(r"[\s\-–—]+", "", value.casefold().replace("եւ", "և"))


# Trailing qualifiers that must survive canonicalization: price zones "(Գոտի 6)", district averages "միջին", footnotes.
GEOGRAPHY_QUALIFIER_RE = re.compile(
    r"^(?P<head>.*?[^\s(])(?P<tail>(?:\s*\([^()]*\)?|\s+միջին\)?|\s+\d+(?:\s*[Գգ]ոտի)?|\s+[Գգ]ոտի\s*\d*)+)$"
)


def split_geography_qualifier(label: str) -> tuple[str, str]:
    match = GEOGRAPHY_QUALIFIER_RE.match(label)
    return (match.group("head"), match.group("tail")) if match else (label, "")


MONTH_SUFFIXES = ("", "ի", "ին", "ից", "ում", "ով", "ը", "ն", "ամսին", "ամսի", "ամսվա")


def is_month_like(key: str) -> bool:
    """Month names, their inflections and OCR fragments (նոյեմբե, եմբեր) are never place names.

    Only real inflections count, so a misread place name such as Նոյեմբերան (Նոյեմբերյան) is still matched.
    """
    return any(
        (len(key) >= 3 and key in month) or any(key == month + suffix for suffix in MONTH_SUFFIXES)
        for month in MONTHS
    )


@lru_cache(maxsize=50000)
def canonical_geography_component(label: str, names: tuple[str, ...]) -> str:
    if not label or len(label) > 60:
        return label
    head, tail = split_geography_qualifier(label)
    normalized = geography_key(head)
    normalized = geography_key(GEOGRAPHY_OCR_ALIASES.get(normalized, head))
    exact = [name for name in names if geography_key(name) == normalized]
    if exact:
        return clean_text(exact[0] + tail)
    if is_month_like(normalized) or "գոտի" in normalized:
        # A zone marker left in the head means the qualifier could not be separated; never fuzzy-match it away.
        return label
    best_name = None
    best_ratio = 0.0
    substring_matches = []
    for name in names:
        candidate = geography_key(name)
        ratio = SequenceMatcher(None, normalized, candidate).ratio()
        # A truncated name (Աշտարա, Տավու) must still cover most of the candidate.
        if len(normalized) >= 5 and normalized in candidate and len(normalized) >= 0.75 * len(candidate):
            substring_matches.append((len(candidate), name))
        if ratio > best_ratio:
            best_name, best_ratio = name, ratio
    if substring_matches:
        return clean_text(min(substring_matches)[1] + tail)
    # Short fragments (կական → Կապան, աան → Ավան) are too ambiguous for a loose match.
    threshold = 0.9 if len(normalized) <= 5 else 0.78
    return clean_text(best_name + tail) if best_name and best_ratio >= threshold else label


def canonical_geography_label(label: str, records: list[dict]) -> str:
    if not label:
        return label
    names = tuple(sorted({record["name_hy"] for record in records}))
    return " | ".join(
        canonical_geography_component(clean_text(part), names)
        for part in label.split(" | ")
    )


def geography(row_label: str, context: str, document: dict, records: list[dict]) -> str | None:
    parts = [clean_text(part) for part in row_label.split(" | ") if clean_text(part)]
    city_context = "քաղաք" in context.casefold()
    for index in range(len(parts) - 1, -1, -1):
        # Match the place name without trailing zones, averages or footnote numbers ("Եղեգնաձոր 7").
        normalized = geography_key(split_geography_qualifier(parts[index])[0])
        matches = [record for record in records if geography_key(record["name_hy"]) == normalized]
        if matches:
            prefer_specific = city_context or index > 0
            matches.sort(
                key=lambda record: GEOGRAPHY_LEVEL_RANK.get(record["level"], 0),
                reverse=prefer_specific,
            )
            return matches[0]["geography_code"]
    normalized_label = geography_key(row_label)
    substring_matches = [
        record for record in records
        if len(geography_key(record["name_hy"])) >= 4 and geography_key(record["name_hy"]) in normalized_label
    ]
    if substring_matches:
        substring_matches.sort(
            key=lambda record: (
                GEOGRAPHY_LEVEL_RANK.get(record["level"], 0),
                len(geography_key(record["name_hy"])),
            ),
            reverse=True,
        )
        return substring_matches[0]["geography_code"]
    if re.search(r"Հանրապետություն|Հայաստան|ՀՀ", row_label, re.IGNORECASE):
        return "armenia"
    if "Ընդամենը" in row_label and re.search(r"Հանրապետություն|Հայաստան|ՀՀ", context, re.IGNORECASE):
        return "armenia"
    context_matches = {
        record["geography_code"]: record
        for record in records
        if len(geography_key(record["name_hy"])) >= 4
        and geography_key(record["name_hy"]) in geography_key(context)
    }
    if len(context_matches) == 1:
        return next(iter(context_matches))
    if "Երնան" in context:
        return "yerevan"
    if re.search(r"Հանրապետություն|Հայաստան|ՀՀ", context, re.IGNORECASE):
        return "armenia"
    if "Ընդամենը" in row_label and document["report_family"] == "market":
        return "armenia"
    return None


PROPERTY_ALIASES = {
    "new_apartment": ("նորակառույց", "կառուցապատող"),
    "individual_house": ("անհատական բնակելի",),
    "industrial_building": ("արտադրական",),
    "public_building": ("հասարակական",),
    "apartment": ("բնակարան",),
    "residential_building": ("բնակելի շենք",),
    "garage": ("ավտոտնակ",),
    "commercial": ("առևտր",),
    "land": ("հող",),
}


def property_codes(text: str) -> list[str]:
    lowered = text.casefold()
    return [code for code, needles in PROPERTY_ALIASES.items() if any(needle in lowered for needle in needles)]


def property_type(row_label: str, context: str, document: dict) -> str | None:
    row_matches = property_codes(row_label)
    if row_matches:
        return row_matches[0]
    if document["report_family"] == "new_apartments":
        return "new_apartment"
    if document["report_family"] == "individual_houses":
        return "individual_house"
    context_without_row = context.casefold().replace(row_label.casefold(), " ") if row_label else context.casefold()
    matches = property_codes(context_without_row)
    if "new_apartment" in matches and set(matches) <= {"new_apartment", "apartment", "residential_building"}:
        return "new_apartment"
    if "individual_house" in matches and set(matches) <= {"individual_house", "residential_building"}:
        return "individual_house"
    if "apartment" in matches and set(matches) <= {"apartment", "residential_building"}:
        return "apartment"
    if len(matches) == 1:
        return matches[0]
    return "real_estate" if document["report_family"] == "market" or "անշարժ գույք" in context_without_row else None


TRANSACTION_ALIASES = {
    "state_reregistration": ("պետգր", "վերագրանցում"),
    "other_alienation": ("օտարման այլ",),
    "purchase_sale": ("առուվաճառք",),
    "alienation": ("օտարում",),
    "primary_registration": ("առաջնային գրանցում",),
    "gift": ("նվիրատվություն",),
    "exchange": ("փոխանակում",),
    "lease": ("վարձակալություն", "վարձակալության"),
    "mortgage": ("գրավադրում",),
    "inheritance": ("ժառանգություն",),
    "legalization": ("օրինականացում",),
    "acquisition": ("գնելու",),
}


def transaction_codes(text: str) -> list[str]:
    lowered = text.casefold()
    return [code for code, needles in TRANSACTION_ALIASES.items() if any(needle in lowered for needle in needles)]


def transaction_type(row_label: str, context: str, document: dict) -> str | None:
    row_matches = transaction_codes(row_label)
    if row_matches:
        return row_matches[0]
    context_without_row = context.casefold().replace(row_label.casefold(), " ") if row_label else context.casefold()
    matches = transaction_codes(context_without_row)
    if len(matches) == 1:
        return matches[0]
    if document["report_family"] in ("new_apartments", "individual_houses"):
        return "purchase_sale"
    return None


PRICE_SQM_MEASURES = ("average_price_sqm", "price_sqm", "min_price_sqm", "max_price_sqm")
PRICE_WORDS_RE = re.compile(r"գին|գներ|արժեք|դրամ|դոլար")
CHANGE_WORDS_RE = re.compile(r"(?:^|\s)(?:աճ|նվազ)[^\s,;]*")
SQM_RE = re.compile(r"1\s*քմ|քմ|ք\.\s*մ|մ²|մ2|1\s*մշ|քառակուսի")
# "(հա)", "/հա/", "(հ)" (OCR drops the ա), a standalone "հա" with Armenian or Latin h, or "հեկտար".
HECTARE_RE = re.compile(r"[(/]\s*[hհ]ա?\s*[)/]|(?:^|[\s|])[hհ]ա(?=[\s.,|)]|$)|հեկտար")


def area_unit(labels: str) -> tuple[str, str]:
    """An area takes its unit from its own row/column labels; no unit is assumed when none is printed there.

    The wider table context is not used: it mixes the units of neighbouring columns, such as prices per m².
    """
    if HECTARE_RE.search(labels):
        return "area_ha", "hectare"
    if SQM_RE.search(labels):
        return "area_sqm", "sqm"
    return "area", "unknown"


def currency_unit(column: str, context: str, per_sqm: bool) -> str:
    """The column header names its own currency and scale; the wider table context is only a fallback."""
    for text in (column, context):
        if re.search(r"միլիոն|մլն", text):
            return "million_amd"
        if "դոլար" in text:
            return "usd_per_sqm" if per_sqm else "usd"
        if "դրամ" in text:
            thousand = re.search(r"հազ(?:ար|\.)", text)
            if per_sqm:
                return "thousand_amd_per_sqm" if thousand else "amd_per_sqm"
            return "thousand_amd" if thousand else "amd"
    return "unknown_per_sqm" if per_sqm else "unknown"


def measure_and_unit(
    raw: str, context: str, column_label: str, row_label: str = "", negative_percent_column: bool = False,
) -> tuple[str, str]:
    lowered = context.casefold()
    column_lowered = column_label.casefold()
    labels = f"{column_label} | {row_label}".casefold()
    has_area = bool(SQM_RE.search(lowered) or "մակերեսի հաշվարկով" in lowered)
    has_price = bool(PRICE_WORDS_RE.search(lowered))
    column_price = bool(PRICE_WORDS_RE.search(column_lowered))
    column_area = bool("մակերես" in column_lowered or HECTARE_RE.search(column_lowered)) and not column_price
    column_count = bool(re.search(r"միավոր|քանակ", column_lowered)) and not column_area and not column_price
    if RELATIVE_CHANGE_RE.search(raw):
        measure = "change_abs"
    elif "%" in raw:
        # A percentage is never a count, price or area. A column with negative percentages holds changes.
        if (
            "փոփոխ" in column_lowered
            or CHANGE_WORDS_RE.search(column_lowered)
            or negative_percent_column
            or CHANGE_WORDS_RE.search(lowered)
        ):
            measure = "change_pct"
        else:
            measure = "share_pct"
    elif "փոփոխ" in column_lowered:
        measure = "change_pct"
    elif column_count:
        measure = "transaction_count"
    elif column_area:
        measure = "area"
    elif has_area and has_price:
        if "նվազագույն" in column_lowered:
            measure = "min_price_sqm"
        elif "առավելագույն" in column_lowered:
            measure = "max_price_sqm"
        elif "միջին" in lowered:
            measure = "average_price_sqm"
        else:
            measure = "price_sqm"
    elif "միջին գին" in lowered or ("գին" in lowered and "փոփոխ" not in lowered):
        measure = "average_price"
    elif "մակերես" in lowered and not has_price:
        measure = "area"
    elif "արժեք" in lowered or "ծավալ" in lowered:
        measure = "total_value"
    elif "քանակ" in lowered or "գործարք" in lowered:
        measure = "transaction_count"
    else:
        measure = "other"
    if measure in ("change_pct", "share_pct") or "%" in raw:
        return measure, "percent"
    if "անգամ" in raw:
        return measure, "times"
    if measure == "change_abs":
        return measure, "count" if re.search(r"քանակ|գործարք|միավոր", lowered) else "unknown"
    if measure == "transaction_count":
        return measure, "count"
    if measure == "area":
        return area_unit(labels)
    return measure, currency_unit(column_lowered, lowered, measure in PRICE_SQM_MEASURES)


def repair_percent_sign(raw: str, measure: str) -> float | None:
    """Recover 16.9 from "16.976" when a percentage column's "%" was read by OCR as two digits."""
    if measure not in ("change_pct", "share_pct"):
        return None
    match = PERCENT_SIGN_OCR_RE.fullmatch(clean_text(raw))
    return parse_number(match.group(1)) if match else None


def add_semantic_context(table: dict, page_lines: list[dict]) -> None:
    top = table["bbox"][1]
    candidates = [
        line for line in page_lines
        if line["text"] and 0 <= top - line["bbox"][3] <= 350 and not is_year(line["text"])
    ]
    nearest = sorted(candidates, key=lambda line: line["bbox"][3], reverse=True)[:14]
    ordered = sorted(nearest, key=lambda line: (line["bbox"][3], line["bbox"][0]))
    table["context_hy"] = clean_text(" ".join(line["text"] for line in ordered))


def inherit_table_context(table: dict, previous_table: dict | None, page: dict, previous_page: dict | None) -> bool:
    if not previous_table or not previous_page:
        return False
    headers = previous_table.get("_normalized_headers") or []
    continuation = (
        page["page_number"] == previous_page["page_number"] + 1
        and not table.get("title_hy")
        and table["column_count"] == previous_table["column_count"]
        and len(headers) == table["column_count"]
        and table["bbox"][1] <= 160
        and previous_table["bbox"][3] >= previous_page["height"] - 220
    )
    if not continuation:
        return False
    table["title_hy"] = previous_table.get("title_hy")
    table["context_hy"] = previous_table.get("context_hy") or ""
    table["inherited_headers"] = headers
    table["continuation_from_table_id"] = previous_table["table_id"]
    return True


def supplement_table_ocr(table: dict, page_words: list[dict]) -> int:
    rectangles = []
    for row in range(table["row_count"]):
        for column in range(table["column_count"]):
            bbox = table["bboxes"][row][column]
            if bbox and not clean_text(table["ocr"][row][column]):
                rectangles.append((row, column, bbox))
    if not rectangles:
        table["page_ocr_recovered_cells"] = 0
        return 0
    table_box = table["bbox"]
    cell_words = {(row, column): [] for row, column, _ in rectangles}
    for word in page_words:
        x0, y0, x1, y1 = word["bbox"]
        center_x, center_y = (x0 + x1) / 2, (y0 + y1) / 2
        if not (
            table_box[0] <= center_x <= table_box[2]
            and table_box[1] <= center_y <= table_box[3]
        ):
            continue
        matches = [
            (row, column)
            for row, column, bbox in rectangles
            if bbox[0] <= center_x <= bbox[2] and bbox[1] <= center_y <= bbox[3]
        ]
        if matches:
            cell_words[matches[0]].append(word)
    recovered = 0
    for (row, column), words in cell_words.items():
        if not words:
            continue
        words = sorted(words, key=lambda word: (word["line"], word["bbox"][0]))
        table["ocr"][row][column] = clean_text(" ".join(word["text"] for word in words))
        table["confidence"][row][column] = round(
            sum(word["confidence"] for word in words) / len(words), 2,
        )
        recovered += 1
    table["page_ocr_recovered_cells"] = recovered
    return recovered


def normalize_table(table: dict, document: dict, dimensions: dict[str, list[dict]]) -> tuple[list[dict], list[dict]]:
    row_count = table["row_count"]
    column_count = table["column_count"]
    selected = []
    cells = []
    for row in range(row_count):
        selected_row = []
        for column in range(column_count):
            choice = select_cell(table["native"][row][column], table["ocr"][row][column])
            raw_text = choice["raw_text"]
            record = {
                "table_id": table["table_id"],
                "row_num": row + 1,
                "col_num": column + 1,
                "bbox": table["bboxes"][row][column],
                **{key: value for key, value in choice.items() if key != "selected_source"},
                "text_id": stable_id("text", raw_text) if raw_text and armenian_length(raw_text) else None,
                "ocr_confidence": table["confidence"][row][column],
            }
            cells.append(record)
            selected_row.append(choice)
        selected.append(selected_row)
    matrix = [[cell["raw_text"] or "" for cell in row] for row in selected]
    values = [[cell["value_number"] for cell in row] for row in selected]
    compact_matrix, original_rows, original_columns = compact(matrix)
    if not compact_matrix:
        return cells, []
    compact_values = [[values[row][column] for column in original_columns] for row in original_rows]
    data_start = first_data_row(compact_matrix, compact_values)
    headers = column_headers(compact_matrix, data_start, table["bboxes"], original_rows, original_columns, matrix)
    inherited_headers = table.get("inherited_headers") or []
    if len(inherited_headers) == len(headers):
        headers = [header or inherited_headers[index] for index, header in enumerate(headers)]
    table["_normalized_headers"] = headers
    labels = row_labels(compact_matrix, compact_values, data_start)
    negative_percent_columns = {
        column
        for row in range(data_start, len(compact_matrix))
        for column, value in enumerate(compact_values[row])
        if value is not None and value < 0 and "%" in compact_matrix[row][column]
    }
    observations = []
    for compact_row in range(data_start, len(compact_matrix)):
        original_row = original_rows[compact_row]
        for compact_column, value in enumerate(compact_values[compact_row]):
            if value is None:
                continue
            original_column = original_columns[compact_column]
            raw = compact_matrix[compact_row][compact_column]
            if is_year(raw) or (compact_column == 0 and is_serial(raw)):
                continue
            row_label = canonical_geography_label(labels[compact_row - data_start], dimensions["geography"])
            column_label = headers[compact_column]
            if not row_label and not column_label:
                continue
            title = table.get("title_hy") or ""
            context = clean_text(" | ".join((title, table.get("context_hy") or "", row_label, column_label, document["title_hy"])))
            geography_context = clean_text(f"{title} | {table.get('context_hy') or ''}")
            year, period_type, start_month, end_month, period_method = observation_period(column_label, document)
            measure, unit = measure_and_unit(
                raw, context, column_label, row_label, compact_column in negative_percent_columns,
            )
            repair = ""
            repaired = repair_percent_sign(raw, measure)
            if repaired is not None:
                value = repaired
                # Keep source_cell consistent with the fact; raw/native/OCR text and their parsed values stay as read.
                cells[original_row * column_count + original_column]["value_number"] = value
                repair = "+percent_sign_ocr_repair"
            observations.append({
                "observation_id": stable_id("obs", table["table_id"], original_row + 1, original_column + 1),
                "table_id": table["table_id"],
                "row_num": original_row + 1,
                "col_num": original_column + 1,
                "document_id": document["document_id"],
                "observation_year": year,
                "observation_period_type": period_type,
                "observation_start_month": start_month,
                "observation_end_month": end_month,
                "row_label_hy": row_label or None,
                "column_label_hy": column_label or None,
                "row_text_id": stable_id("text", row_label) if row_label else None,
                "column_text_id": stable_id("text", column_label) if column_label else None,
                "geography_code": geography(row_label, geography_context, document, dimensions["geography"]),
                "property_type_code": property_type(row_label, context, document),
                "transaction_type_code": transaction_type(row_label, context, document),
                "measure_code": measure,
                "unit_code": unit,
                "value": value,
                "classification_method": period_method + "+curated_regex"
                + ("+continuation_context" if table.get("continuation_from_table_id") else "") + repair,
                "ocr_confidence": table["confidence"][original_row][original_column],
            })
    return cells, observations
