import math
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import StrMethodFormatter

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "data" / "arm_property_reports.duckdb"
OUTPUT_DIR = ROOT / "docs" / "ru" / "figures"
UNIT = "unknown_per_sqm"
LEVELS = {
    "marz": {
        "title": "Средняя цена квартиры за м² — марзы",
        "stem": "average_price_marz",
        "columns": 3,
    },
    "yerevan_district": {
        "title": "Средняя цена квартиры за м² — районы Еревана",
        "stem": "average_price_yerevan_districts",
        "columns": 3,
    },
    "community": {
        "title": "Средняя цена квартиры за м² — общины",
        "stem": "average_price_communities",
        "columns": 6,
    },
}


def load_series(connection, level: str) -> pd.DataFrame:
    frame = connection.execute(
        """
        SELECT make_date(observation_year, observation_start_month, 1) AS period,
               geography_code, geography_hy, geography_ru AS geography, row_label_hy,
               median(value) AS median_value, count(*) AS source_cells,
               min(page_number) AS example_page, min(source_url) AS example_source_url
        FROM v_market_observation_latest
        WHERE geography_level = ?
          AND measure_code = 'average_price_sqm'
          AND property_type_code = 'apartment'
          AND observation_period_type = 'month'
          AND unit_code = 'unknown_per_sqm'
        GROUP BY ALL
        ORDER BY geography_ru, period
        """,
        [level],
    ).df()
    return select_main_rows(level, frame)


def label_key(value: str) -> str:
    return "".join(character for character in value.casefold() if character.isalnum())


def select_main_rows(level: str, frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.loc[
        frame["row_label_hy"].notna() & ~frame["row_label_hy"].str.contains("գոտի", case=False, na=False)
    ].copy()
    if frame.empty:
        return frame
    if level == "yerevan_district":
        exact = frame.apply(
            lambda row: label_key(row["row_label_hy"]) == label_key(row["geography_hy"]),
            axis=1,
        )
        frame = frame.loc[frame["row_label_hy"].str.contains("միջին", na=False) | exact]
    else:
        frame = frame.loc[frame.apply(
            lambda row: label_key(row["row_label_hy"].split(" | ")[-1]) == label_key(row["geography_hy"]),
            axis=1,
        )]
    return (
        frame.groupby(["period", "geography_code", "geography_hy", "geography"], as_index=False)
        .agg(
            median_value=("median_value", "median"),
            source_cells=("source_cells", "sum"),
            example_page=("example_page", "min"),
            example_source_url=("example_source_url", "min"),
            row_label_hy=("row_label_hy", "first"),
        )
        .sort_values(["geography", "period"])
    )


def gap_safe(frame: pd.DataFrame, max_gap_days: int = 100) -> pd.DataFrame:
    blocks = frame["period"].diff().dt.days.gt(max_gap_days).cumsum()
    pieces = []
    for _, block in frame.groupby(blocks):
        if pieces:
            spacer = block.iloc[[0]].copy()
            spacer["median_value"] = float("nan")
            pieces.append(spacer)
        pieces.append(block)
    return pd.concat(pieces, ignore_index=True)


def latest_summary(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (code, geography), group in frame.groupby(["geography_code", "geography"], sort=True):
        group = group.sort_values("period")
        last = group.iloc[-1]
        rows.append({
            "geography_code": code,
            "geography_ru": geography,
            "first_period": group.iloc[0]["period"].date(),
            "last_period": last["period"].date(),
            "observed_periods": group["period"].nunique(),
            "latest_median_value": last["median_value"],
            "unit_code": UNIT,
            "source_cells": int(last["source_cells"]),
            "example_page": int(last["example_page"]),
            "example_source_url": last["example_source_url"],
        })
    return pd.DataFrame(rows).sort_values("geography_ru").reset_index(drop=True)


def plot_level(level: str, frame: pd.DataFrame, output_dir: Path) -> None:
    settings = LEVELS[level]
    summary = latest_summary(frame)
    summary.to_csv(output_dir / f"{settings['stem']}_latest.csv", index=False, encoding="utf-8")
    codes = summary["geography_code"].tolist()
    columns = settings["columns"]
    rows = math.ceil(len(codes) / columns)
    fig, axes = plt.subplots(
        rows,
        columns,
        figsize=(4.6 * columns, max(7.5, 3.15 * rows + 2)),
        sharex=True,
        sharey=True,
        squeeze=False,
    )
    for ax, code in zip(axes.flat, codes, strict=False):
        geography = summary.loc[summary["geography_code"].eq(code), "geography_ru"].iloc[0]
        group = frame.loc[frame["geography_code"].eq(code)].sort_values("period")
        plotted = gap_safe(group)
        last = group.iloc[-1]
        ax.plot(
            plotted["period"],
            plotted["median_value"],
            color="#2563EB",
            linewidth=1.6,
            marker="o",
            markersize=2.3,
            alpha=0.9,
        )
        ax.scatter(last["period"], last["median_value"], color="#DC2626", s=28, zorder=5)
        last_value = f"{last['median_value']:,.0f}".replace(",", " ")
        ax.set_title(
            f"{geography}\nпоследнее: {last['period']:%Y-%m} · {last_value}",
            fontsize=10,
            fontweight="bold",
        )
        ax.grid(True, axis="y", color="#E2E8F0", linewidth=0.7)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        ax.xaxis.set_major_locator(mdates.YearLocator(4))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.tick_params(labelsize=8)
    for ax in axes.flat[len(codes):]:
        ax.axis("off")
    fig.suptitle(settings["title"], fontsize=18, fontweight="bold", y=0.998)
    fig.text(
        0.5,
        0.958,
        f"Географий: {len(codes)} · месячные наблюдения · медиана совпадающих ячеек · общая шкала Y · красная точка — последнее наблюдение",
        ha="center",
        fontsize=10,
        color="#475569",
    )
    fig.supylabel("Опубликованная цена / м² (unknown_per_sqm)", fontsize=11, x=0.018)
    fig.supxlabel("Период наблюдения", fontsize=11, y=0.047)
    fig.text(
        0.5,
        0.014,
        "Валюта в контексте исходных таблиц не указана; AMD и USD не включались. Пропуски не интерполируются. Для районов используются основные строки «միջին», без ценовых зон.",
        ha="center",
        fontsize=9,
        color="#64748B",
    )
    fig.tight_layout(rect=(0.045, 0.085, 1, 0.90))
    fig.savefig(output_dir / f"{settings['stem']}.png", dpi=180, bbox_inches="tight")
    fig.savefig(output_dir / f"{settings['stem']}.svg", bbox_inches="tight")
    plt.close(fig)
    print(f"{level}: {len(codes)} geographies, {len(frame)} monthly rows, {settings['stem']}.png/.svg")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect(str(DATABASE), read_only=True)
    try:
        for level in LEVELS:
            frame = load_series(connection, level)
            if frame.empty:
                raise RuntimeError(f"No comparable observations for {level}")
            plot_level(level, frame, OUTPUT_DIR)
    finally:
        connection.close()


if __name__ == "__main__":
    main()
