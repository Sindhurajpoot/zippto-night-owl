"""Shared cached data loading, filtering, and analytics helpers for Zippto Night Owl."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

DATA_DIR = Path("data")
HOUR_BANDS = ["00-04", "04-08", "08-12", "12-17", "17-22", "22-24"]
CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
EXPERIMENT_GROUPS = ["control", "free_delivery", "unassigned"]
LAUNCH_DATE = pd.Timestamp("2026-09-28")


@st.cache_data
def load_orders() -> pd.DataFrame:
    df = pd.read_parquet(DATA_DIR / "orders_clean.parquet")
    df["week"] = df["ts"].dt.to_period("W-SUN").dt.start_time.dt.date
    df["date"] = df["ts"].dt.normalize()
    df["band"] = pd.cut(
        df["hr"],
        [-1, 3, 7, 11, 16, 21, 23],
        labels=HOUR_BANDS,
    ).astype(str)
    df["net_gmv"] = df["gmv"] - df["refund"]
    df["var_margin"] = df["net_revenue"] - df["rider_cost"] - df["packaging"]
    df["margin"] = df["var_margin"] - df["store_cost"]
    df["margin_refund_adj"] = df["margin"] - df["refund"]
    df["on_time_f"] = df["on_time"].astype(float)
    df["refunded"] = (df["refund"] > 0).astype(float)
    df["night_week"] = ((df["ts"] - LAUNCH_DATE).dt.days // 7) + 1
    return df


@st.cache_data
def load_cost_sheet() -> dict[str, Any]:
    return json.loads((DATA_DIR / "cost_sheet.json").read_text(encoding="utf-8"))


@st.cache_data
def load_store_nights() -> pd.DataFrame:
    df = pd.read_csv(DATA_DIR / "store_nights.csv")
    df["d"] = pd.to_datetime(df["d"])
    return df


@st.cache_data
def load_margin_band_city() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "margin_band_city.csv")


@st.cache_data
def load_weekly_lift() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "weekly_lift.csv")


@st.cache_data
def load_forecast() -> pd.DataFrame:
    df = pd.read_csv(DATA_DIR / "forecast.csv")
    df["date"] = pd.to_datetime(df["date"])
    return df


@st.cache_data
def load_stores() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "stores.csv")


@st.cache_data
def load_experiment_assignment() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "experiment_assignment.csv")


def get_active_margin_col(include_refunds: bool) -> str:
    return "margin_refund_adj" if include_refunds else "margin"


def apply_global_filters(
    df: pd.DataFrame,
    since_launch: bool,
    cities: list[str],
    bands: list[str],
    weeks: list[Any],
    groups: list[str],
) -> pd.DataFrame:
    out = df
    if since_launch:
        out = out[out["since_launch"]]
    if cities:
        out = out[out["city"].isin(cities)]
    if bands:
        out = out[out["band"].isin(bands)]
    if weeks:
        out = out[out["week"].isin(weeks)]
    if groups:
        out = out[out["experiment_group"].isin(groups)]
    return out


def compute_repeat_rate(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0
    counts = df.groupby("customer_id", observed=True).size()
    return float((counts >= 2).mean())


def summarize_group(
    df: pd.DataFrame, group_col: str, margin_col: str
) -> pd.DataFrame:
    agg = (
        df.groupby(group_col, observed=True)
        .agg(
            orders=("order_id", "size"),
            gmv=("gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            aov=("gmv", "mean"),
            net_revenue=("net_revenue", "mean"),
            rider_cost=("rider_cost", "mean"),
            store_cost=("store_cost", "mean"),
            refund_sum=("refund", "sum"),
            margin_per_order=(margin_col, "mean"),
            total_margin=(margin_col, "sum"),
            on_time=("on_time_f", "mean"),
            customers=("customer_id", "nunique"),
        )
        .reset_index()
    )
    cust_orders = df.groupby([group_col, "customer_id"], observed=True).size()
    repeat_by_group = (cust_orders >= 2).groupby(level=0).mean()
    agg["repeat_rate"] = agg[group_col].map(repeat_by_group).fillna(0.0)
    agg["refund_rate"] = (agg["refund_sum"] / agg["gmv"].where(agg["gmv"] > 0)).fillna(0.0)
    return agg.drop(columns=["refund_sum"])


def get_experiment_summary_table() -> pd.DataFrame:
    """Verified M4 experiment readout from experiment_output.txt."""
    return pd.DataFrame(
        [
            {
                "Metric": "Pre-launch orders / user",
                "Scope": "Balance check",
                "Free delivery": 3.4076,
                "Control": 3.4141,
                "Diff": -0.0065,
                "CI 95% low": -0.0648,
                "CI 95% high": 0.0517,
                "Lift %": -0.19,
                "p-value": 0.826,
                "Verdict": "Balanced",
            },
            {
                "Metric": "Pre-launch GMV / user (₹)",
                "Scope": "Balance check",
                "Free delivery": 1961.78,
                "Control": 1972.91,
                "Diff": -11.13,
                "CI 95% low": -46.19,
                "CI 95% high": 23.93,
                "Lift %": -0.56,
                "p-value": 0.534,
                "Verdict": "Balanced",
            },
            {
                "Metric": "Night conversion rate",
                "Scope": "Post-launch",
                "Free delivery": 0.2153,
                "Control": 0.2118,
                "Diff": 0.0035,
                "CI 95% low": -0.0043,
                "CI 95% high": 0.0114,
                "Lift %": 1.67,
                "p-value": 0.377,
                "Verdict": "Not significant",
            },
            {
                "Metric": "Night orders / user",
                "Scope": "Post-launch",
                "Free delivery": 0.7467,
                "Control": 0.6501,
                "Diff": 0.0966,
                "CI 95% low": 0.0670,
                "CI 95% high": 0.1262,
                "Lift %": 14.85,
                "p-value": 1.66e-10,
                "Verdict": "Significant (+)",
            },
            {
                "Metric": "Day orders / user",
                "Scope": "Post-launch",
                "Free delivery": 3.4539,
                "Control": 3.4213,
                "Diff": 0.0326,
                "CI 95% low": -0.0260,
                "CI 95% high": 0.0912,
                "Lift %": 0.95,
                "p-value": 0.275,
                "Verdict": "Not significant",
            },
            {
                "Metric": "All orders / user",
                "Scope": "Post-launch",
                "Free delivery": 4.2006,
                "Control": 4.0714,
                "Diff": 0.1292,
                "CI 95% low": 0.0635,
                "CI 95% high": 0.1949,
                "Lift %": 3.17,
                "p-value": 0.000115,
                "Verdict": "Significant (+)",
            },
            {
                "Metric": "Night variable CM / user (₹)",
                "Scope": "Post-launch",
                "Free delivery": 27.82,
                "Control": 40.30,
                "Diff": -12.48,
                "CI 95% low": -14.16,
                "CI 95% high": -10.80,
                "Lift %": -30.96,
                "p-value": 5.50e-48,
                "Verdict": "Significant (−)",
            },
            {
                "Metric": "Total variable CM / user (₹)",
                "Scope": "Post-launch",
                "Free delivery": 364.37,
                "Control": 371.84,
                "Diff": -7.47,
                "CI 95% low": -13.77,
                "CI 95% high": -1.16,
                "Lift %": -2.01,
                "p-value": 0.0204,
                "Verdict": "Significant (−)",
            },
            {
                "Metric": "Night AOV / order (₹, clustered)",
                "Scope": "Order-level",
                "Free delivery": 475.54,
                "Control": 474.54,
                "Diff": 0.99,
                "CI 95% low": -4.21,
                "CI 95% high": 6.19,
                "Lift %": 0.21,
                "p-value": 0.708,
                "Verdict": "No AOV change",
            },
            {
                "Metric": "Night CM / order (₹, clustered)",
                "Scope": "Order-level",
                "Free delivery": 37.26,
                "Control": 61.99,
                "Diff": -24.73,
                "CI 95% low": -25.87,
                "CI 95% high": -23.59,
                "Lift %": -39.89,
                "p-value": 0.0,
                "Verdict": "Fee subsidy loss",
            },
            {
                "Metric": "Night CM refund-adj / order (₹)",
                "Scope": "Order-level",
                "Free delivery": 24.40,
                "Control": 49.01,
                "Diff": -24.61,
                "CI 95% low": -26.54,
                "CI 95% high": -22.68,
                "Lift %": -50.21,
                "p-value": 2.11e-137,
                "Verdict": "Fee subsidy loss",
            },
        ]
    )


def get_12_questions_table() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "#": "Q1",
                "Question": "Delivered orders after cleaning (all 16 weeks)",
                "Answer": "316,981 orders",
                "SQL": "SELECT count(*) FROM orders;",
            },
            {
                "#": "Q2",
                "Question": "Net GMV (GMV − refunds) by city since launch, ranked",
                "Answer": "Bengaluru ₹32.12M · Mumbai ₹29.16M · Gurugram ₹17.02M · Hyderabad ₹16.82M",
                "SQL": "SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;",
            },
            {
                "#": "Q3",
                "Question": "Share of orders since launch that are night orders (%)",
                "Answer": "16.89% (29,343 of 173,726)",
                "SQL": "SELECT round(100.0*count(*) FILTER (period='night')/count(*),2) FROM orders WHERE since_launch;",
            },
            {
                "#": "Q4",
                "Question": "Average order value (GMV) of night and day orders since launch",
                "Answer": "Day ₹575.30 · Night ₹475.08",
                "SQL": "SELECT period, round(avg(gmv),2) FROM orders WHERE since_launch GROUP BY 1;",
            },
            {
                "#": "Q5",
                "Question": "On-time % (delivered ≤ promised minutes) since launch",
                "Answer": "Day 66.58% · Night 80.31%",
                "SQL": "SELECT period, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) FROM orders WHERE since_launch GROUP BY 1;",
            },
            {
                "#": "Q6",
                "Question": "Contribution margin per order (incl. store-nights) since launch",
                "Answer": "Day ₹97.17 · Night −₹21.52",
                "SQL": "WITH a AS (SELECT period, count(*) n, sum(net_revenue-rider_cost-packaging) v FROM orders WHERE since_launch GROUP BY 1) SELECT period, round((v - CASE WHEN period='night' THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/n,2) FROM a;",
            },
            {
                "#": "Q7",
                "Question": "City with the most negative CM per night order",
                "Answer": "Hyderabad (−₹52.14) · Gurugram (−₹50.65) · Mumbai (−₹9.41) · Bengaluru (−₹1.77)",
                "SQL": "WITH a AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-packaging) v FROM orders WHERE since_launch AND period='night' GROUP BY 1), s AS (SELECT city, sum(cost) c FROM store_nights GROUP BY 1) SELECT city, round((v-c)/n,2) cm_per_order FROM a JOIN s USING(city) ORDER BY 2;",
            },
            {
                "#": "Q8",
                "Question": "Night repeat rate (2+ night orders since launch)",
                "Answer": "85.72% of 8,968 night customers",
                "SQL": "SELECT round(100*avg((n>=2)::INT),2), count(*) FROM (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1);",
            },
            {
                "#": "Q9",
                "Question": "Refund rate (refunded GMV as % of GMV) since launch",
                "Answer": "Day 1.810% · Night 2.719%",
                "SQL": "SELECT period, round(100*sum(refund)/sum(gmv),3) FROM orders WHERE since_launch GROUP BY 1;",
            },
            {
                "#": "Q10",
                "Question": "Duplicate order rows removed",
                "Answer": "3,702 rows",
                "SQL": "SELECT count(*)-count(DISTINCT (order_id,status)) FROM raw;",
            },
            {
                "#": "Q11",
                "Question": "Raw rows with timestamps in UTC",
                "Answer": "102,224 rows ('Z' suffix shifted +330 min to IST)",
                "SQL": "SELECT count(*) FROM raw WHERE created_at LIKE '%Z';",
            },
            {
                "#": "Q12",
                "Question": "Experiment: night orders/user & % lift",
                "Answer": "Free delivery 0.7467 (15,754 / 21,098) vs Control 0.6501 (13,589 / 20,902) → +14.85% lift",
                "SQL": "WITH u AS (SELECT experiment_group g, count(*) users FROM read_csv('data/experiment_assignment.csv') GROUP BY 1), o AS (SELECT experiment_group g, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1) SELECT g, users, n, round(n*1.0/users,4) per_user FROM u JOIN o USING(g) ORDER BY g;",
            },
        ]
    )


def get_data_quality_table() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Issue": "Mixed UTC & IST timestamps",
                "Rows affected": "102,224",
                "Before": "legacy_pos rows stored with UTC 'Z' suffix (5h30m behind IST)",
                "Fix applied": "Detect LIKE '%Z', parse timestamp and add +330 minutes to convert to IST before midnight windowing",
                "After": "All timestamps unified in IST (Asia/Kolkata)",
            },
            {
                "Issue": "Duplicate (order_id, status) rows",
                "Rows affected": "3,702",
                "Before": "340,249 raw rows including retried sync records",
                "Fix applied": "ROW_NUMBER() OVER (PARTITION BY order_id, status ORDER BY source_system) keeping rn = 1",
                "After": "336,547 unique (order_id, status) rows",
            },
            {
                "Issue": "Internal test orders",
                "Rows affected": "900",
                "Before": "Orders flagged is_test = true mixed into production",
                "Fix applied": "Filter WHERE NOT is_test",
                "After": "335,647 real customer status rows",
            },
            {
                "Issue": "Inconsistent city spellings",
                "Rows affected": "103,000+",
                "Before": "13 spellings (Bombay, mumbai, BLR, Bangalore, bengaluru, Gurgaon, gurugram, Hyd, hyderabad, etc.)",
                "Fix applied": "CASE lower(trim(city)) mapped to 4 canonical names",
                "After": "Bengaluru, Mumbai, Gurugram, Hyderabad",
            },
            {
                "Issue": "Refunds stored as negative rows",
                "Rows affected": "10,005",
                "Before": "Separate status='REFUNDED' rows with '-R' suffix and negative GMV",
                "Fix applied": "Strip '-R', negate sum(gmv), LEFT JOIN refund back onto original DELIVERED order",
                "After": "Refunds accurately tied to parent order; no double-counted rows",
            },
            {
                "Issue": "Cancelled orders",
                "Rows affected": "8,661",
                "Before": "status='CANCELLED' included in raw orders table",
                "Fix applied": "Filter WHERE status = 'DELIVERED' for KPI & unit-economics dataset",
                "After": "316,981 cleaned, delivered orders (16 weeks)",
            },
        ]
    )


def get_city_spelling_table() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"Raw spelling": "Bengaluru", "Canonical city": "Bengaluru", "Raw rows": 80300},
            {"Raw spelling": "bengaluru", "Canonical city": "Bengaluru", "Raw rows": 11624},
            {"Raw spelling": "Bangalore", "Canonical city": "Bengaluru", "Raw rows": 11578},
            {"Raw spelling": "BLR", "Canonical city": "Bengaluru", "Raw rows": 11501},
            {"Raw spelling": "Mumbai", "Canonical city": "Mumbai", "Raw rows": 72839},
            {"Raw spelling": "Bombay", "Canonical city": "Mumbai", "Raw rows": 15687},
            {"Raw spelling": "mumbai", "Canonical city": "Mumbai", "Raw rows": 15577},
            {"Raw spelling": "Gurugram", "Canonical city": "Gurugram", "Raw rows": 42640},
            {"Raw spelling": "Gurgaon", "Canonical city": "Gurugram", "Raw rows": 9228},
            {"Raw spelling": "gurugram", "Canonical city": "Gurugram", "Raw rows": 9088},
            {"Raw spelling": "Hyderabad", "Canonical city": "Hyderabad", "Raw rows": 42111},
            {"Raw spelling": "hyderabad", "Canonical city": "Hyderabad", "Raw rows": 9041},
            {"Raw spelling": "Hyd", "Canonical city": "Hyderabad", "Raw rows": 9035},
        ]
    )


def answer_data_question(
    prompt: str,
    df_all: pd.DataFrame,
    df_filtered: pd.DataFrame,
    margin_col: str,
) -> tuple[str, pd.DataFrame | None]:
    """Fast local natural-language Q&A over the cleaned Zippto Night Owl dataset."""
    q = prompt.lower().strip()
    post = df_all[df_all["since_launch"]]
    night = post[post["period"] == "night"]
    day = post[post["period"] == "day"]

    if any(k in q for k in ["worst city", "most negative", "lose most", "biggest loss"]):
        tbl = (
            night.groupby("city", observed=True)
            .agg(
                orders=("order_id", "size"),
                aov=("gmv", "mean"),
                margin_per_order=(margin_col, "mean"),
                total_margin=(margin_col, "sum"),
            )
            .sort_values("margin_per_order")
            .reset_index()
        )
        worst = tbl.iloc[0]
        return (
            f"**{worst['city']}** has the most negative night contribution margin at "
            f"**₹{worst['margin_per_order']:,.2f}/order** (total night P&L: **₹{worst['total_margin']:,.0f}** across {int(worst['orders']):,} orders). "
            f"All 4 cities are currently negative at night because fixed store cost (₹2,300/store-night) averages **₹70.23/order** at ~32.7 orders/store-night (breakeven is **47.2**).",
            tbl,
        )

    if any(k in q for k in ["gmv", "revenue", "sales"]) and "city" in q:
        tbl = (
            post.groupby("city", observed=True)
            .agg(orders=("order_id", "size"), net_gmv=("net_gmv", "sum"), aov=("gmv", "mean"))
            .sort_values("net_gmv", ascending=False)
            .reset_index()
        )
        top = tbl.iloc[0]
        return (
            f"Since launch (28 Sep 2026), **{top['city']}** leads net GMV at **₹{top['net_gmv']/1e6:,.2f}M** "
            f"across **{int(top['orders']):,}** delivered orders. Full ranking below:",
            tbl,
        )

    if any(k in q for k in ["experiment", "free delivery", "lift", "novelty", "control", "srm"]):
        wl = load_weekly_lift()
        return (
            "The free-delivery experiment passed randomization checks (**SRM p = 0.34**, **city balance p = 0.49**). "
            "Overall, free delivery drove **+14.85%** more night orders/user (0.7467 vs 0.6501, p = 1.66e-10), "
            "but **did not move AOV** (+₹0.99, p = 0.71) and cut night variable CM/user by **−30.96%** (−₹12.48/user). "
            "Crucially, the lift shows strong **novelty decay**: **+36.6% in Week 1**, falling to **−0.0% in Week 8** (slope −4.26 pts/week, p = 0.0022).",
            wl.rename(columns={"week": "Week", "control": "Control", "free_delivery": "Free delivery", "lift_pct": "Lift %"}),
        )

    if any(k in q for k in ["refund", "return"]):
        tbl = (
            post.groupby("period", observed=True)
            .agg(orders=("order_id", "size"), gmv=("gmv", "sum"), refunds=("refund", "sum"))
            .reset_index()
        )
        tbl["refund_rate_pct"] = (100 * tbl["refunds"] / tbl["gmv"]).round(3)
        return (
            "Night orders have a **50% higher refund rate** than day orders since launch: "
            "**2.719%** of GMV at night vs **1.810%** during the day.",
            tbl,
        )

    if any(k in q for k in ["on-time", "on time", "late", "delivery time", "sla"]):
        tbl = (
            post.groupby(["period", "city"], observed=True)
            .agg(orders=("order_id", "size"), on_time_pct=("on_time_f", lambda s: round(100 * s.mean(), 2)))
            .reset_index()
        )
        n_ot = 100 * night["on_time_f"].mean()
        d_ot = 100 * day["on_time_f"].mean()
        return (
            f"Night delivery is significantly **faster / more reliable** than day: "
            f"**{n_ot:.2f}%** on-time at night vs **{d_ot:.2f}%** during the day (lower traffic & congestion).",
            tbl,
        )

    if any(k in q for k in ["repeat", "habit", "retention", "loyalty"]):
        n_rep = 100 * compute_repeat_rate(night)
        d_rep = 100 * compute_repeat_rate(day)
        return (
            f"Since launch, **{n_rep:.2f}%** of night customers ({night['customer_id'].nunique():,} users) placed **2+ night orders**, "
            f"compared with **{d_rep:.2f}%** for day customers. However, comparing night users' day orders pre- vs post-launch "
            f"shows **no incremental day-time halo** (~0.43 day orders/week before and after).",
            None,
        )

    if any(k in q for k in ["forecast", "next 4", "predict", "demand"]):
        fc = load_forecast()
        return (
            f"Using a 28-day weekday-mean model (**3.70% backtest MAPE**), projected night demand for the next 4 weeks "
            f"(23 Nov – 20 Dec 2026) is **{fc['forecast'].sum():,.0f} orders** (~**3,570 orders/week**).",
            fc,
        )

    if any(k in q for k in ["breakeven", "break even", "break-even", "store night", "store-night", "cost"]):
        var_cm = float(night["var_margin"].mean())
        be = 2300.0 / var_cm
        actual = len(night) / len(load_store_nights())
        return (
            f"At night, variable contribution margin is **₹{var_cm:,.2f}/order** (before fixed store cost). "
            f"Each night-enabled store costs **₹2,300/night**, so breakeven is **{be:.1f} orders/store-night**. "
            f"Current average utilization is **{actual:.1f} orders/store-night** — a shortfall of **{be - actual:.1f} orders/store-night**.",
            None,
        )

    if any(k in q for k in ["margin", "profit", "lose", "loss", "make money", "unit economic"]):
        n_cm = float(night[margin_col].mean())
        d_cm = float(day[margin_col].mean())
        total_loss = float(night[margin_col].sum())
        label = "refund-adjusted CM" if margin_col == "margin_refund_adj" else "CM (cost-sheet)"
        return (
            f"**No — late-night orders are currently losing money.** Since launch, night {label} is **₹{n_cm:,.2f}/order** "
            f"(total: **₹{total_loss:,.0f}** across {len(night):,} night orders), vs **₹{d_cm:,.2f}/order** during the day.",
            summarize_group(post, "city", margin_col)[
                ["city", "orders", "aov", "margin_per_order", "total_margin", "on_time", "repeat_rate"]
            ],
        )

    if any(k in q for k in ["filter", "current", "selection", "summary", "how many"]):
        return (
            f"In your **current filtered view**: **{len(df_filtered):,}** delivered orders, "
            f"**₹{df_filtered['net_gmv'].sum()/1e6:,.2f}M** net GMV, **₹{df_filtered['gmv'].mean():,.0f}** AOV, "
            f"**₹{df_filtered[margin_col].mean():,.2f}** CM/order, **{100*df_filtered['on_time_f'].mean():.1f}%** on-time, "
            f"and **{100*compute_repeat_rate(df_filtered):.1f}%** repeat rate.",
            summarize_group(df_filtered, "period", margin_col)[
                ["period", "orders", "net_gmv", "aov", "margin_per_order", "on_time", "repeat_rate"]
            ],
        )

    if any(k in q for k in ["duplicate", "utc", "clean", "data quality", "test"]):
        return (
            "Data cleaning removed **3,702 duplicate `(order_id, status)` rows**, dropped **900 test orders**, "
            "converted **102,224 UTC (`Z`) timestamps** to IST (+330 min), normalized **13 city spelling variants** to 4 cities, "
            "rolled up **10,005 negative refund rows**, and excluded **8,661 cancelled orders** — yielding **316,981** delivered orders.",
            get_data_quality_table(),
        )

    return (
        "Try asking about **worst city**, **night margin**, **breakeven orders/store-night**, "
        "**free-delivery experiment lift**, **refund rate**, **on-time %**, **repeat rate**, **4-week forecast**, "
        "**data quality**, or **current filter summary**.",
        None,
    )
