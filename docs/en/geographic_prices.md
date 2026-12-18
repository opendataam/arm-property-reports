# Geographic average-price comparisons

The reproducible script `scripts/plot_average_price_comparisons.py` builds Russian-labelled PNG/SVG comparisons and latest-value CSV files. Outputs are stored in `docs/ru/figures/`.

## Selection rules

The charts use only observations with:

- `measure_code = 'average_price_sqm'`;
- `property_type_code = 'apartment'`;
- `observation_period_type = 'month'`;
- `unit_code = 'unknown_per_sqm'`;
- the latest publication editions from `v_market_observation_latest`.

AMD, thousand-AMD and USD series are excluded rather than implicitly converted or mixed. `unknown_per_sqm` means that the area basis is explicit but the currency is absent from the table context; values must not be relabelled as AMD.

Rows containing `Գոտի`/`գոտի` in any case (valuation/price zones such as `(Գոտի 6)` or `7 գոտի`) are excluded; the database keeps these zone markers in `row_label_hy`. Yerevan district charts retain main `միջին` (average) rows or an exact district-name row. Marz and community charts require the final hierarchical row-label component to equal the corresponding geography. This prevents district zones, city rows and parent marzes from being averaged together.

## Current coverage

| Comparison | Geographies | Aggregated monthly rows | Earliest selected observation | Latest observation |
|---|---:|---:|---|---|
| Marzes | 3 | 73 | January 2017 | February 2026 |
| Yerevan districts | 12 | 987 | March 2017 | October 2026 |
| Communities/cities | 45 | 4,119 | May 2006 | October 2026 |

All 12 districts and all 45 plotted communities have a latest observation in October 2026. Among marzes, Ararat and Armavir end in August 2024, while Vayots Dzor ends in February 2026. Only explicit main marz rows are shown; city values are not promoted to marz-level facts.

The 48-entry community codebook does not imply 48 plottable series. Baghramyan, Gugark and Tsaghkahovit currently have no selected monthly main-row series under these filters. Other absent geographies likewise indicate missing selected series, not proof that a PDF or every related indicator is absent.

## Reading the charts

- Each geography has its own panel and complete selected time series.
- Y axes are shared within a comparison to preserve level comparability.
- Points are medians of matching source cells for a period and main row.
- A red point and panel subtitle identify the latest observation and its month.
- Gaps longer than 100 days break the line; missing months are not interpolated.
- Latest dates can differ between marzes, so their red points are not a same-month ranking.

## Files

| Geography | PNG | SVG | Latest-value CSV |
|---|---|---|---|
| Marzes | [PNG](../ru/figures/average_price_marz.png) | [SVG](../ru/figures/average_price_marz.svg) | [CSV](../ru/figures/average_price_marz_latest.csv) |
| Yerevan districts | [PNG](../ru/figures/average_price_yerevan_districts.png) | [SVG](../ru/figures/average_price_yerevan_districts.svg) | [CSV](../ru/figures/average_price_yerevan_districts_latest.csv) |
| Communities | [PNG](../ru/figures/average_price_communities.png) | [SVG](../ru/figures/average_price_communities.svg) | [CSV](../ru/figures/average_price_communities_latest.csv) |

CSV files include geography code/name, first and last periods, number of observed periods, latest median value, unit, source-cell count, example page and source URL. Open that URL at the stated page to inspect the authoritative PDF.

## Rebuild

From the repository root with the project environment active:

```bash
python scripts/plot_average_price_comparisons.py
```

See [Database](database.md) for continuation/OCR recovery and geography rules, and [Data quality](data_quality.md) for verified counts and remaining OCR warnings.
