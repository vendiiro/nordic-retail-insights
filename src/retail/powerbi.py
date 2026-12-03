# ruff: noqa: E501  (DAX strings are kept on one line)
"""Power BI project for the retail star schema: CSV export, model, report pages, measure docs.

`uv run export-powerbi`  writes the model, EDA and customer CSVs and reference_values.json
                         to data/export/powerbi/ (needs `uv run build-marts`).
`uv run build-powerbi`   writes powerbi/nordic_retail.pbip (model + report as code); open it in
                         Power BI Desktop and refresh. `--write-docs` rewrites docs/powerbi/measures.md.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import duckdb

from retail.churn import export_churn
from retail.customers import QUERIES as CUSTOMER_QUERIES
from retail.customers import export_customers
from retail.eda import QUERIES, SQL_DIR, export_eda
from retail.forecast import export_forecast
from retail.pbip import (
    build_model,
    build_report,
    column,
    kpi,
    measure,
    slicer,
    sort_column,
    sort_measure,
    textbox,
    visual,
    write_project_file,
)
from retail.products import export_products

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "powerbi"
NAME = "nordic_retail"
EXPORT_DIR = ROOT / "data" / "export" / "powerbi"
THEME = OUT / "assets" / "CY24SU10.json"

FCT, DATE, COUNTRY = "fct_sales_line", "dim_date", "dim_country"
QUALITY, DIST, HEAT, COUNTRY_EDA, LARGEST = (
    "eda_quality_summary",
    "eda_order_value_distribution",
    "eda_weekday_hour",
    "eda_country_sales",
    "eda_largest_orders",
)

RFM, SEGMENTS, PARETO, COHORTS = (
    "customer_rfm",
    "customer_segments",
    "customer_pareto",
    "customer_cohorts",
)

WEEKLY, BACKTEST, FMETRICS = "forecast_weekly", "forecast_backtest", "forecast_metrics"

CHURN_M, CHURN_C, CHURN_K = "churn_metrics", "churn_calibration", "churn_candidates"

ABC, ABC_SUM, PAIRS = "product_abc", "product_abc_summary", "basket_pairs"

PRICE, ELAST, CANCEL = "whatif_price", "whatif_elasticity", "whatif_cancel"

# What-if parameter tables: (column, values). Written as CSV by export_powerbi.
WHATIF_VALUES = {
    PRICE: ("price_change_pct", list(range(-20, 21))),
    ELAST: ("elasticity", [round(-0.1 * i, 1) for i in range(0, 31)]),
    CANCEL: ("cancel_reduction_pct", list(range(0, 101, 5))),
}
# Default selection used for the reference check: price +5 %, elasticity -1.2, cancellations -25 %.
SCENARIO = {"price": 0.05, "elasticity": -1.2, "cancel": 0.25}

# Table -> (column, kind). Order and names must match the CSV headers (checked by tests).
TABLES: dict[str, list[tuple[str, str]]] = {
    FCT: [
        ("line_id", "int"), ("invoice", "text"), ("stock_code", "text"), ("customer_id", "int"),
        ("country", "text"), ("date_key", "date"), ("quantity", "int"), ("unit_price", "num"),
        ("line_amount", "num"), ("is_cancellation", "bool"), ("counts_as_sales", "bool"),
    ],
    DATE: [
        ("date_key", "date"), ("year", "int"), ("quarter", "int"), ("month", "int"),
        ("year_month", "text"), ("month_name", "text"), ("iso_weekday", "int"),
        ("weekday_name", "text"),
    ],
    COUNTRY: [("country", "text"), ("is_domestic", "bool")],
    QUALITY: [("check_name", "text"), ("lines", "int"), ("share_of_lines", "num")],
    DIST: [
        ("bucket_label", "text"), ("bucket_from", "num"), ("bucket_to", "num"),
        ("orders", "int"), ("order_value_total", "num"),
    ],
    HEAT: [
        ("iso_weekday", "int"), ("weekday_name", "text"), ("hour_of_day", "int"),
        ("orders", "int"), ("order_value_total", "num"),
    ],
    LARGEST: [
        ("invoice", "text"), ("invoice_ts", "text"), ("country", "text"), ("customer_id", "int"),
        ("lines", "int"), ("units", "int"), ("order_value", "num"), ("reversed_share", "num"),
    ],
    RFM: [
        ("customer_id", "int"), ("first_order_date", "date"), ("last_order_date", "date"),
        ("recency_days", "int"), ("frequency", "int"), ("net_sales", "num"), ("r_score", "int"),
        ("f_score", "int"), ("m_score", "int"), ("segment", "text"),
    ],
    SEGMENTS: [
        ("segment", "text"), ("customers", "int"), ("share_of_customers", "num"),
        ("avg_recency_days", "num"), ("avg_orders", "num"), ("net_sales", "num"),
        ("share_of_net_sales", "num"),
    ],
    PARETO: [
        ("decile", "int"), ("customers", "int"), ("net_sales", "num"),
        ("share_of_net_sales", "num"), ("cumulative_share", "num"),
    ],
    COHORTS: [
        ("cohort_month", "text"), ("months_since", "int"), ("cohort_size", "int"),
        ("customers_active", "int"), ("retention", "num"),
    ],
    WEEKLY: [("week_start", "date"), ("net_sales", "num")],
    BACKTEST: [
        ("week_start", "date"), ("horizon_weeks", "int"), ("model", "text"),
        ("actual", "num"), ("forecast", "num"),
    ],
    FMETRICS: [
        ("horizon_weeks", "int"), ("model", "text"), ("kind", "text"), ("weeks_tested", "int"),
        ("mae", "num"), ("wape", "num"), ("bias", "num"), ("skill_vs_seasonal_naive", "num"),
    ],
    CHURN_M: [
        ("model", "text"), ("kind", "text"), ("train_rows", "int"), ("test_rows", "int"),
        ("base_rate", "num"), ("roc_auc", "num"), ("avg_precision", "num"), ("brier", "num"),
        ("top_decile_lift", "num"),
    ],
    CHURN_C: [
        ("model", "text"), ("decile", "int"), ("customers", "int"), ("mean_estimate", "num"),
        ("observed_rate", "num"),
    ],
    CHURN_K: [
        ("customer_id", "int"), ("churn_estimate", "num"), ("recency_days", "int"),
        ("frequency", "int"), ("net_sales_365d", "num"), ("value_at_risk", "num"),
    ],
    ABC: [
        ("stock_code", "text"), ("description", "text"), ("sales_rank", "int"),
        ("net_sales", "num"), ("units", "int"), ("share_of_net_sales", "num"),
        ("cumulative_share", "num"), ("abc_class", "text"),
    ],
    ABC_SUM: [
        ("abc_class", "text"), ("products", "int"), ("share_of_products", "num"),
        ("net_sales", "num"), ("share_of_net_sales", "num"),
    ],
    PAIRS: [
        ("a_code", "text"), ("a_description", "text"), ("b_code", "text"),
        ("b_description", "text"), ("pair_orders", "int"), ("support", "num"),
        ("confidence_a_to_b", "num"), ("confidence_b_to_a", "num"), ("lift", "num"),
    ],
    PRICE: [("price_change_pct", "int")],
    ELAST: [("elasticity", "num")],
    CANCEL: [("cancel_reduction_pct", "int")],
}  # fmt: skip

# Columns written to CSV for the model tables (the rest of the EDA CSVs come from sql/eda_*.sql).
MODEL_SQL = {
    FCT: "select line_id, invoice, stock_code, customer_id, country, date_key, quantity, "
    "unit_price, line_amount, is_cancellation, counts_as_sales from fct_sales_line order by line_id",
    DATE: "select date_key, year, quarter, month, year_month, month_name, iso_weekday, "
    "weekday_name from dim_date order by date_key",
    COUNTRY: "select country, is_domestic from dim_country order by country",
}
# EDA tables the model uses (eda_monthly_sales is replaced by DAX over dim_date).
EDA_TABLES = (QUALITY, DIST, HEAT, LARGEST)

SORT_BY = {(HEAT, "weekday_name"): "iso_weekday", (DATE, "month_name"): "month",
           (DATE, "weekday_name"): "iso_weekday", (DIST, "bucket_label"): "bucket_from"}  # fmt: skip

# (from table, from column, to table, to column, active). Disconnected EDA tables stay unrelated.
RELATIONSHIPS = [
    (FCT, "date_key", DATE, "date_key", True),
    (FCT, "country", COUNTRY, "country", True),
]

SALES = f"{FCT}[counts_as_sales] = TRUE ()"
MEASURES = {
    FCT: [
        ("Net Sales", f"CALCULATE ( SUM ( {FCT}[line_amount] ), {SALES} )", "#,0.00"),
        ("Gross Sales",
         f"CALCULATE ( SUM ( {FCT}[line_amount] ), {SALES}, {FCT}[is_cancellation] = FALSE () )",
         "#,0.00"),
        ("Cancelled Value",
         f"-CALCULATE ( SUM ( {FCT}[line_amount] ), {SALES}, {FCT}[is_cancellation] = TRUE () )",
         "#,0.00"),
        ("Orders",
         f"CALCULATE ( DISTINCTCOUNT ( {FCT}[invoice] ), {SALES}, {FCT}[is_cancellation] = FALSE () )",
         "#,0"),
        ("Average Order Value", "DIVIDE ( [Gross Sales], [Orders] )", "#,0.00"),
        ("Buying Customers",
         f"CALCULATE ( DISTINCTCOUNTNOBLANK ( {FCT}[customer_id] ), {SALES}, {FCT}[is_cancellation] = FALSE () )",
         "#,0"),
        ("Cancellation Rate", "DIVIDE ( [Cancelled Value], [Gross Sales] )", "0.0%"),
        ("Net Sales PY",
         f"CALCULATE ( [Net Sales], SAMEPERIODLASTYEAR ( {DATE}[date_key] ) )", "#,0.00"),
        ("Scenario Net Sales",
         "[Net Sales] * ( 1 + [Price Change] ) * ( 1 + [Price Elasticity] * [Price Change] )", "#,0.00"),
        ("Scenario Change", "[Scenario Net Sales] - [Net Sales]", "#,0.00"),
        ("Cancel Scenario Net Sales", "[Net Sales] + [Cancelled Value] * [Cancel Reduction]",
         "#,0.00"),
        ("Net Sales Share",
         f"DIVIDE ( [Net Sales], CALCULATE ( [Net Sales], REMOVEFILTERS ( {COUNTRY} ) ) )", "0.0%"),
    ],
    QUALITY: [("Check Lines", f"SUM ( {QUALITY}[lines] )", "#,0")],
    DIST: [("Orders in Bucket", f"SUM ( {DIST}[orders] )", "#,0")],
    HEAT: [("Heat Orders", f"SUM ( {HEAT}[orders] )", "#,0")],
    RFM: [
        ("Customers Scored", f"COUNTROWS ( {RFM} )", "#,0"),
        ("Repeat Customer Rate",
         f"DIVIDE ( CALCULATE ( COUNTROWS ( {RFM} ), {RFM}[frequency] > 1 ), [Customers Scored] )",
         "0.0%"),
    ],
    SEGMENTS: [
        ("Segment Net Sales", f"SUM ( {SEGMENTS}[net_sales] )", "#,0"),
        ("Segment Customers", f"SUM ( {SEGMENTS}[customers] )", "#,0"),
    ],
    PARETO: [
        ("Decile Sales Share", f"SUM ( {PARETO}[share_of_net_sales] )", "0.0%"),
        ("Cumulative Sales Share", f"MAX ( {PARETO}[cumulative_share] )", "0.0%"),
        ("Top 20 Percent Share",
         f"CALCULATE ( MAX ( {PARETO}[cumulative_share] ), {PARETO}[decile] <= 2 )", "0.0%"),
    ],
    COHORTS: [
        ("Retention Rate",
         f"DIVIDE ( SUM ( {COHORTS}[customers_active] ), SUM ( {COHORTS}[cohort_size] ) )", "0.0%"),
    ],
    WEEKLY: [("Weekly Net Sales", f"SUM ( {WEEKLY}[net_sales] )", "#,0")],
    BACKTEST: [
        ("Actual Weekly Sales", f"AVERAGE ( {BACKTEST}[actual] )", "#,0"),
        ("Forecast Weekly Sales", f"SUM ( {BACKTEST}[forecast] )", "#,0"),
    ],
    PRICE: [("Price Change", f"SELECTEDVALUE ( {PRICE}[price_change_pct], 0 ) / 100", "0%")],
    ELAST: [("Price Elasticity", f"SELECTEDVALUE ( {ELAST}[elasticity], -1 )", "0.0")],
    CANCEL: [
        ("Cancel Reduction", f"SELECTEDVALUE ( {CANCEL}[cancel_reduction_pct], 0 ) / 100", "0%")
    ],
    ABC: [
        ("Product Net Sales", f"SUM ( {ABC}[net_sales] )", "#,0"),
        ("Product Cumulative Share", f"MAX ( {ABC}[cumulative_share] )", "0.0%"),
    ],
    ABC_SUM: [
        ("Class Products", f"SUM ( {ABC_SUM}[products] )", "#,0"),
        ("Class Sales Share", f"SUM ( {ABC_SUM}[share_of_net_sales] )", "0.0%"),
        ("Class Product Share", f"SUM ( {ABC_SUM}[share_of_products] )", "0.0%"),
    ],
    PAIRS: [
        ("Pair Orders", f"SUM ( {PAIRS}[pair_orders] )", "#,0"),
        ("Pair Lift", f"MAX ( {PAIRS}[lift] )", "0.00"),
    ],
    CHURN_M: [
        ("ROC AUC", f"AVERAGE ( {CHURN_M}[roc_auc] )", "0.000"),
        ("Average Precision", f"AVERAGE ( {CHURN_M}[avg_precision] )", "0.000"),
        ("Top Decile Lift", f"AVERAGE ( {CHURN_M}[top_decile_lift] )", "0.00"),
        ("Base Rate", f"AVERAGE ( {CHURN_M}[base_rate] )", "0.0%"),
    ],
    CHURN_C: [
        ("Mean Estimate", f"DIVIDE ( SUMX ( {CHURN_C}, {CHURN_C}[mean_estimate] * {CHURN_C}[customers] ), SUM ( {CHURN_C}[customers] ) )", "0.0%"),
        ("Observed Rate", f"DIVIDE ( SUMX ( {CHURN_C}, {CHURN_C}[observed_rate] * {CHURN_C}[customers] ), SUM ( {CHURN_C}[customers] ) )", "0.0%"),
    ],
    FMETRICS: [
        ("Forecast WAPE", f"AVERAGE ( {FMETRICS}[wape] )", "0.0%"),
        ("Forecast MAE", f"AVERAGE ( {FMETRICS}[mae] )", "#,0"),
        ("Skill vs Seasonal Naive", f"AVERAGE ( {FMETRICS}[skill_vs_seasonal_naive] )", "0.0%"),
    ],
}  # fmt: skip

# Scenario measures at the default selection SCENARIO (SQL twin in the same SQL file).
SCENARIO_REFERENCE = {
    "Scenario Net Sales": "scenario_net_sales",
    "Cancel Scenario Net Sales": "cancel_scenario_net_sales",
}

# Measure -> key in reference_values.json (SQL twin in sql/powerbi_reference_values.sql).
REFERENCE = {
    "Net Sales": "net_sales", "Gross Sales": "gross_sales", "Cancelled Value": "cancelled_value",
    "Orders": "orders", "Average Order Value": "average_order_value",
    "Buying Customers": "buying_customers", "Cancellation Rate": "cancellation_rate",
    "Customers Scored": "customers_scored", "Repeat Customer Rate": "repeat_customer_rate",
    "Top 20 Percent Share": "top_20_percent_share",
}  # fmt: skip


def report_pages() -> list:
    summary = [
        textbox("title", 20, 8, 1240, 40, "Executive summary: sales, orders and customers", 22, 1),
        textbox(
            "note",
            20,
            50,
            1240,
            30,
            "GBP, after cleaning (repeat lines counted once; postage, zero prices and "
            "adjustments excluded). UK online retailer, Dec 2009 - 9 Dec 2011; Dec 2011 is partial.",
            11,
            2,
        ),
        slicer("s_year", 20, 90, 240, DATE, "year", 3, "Year"),
        slicer("s_country", 280, 90, 300, COUNTRY, "country", 4, "Country"),
        kpi("k_net", 20, 190, "Net Sales", FCT, 5),
        kpi("k_orders", 270, 190, "Orders", FCT, 6),
        kpi("k_aov", 520, 190, "Average Order Value", FCT, 7),
        kpi("k_cust", 770, 190, "Buying Customers", FCT, 8),
        kpi("k_cancel", 1020, 190, "Cancellation Rate", FCT, 9),
        visual(
            "l_trend",
            20,
            305,
            780,
            400,
            "lineChart",
            {
                "Category": [column(DATE, "year_month")],
                "Y": [measure("Net Sales", FCT), measure("Net Sales PY", FCT)],
            },
            10,
            heading="Net sales by month, with the same month a year earlier",
            sort=sort_column(DATE, "year_month"),
        ),
        visual(
            "b_country",
            820,
            305,
            440,
            400,
            "clusteredBarChart",
            {"Category": [column(COUNTRY, "country")], "Y": [measure("Net Sales", FCT)]},
            11,
            heading="Net sales by country",
            sort=sort_measure(FCT, "Net Sales"),
        ),
    ]
    quality = [
        textbox(
            "title", 20, 8, 1240, 40, "EDA and data quality: can the numbers be trusted?", 22, 1
        ),
        textbox(
            "note",
            20,
            50,
            1240,
            30,
            "Every figure comes from reviewed SQL (docs/eda.md). The raw file is kept whole; "
            "cleaning is done with flags in the staging layer.",
            11,
            2,
        ),
        visual(
            "b_quality",
            20,
            90,
            620,
            340,
            "clusteredBarChart",
            {"Category": [column(QUALITY, "check_name")], "Y": [measure("Check Lines", QUALITY)]},
            3,
            heading="Raw lines affected by each check",
        ),
        visual(
            "h_value",
            660,
            90,
            600,
            340,
            "clusteredColumnChart",
            {"Category": [column(DIST, "bucket_label")], "Y": [measure("Orders in Bucket", DIST)]},
            4,
            heading="Orders by order value (GBP, log scale buckets)",
            sort=sort_column(DIST, "bucket_label"),
        ),
        visual(
            "c_cancel",
            20,
            450,
            620,
            300,
            "clusteredColumnChart",
            {"Category": [column(DATE, "year_month")], "Y": [measure("Cancelled Value", FCT)]},
            5,
            heading="Cancelled value by month (GBP)",
            sort=sort_column(DATE, "year_month"),
        ),
        visual(
            "m_heat",
            660,
            450,
            600,
            300,
            "pivotTable",
            {
                "Rows": [column(HEAT, "weekday_name")],
                "Columns": [column(HEAT, "hour_of_day")],
                "Values": [measure("Heat Orders", HEAT)],
            },
            6,
            heading="Orders by weekday and hour",
        ),
        visual(
            "t_largest",
            20,
            770,
            1240,
            190,
            "tableEx",
            {"Values": [column(LARGEST, c) for c, _ in TABLES[LARGEST]]},
            7,
            heading="Largest orders: check outliers before modelling",
            sort=sort_column(LARGEST, "order_value", "Descending"),
        ),
    ]
    customers = [
        textbox("title", 20, 8, 1240, 40, "Customers: who brings the value?", 22, 1),
        textbox(
            "note",
            20,
            50,
            1240,
            30,
            "Known customers only (lines without a customer ID are left out). RFM = recency, "
            "frequency, monetary; recency measured to 10 Dec 2011. Segments and shares are "
            "descriptive, not predictions.",
            11,
            2,
        ),
        kpi("k_scored", 20, 90, "Customers Scored", RFM, 3),
        kpi("k_repeat", 270, 90, "Repeat Customer Rate", RFM, 4),
        kpi("k_top20", 520, 90, "Top 20 Percent Share", PARETO, 5),
        visual(
            "tm_seg",
            20,
            205,
            620,
            330,
            "treemap",
            {
                "Group": [column(SEGMENTS, "segment")],
                "Values": [measure("Segment Net Sales", SEGMENTS)],
            },
            6,
            heading="Net sales by RFM segment (GBP)",
        ),
        visual(
            "b_seg",
            660,
            205,
            600,
            330,
            "clusteredBarChart",
            {
                "Category": [column(SEGMENTS, "segment")],
                "Y": [measure("Segment Customers", SEGMENTS)],
            },
            7,
            heading="Customers by RFM segment",
            sort=sort_measure(SEGMENTS, "Segment Customers"),
        ),
        visual(
            "c_pareto",
            20,
            555,
            620,
            300,
            "clusteredColumnChart",
            {"Category": [column(PARETO, "decile")], "Y": [measure("Decile Sales Share", PARETO)]},
            8,
            heading="Share of net sales by customer decile (1 = top 10 %)",
            sort=sort_column(PARETO, "decile"),
        ),
        visual(
            "l_pareto",
            660,
            555,
            600,
            300,
            "lineChart",
            {
                "Category": [column(PARETO, "decile")],
                "Y": [measure("Cumulative Sales Share", PARETO)],
            },
            9,
            heading="Cumulative share of net sales",
            sort=sort_column(PARETO, "decile"),
        ),
        visual(
            "t_rfm",
            20,
            875,
            1240,
            270,
            "tableEx",
            {"Values": [column(RFM, c) for c, _ in TABLES[RFM]]},
            10,
            heading="Customers by net sales (RFM scores 1-5, 5 = best)",
            sort=sort_column(RFM, "net_sales", "Descending"),
        ),
    ]
    retention = [
        textbox("title", 20, 8, 1240, 40, "Retention: do customers come back?", 22, 1),
        textbox(
            "note",
            20,
            50,
            1240,
            30,
            "Cohort = month of a customer's first order. Retention = share of the cohort that "
            "ordered in month n after it. Late cohorts have fewer observed months.",
            11,
            2,
        ),
        visual(
            "m_cohort",
            20,
            90,
            1240,
            420,
            "pivotTable",
            {
                "Rows": [column(COHORTS, "cohort_month")],
                "Columns": [column(COHORTS, "months_since")],
                "Values": [measure("Retention Rate", COHORTS)],
            },
            3,
            heading="Cohort retention by months since first order",
        ),
        visual(
            "l_curve",
            20,
            530,
            1240,
            190,
            "lineChart",
            {
                "Category": [column(COHORTS, "months_since")],
                "Y": [measure("Retention Rate", COHORTS)],
            },
            4,
            heading="Retention curve, all cohorts weighted by size",
            sort=sort_column(COHORTS, "months_since"),
        ),
    ]
    forecast = [
        textbox(
            "title", 20, 8, 1240, 40, "Demand forecast: do models beat simple baselines?", 22, 1
        ),
        textbox(
            "note",
            20,
            50,
            1240,
            30,
            "Weekly net sales, GBP. Rolling-origin backtest over the last 26 complete weeks: "
            "each forecast uses only data up to its origin. Model estimates, not advice; the "
            "series is short (two years), so learned models have little to learn from.",
            11,
            2,
        ),
        slicer("s_horizon", 20, 90, 240, BACKTEST, "horizon_weeks", 3, "Weeks ahead"),
        visual(
            "l_backtest",
            20,
            140,
            780,
            420,
            "lineChart",
            {
                "Category": [column(BACKTEST, "week_start")],
                "Series": [column(BACKTEST, "model")],
                "Y": [measure("Forecast Weekly Sales", BACKTEST)],
            },
            4,
            heading="Backtest forecasts by model, last 26 weeks (GBP)",
            sort=sort_column(BACKTEST, "week_start"),
        ),
        visual(
            "l_actual",
            820,
            140,
            440,
            420,
            "lineChart",
            {
                "Category": [column(WEEKLY, "week_start")],
                "Y": [measure("Weekly Net Sales", WEEKLY)],
            },
            5,
            heading="Actual weekly net sales (GBP)",
            sort=sort_column(WEEKLY, "week_start"),
        ),
        visual(
            "b_wape",
            20,
            580,
            620,
            330,
            "clusteredBarChart",
            {"Category": [column(FMETRICS, "model")], "Y": [measure("Forecast WAPE", FMETRICS)]},
            6,
            heading="WAPE by model (lower is better)",
            sort=sort_measure(FMETRICS, "Forecast WAPE", "Ascending"),
        ),
        visual(
            "t_metrics",
            660,
            580,
            600,
            330,
            "tableEx",
            {
                "Values": [
                    column(FMETRICS, "model"),
                    column(FMETRICS, "kind"),
                    column(FMETRICS, "weeks_tested"),
                    measure("Forecast MAE", FMETRICS),
                    measure("Forecast WAPE", FMETRICS),
                    measure("Skill vs Seasonal Naive", FMETRICS),
                ]
            },
            7,
            heading="Metrics (skill = improvement over seasonal naive)",
        ),
    ]
    churn = [
        textbox("title", 20, 8, 1240, 40, "Churn: which customers may stop buying?", 22, 1),
        textbox(
            "note",
            20,
            50,
            1240,
            30,
            "Churn = no order in the 90 days after the cut-off. Models are trained on earlier "
            "cut-offs and tested on the latest one with a fully observed window. Model estimates "
            "for screening, not certainties; the test window follows the autumn peak.",
            11,
            2,
        ),
        visual(
            "b_auc",
            20,
            90,
            420,
            300,
            "clusteredBarChart",
            {"Category": [column(CHURN_M, "model")], "Y": [measure("ROC AUC", CHURN_M)]},
            3,
            heading="ROC AUC on the test cut-off (0.5 = chance)",
            sort=sort_measure(CHURN_M, "ROC AUC"),
        ),
        visual(
            "t_cm",
            460,
            90,
            800,
            300,
            "tableEx",
            {
                "Values": [
                    column(CHURN_M, "model"),
                    column(CHURN_M, "kind"),
                    measure("ROC AUC", CHURN_M),
                    measure("Average Precision", CHURN_M),
                    measure("Top Decile Lift", CHURN_M),
                    measure("Base Rate", CHURN_M),
                ]
            },
            4,
            heading="Metrics (the recency baseline is a simple rule, not a model)",
        ),
        slicer("s_model", 20, 410, 300, CHURN_C, "model", 5, "Model"),
        visual(
            "l_calib",
            20,
            460,
            620,
            330,
            "lineChart",
            {
                "Category": [column(CHURN_C, "decile")],
                "Y": [measure("Mean Estimate", CHURN_C), measure("Observed Rate", CHURN_C)],
            },
            6,
            heading="Calibration: estimate vs observed churn by decile",
            sort=sort_column(CHURN_C, "decile"),
        ),
        visual(
            "t_cand",
            660,
            410,
            600,
            380,
            "tableEx",
            {"Values": [column(CHURN_K, c) for c, _ in TABLES[CHURN_K]]},
            7,
            heading="Customers to screen first (estimate x last-year sales)",
            sort=sort_column(CHURN_K, "value_at_risk", "Descending"),
        ),
    ]
    products = [
        textbox(
            "title",
            20,
            8,
            1240,
            40,
            "Products: what carries the sales, what sells together?",
            22,
            1,
        ),
        textbox(
            "note",
            20,
            50,
            1240,
            30,
            "ABC: class A = products up to 80 % of cumulative net sales, B = up to 95 %, C = the "
            "rest. Pairs: products in the same order; lift above 1 = bought together more than "
            "by chance. Pairs need at least 20 orders; they are leads to check, not causes.",
            11,
            2,
        ),
        visual(
            "b_abc",
            20,
            90,
            420,
            300,
            "clusteredColumnChart",
            {
                "Category": [column(ABC_SUM, "abc_class")],
                "Y": [
                    measure("Class Sales Share", ABC_SUM),
                    measure("Class Product Share", ABC_SUM),
                ],
            },
            3,
            heading="Share of net sales and of products by ABC class",
            sort=sort_column(ABC_SUM, "abc_class"),
        ),
        visual(
            "l_abc",
            460,
            90,
            800,
            300,
            "lineChart",
            {
                "Category": [column(ABC, "sales_rank")],
                "Y": [measure("Product Cumulative Share", ABC)],
            },
            4,
            heading="Cumulative share of net sales by product rank",
            sort=sort_column(ABC, "sales_rank"),
        ),
        visual(
            "t_abc",
            20,
            410,
            620,
            420,
            "tableEx",
            {
                "Values": [
                    column(ABC, "sales_rank"),
                    column(ABC, "stock_code"),
                    column(ABC, "description"),
                    column(ABC, "abc_class"),
                    measure("Product Net Sales", ABC),
                ]
            },
            5,
            heading="Products by net sales (GBP)",
            sort=sort_column(ABC, "sales_rank"),
        ),
        visual(
            "t_pairs",
            660,
            410,
            600,
            420,
            "tableEx",
            {
                "Values": [
                    column(PAIRS, "a_description"),
                    column(PAIRS, "b_description"),
                    measure("Pair Orders", PAIRS),
                    measure("Pair Lift", PAIRS),
                    column(PAIRS, "confidence_a_to_b"),
                ]
            },
            6,
            heading="Products bought together (top 100 pairs by lift)",
            sort=sort_measure(PAIRS, "Pair Lift"),
        ),
    ]
    whatif = [
        textbox("title", 20, 8, 1240, 40, "What-if: price and cancellation scenarios", 22, 1),
        textbox(
            "note",
            20,
            50,
            1240,
            40,
            "Scenario = Net Sales x (1 + price change) x (1 + elasticity x price change). "
            "Elasticity is an assumption you choose, not estimated from this data. Cancellation "
            "scenario: the chosen share of cancelled value is kept as sales. Illustrations, "
            "not forecasts.",
            11,
            2,
        ),
        slicer("s_price", 20, 100, 300, PRICE, "price_change_pct", 3, "Price change (%)"),
        slicer("s_elast", 340, 100, 300, ELAST, "elasticity", 4, "Price elasticity (assumed)"),
        slicer(
            "s_cancel", 660, 100, 300, CANCEL, "cancel_reduction_pct", 5, "Cancelled value kept (%)"
        ),  # fmt: skip
        kpi("k_base", 20, 200, "Net Sales", FCT, 6),
        kpi("k_scen", 270, 200, "Scenario Net Sales", FCT, 7),
        kpi("k_delta", 520, 200, "Scenario Change", FCT, 8),
        kpi("k_cscen", 770, 200, "Cancel Scenario Net Sales", FCT, 9, width=300),
        visual(
            "l_scen",
            20,
            320,
            1240,
            420,
            "lineChart",
            {
                "Category": [column(DATE, "year_month")],
                "Y": [measure("Net Sales", FCT), measure("Scenario Net Sales", FCT)],
            },
            10,
            heading="Net sales by month: actual and price scenario (GBP)",
            sort=sort_column(DATE, "year_month"),
        ),
    ]
    return [
        ("summary", "Executive summary", 720, summary),
        ("quality", "EDA and data quality", 980, quality),
        ("customers", "Customers", 1170, customers),
        ("retention", "Retention", 740, retention),
        ("forecast", "Demand forecast", 940, forecast),
        ("churn", "Churn", 820, churn),
        ("products", "Products", 860, products),
        ("whatif", "What-if", 760, whatif),
    ]


def measures_markdown() -> str:
    lines = [
        "# Power BI measures (DAX)",
        "",
        "Generated by `uv run build-powerbi --write-docs` from `src/retail/powerbi.py`; a test keeps",
        "this file in sync. Source: CSV files from `uv run export-powerbi` (folder `data\\export\\powerbi`).",
        "SQL twins of the first seven measures and of Customers Scored, Repeat Customer Rate and Top 20 Percent Share are in `sql/powerbi_reference_values.sql`; the values",
        "in `reference_values.json` are what the cards show for the whole data set (no slicer).",
        "The what-if measures (`Scenario Net Sales`, `Cancel Scenario Net Sales`) have SQL twins at the",
        "default selection price +5 %, elasticity -1.2, 25 % of cancelled value kept; with those",
        "selected the cards must show `scenario_net_sales` and `cancel_scenario_net_sales`.",
        "",
        "## Relationships (many to one, single direction)",
        "",
        "| From | To | Active |",
        "|---|---|---|",
    ]
    for ft, fc, tt, tc, active in RELATIONSHIPS:
        lines.append(f"| {ft}[{fc}] | {tt}[{tc}] | {'yes' if active else 'no'} |")
    lines += [
        "",
        "The EDA tables (`eda_*`) are deliberately not related to the model: each holds a",
        "finished query result from `sql/`.",
        "",
        "## Measures",
        "",
        "```dax",
    ]
    for items in MEASURES.values():
        for name, dax, _fmt in items:
            lines += [f"{name} =", f"    {dax}", ""]
    lines += [
        "```",
        "",
        "`Net Sales PY` and the monthly trend need the contiguous `dim_date` (one row per day).",
        "Dec 2011 holds only 9 days, so its year-on-year comparison is not like for like.",
    ]
    return "\n".join(lines) + "\n"


def export_powerbi(warehouse: Path, out_dir: Path) -> dict[str, int]:
    """Model CSVs, EDA CSVs and reference_values.json; header order checked against TABLES."""
    out_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    with duckdb.connect(str(warehouse), read_only=True) as conn:
        for table, sql in MODEL_SQL.items():
            target = (out_dir / f"{table}.csv").as_posix()
            conn.execute(f"copy ({sql}) to '{target}' (header, delimiter ',')")
            counts[table] = conn.execute(f"select count(*) from read_csv('{target}')").fetchone()[0]
        ref_sql = (SQL_DIR / "powerbi_reference_values.sql").read_text(encoding="utf-8")
        cur = conn.execute(ref_sql)
        reference = dict(zip([d[0] for d in cur.description], cur.fetchone(), strict=True))
    counts.update({k: v for k, v in export_eda(warehouse, out_dir).items() if k in EDA_TABLES})
    counts.update(export_customers(warehouse, out_dir))
    counts["forecast_backtest_rows"] = export_forecast(warehouse, out_dir)["forecasts"]
    counts.update(export_products(warehouse, out_dir))
    counts["churn_candidates"] = export_churn(warehouse, out_dir)["candidates"]
    assert set(CUSTOMER_QUERIES) <= set(TABLES)
    for extra in set(QUERIES) - set(EDA_TABLES):
        (out_dir / f"{extra}.csv").unlink(missing_ok=True)
    for table, (col, values) in WHATIF_VALUES.items():
        (out_dir / f"{table}.csv").write_text(
            "\n".join([col, *map(str, values)]) + "\n", encoding="utf-8"
        )
    (out_dir / "reference_values.json").write_text(
        json.dumps(reference, indent=2), encoding="utf-8"
    )
    check_exports(out_dir)
    return counts


def check_exports(folder: Path) -> None:
    """Fail clearly if a CSV is missing or its header no longer matches the model."""
    import csv

    for table, columns in TABLES.items():
        path = folder / f"{table}.csv"
        if not path.is_file():
            raise SystemExit(f"Missing export file: {path}")
        with path.open(encoding="utf-8", newline="") as handle:
            header = next(csv.reader(handle), [])
        if header != [name for name, _ in columns]:
            raise SystemExit(f"{path.name}: header {header} does not match the model")


def build_project(out: Path, export_dir: Path) -> Path:
    for sub in (f"{NAME}.SemanticModel", f"{NAME}.Report"):
        shutil.rmtree(out / sub, ignore_errors=True)
    build_model(out / f"{NAME}.SemanticModel", export_dir, TABLES, RELATIONSHIPS, MEASURES, SORT_BY)
    build_report(out / f"{NAME}.Report", THEME.read_bytes(), NAME, report_pages())
    project = out / f"{NAME}.pbip"
    write_project_file(project, NAME)
    return project


def export_main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Write the CSV files the Power BI model imports.")
    parser.add_argument("--warehouse", type=Path, default=Path("data/warehouse/retail.duckdb"))
    parser.add_argument("--out-dir", type=Path, default=EXPORT_DIR)
    args = parser.parse_args(argv)
    if not args.warehouse.exists():
        raise SystemExit(f"{args.warehouse} not found. Run `uv run build-marts` first.")
    for name, n in export_powerbi(args.warehouse, args.out_dir).items():
        print(f"{name}: {n:,} rows")
    print(f"Wrote {args.out_dir / 'reference_values.json'}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Generate the Power BI project (PBIP).")
    parser.add_argument("--export-dir", type=Path, default=EXPORT_DIR)
    parser.add_argument("--output-dir", type=Path, default=OUT)
    parser.add_argument(
        "--write-docs", action="store_true", help="rewrite docs/powerbi/measures.md"
    )
    args = parser.parse_args(argv)
    if args.write_docs:
        (ROOT / "docs" / "powerbi" / "measures.md").write_text(
            measures_markdown(), encoding="utf-8"
        )
        print("Wrote docs/powerbi/measures.md")
        return
    export_dir = args.export_dir.resolve()
    check_exports(export_dir)
    project = build_project(args.output_dir, export_dir)
    print(f"Wrote {project.resolve()}\nExportFolder = {export_dir}")


if __name__ == "__main__":
    main()
