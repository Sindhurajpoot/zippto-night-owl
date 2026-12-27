"""Experiment readout (M4) — Free-delivery A/B test balance checks, lift CIs, and novelty decay."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from data_loader import get_experiment_summary_table, load_weekly_lift

st.title("Free-delivery experiment (M4)", icon=":material/science:", anchor=False)
st.caption(
    "Randomised 50/50 split of 42,000 users (21,098 free delivery vs 20,902 control) over 8 weeks post-launch."
)

# Randomization & headline readout cards
with st.grid(4, gap="medium"):
    st.metric(
        "SRM check (χ²)",
        "p = 0.34",
        "PASS · 21,098 vs 20,902",
        delta_color="off",
        border=True,
        height="stretch",
        help="Sample Ratio Mismatch chi-square test confirms no allocation skew.",
    )
    st.metric(
        "City balance (χ²)",
        "p = 0.49",
        "PASS · Balanced across 4 cities",
        delta_color="off",
        border=True,
        height="stretch",
        help="Randomization is balanced across Bengaluru, Mumbai, Gurugram, and Hyderabad.",
    )
    st.metric(
        "Night orders / user lift",
        "+14.85%",
        "0.7467 vs 0.6501 · p = 1.66e-10",
        delta_color="off",
        border=True,
        height="stretch",
        help="95% CI: [+0.0670, +0.1262] orders/user over 8 weeks.",
    )
    st.metric(
        "Night CM / user impact",
        "−30.96%",
        "₹27.82 vs ₹40.30 · p = 5.5e-48",
        delta_color="off",
        border=True,
        height="stretch",
        help="Free delivery waives ₹25/order fee without raising AOV (+₹0.99, p = 0.71).",
    )

st.warning(
    "Free delivery boosted week-1 night orders by **+36.6%**, but the lift decayed at **−4.26 pts/week (p = 0.0022)** "
    "and vanished completely by **Week 8 (−0.0%)**. Overall night variable margin per user dropped by **−₹12.48**.",
    icon=":material/warning:",
    title="Strong novelty effect detected",
)

wl = load_weekly_lift().copy()
wl["week_label"] = "W" + wl["week"].astype(str)
wl["control_r"] = wl["control"].round(4)
wl["free_r"] = wl["free_delivery"].round(4)
wl["lift_r"] = wl["lift_pct"].round(2)

col_l, col_r = st.columns(2, gap="medium")

with col_l.card(
    "Weekly night orders / user",
    icon=":material/show_chart:",
    caption="Free delivery converges to control by Week 8",
):
    st.echarts_chart(
        {
            "legend": {"top": 0},
            "tooltip": {"trigger": "axis"},
            "grid": {"left": 50, "right": 18, "top": 36, "bottom": 30},
            "dataset": {"source": wl[["week_label", "free_r", "control_r"]]},
            "xAxis": {"type": "category"},
            "yAxis": {"type": "value", "min": 0.07, "max": 0.115},
            "series": [
                {
                    "type": "line",
                    "name": "Free delivery",
                    "encode": {"x": "week_label", "y": "free_r"},
                    "smooth": True,
                    "symbolSize": 7,
                    "lineStyle": {"width": 2.5},
                },
                {
                    "type": "line",
                    "name": "Control (₹25 fee)",
                    "encode": {"x": "week_label", "y": "control_r"},
                    "smooth": True,
                    "symbolSize": 7,
                    "lineStyle": {"width": 2.5},
                },
            ],
        },
        height=290,
        alt="Weekly night orders per user for free delivery versus control converging by week 8",
    )

with col_r.card(
    "Novelty decay: weekly lift %",
    icon=":material/trending_down:",
    caption="OLS slope = −4.26 pts/week (R² = 0.81, p = 0.0022)",
):
    # Linear regression trendline matching experiment_output.txt
    wl["trend"] = (34.207 - 4.2579 * wl["week"]).round(2)
    st.echarts_chart(
        {
            "legend": {"top": 0},
            "tooltip": {"trigger": "axis", "valueFormatter": "%.1f%%"},
            "grid": {"left": 48, "right": 18, "top": 36, "bottom": 30},
            "dataset": {"source": wl[["week_label", "lift_r", "trend"]]},
            "xAxis": {"type": "category"},
            "yAxis": {"type": "value", "name": "Lift (%)"},
            "series": [
                {
                    "type": "bar",
                    "name": "Observed lift %",
                    "encode": {"x": "week_label", "y": "lift_r"},
                    "label": {"show": True, "position": "top", "formatter": "%.1f%%"},
                    "markLine": {
                        "silent": True,
                        "symbol": "none",
                        "data": [{"yAxis": 0}],
                        "lineStyle": {"type": "dashed"},
                    },
                },
                {
                    "type": "line",
                    "name": "Linear decay trend",
                    "encode": {"x": "week_label", "y": "trend"},
                    "symbol": "none",
                    "lineStyle": {"type": "dashed", "width": 2},
                },
            ],
        },
        height=290,
        alt="Weekly percentage lift in night orders declining from 36.6% in week 1 to 0% in week 8",
    )

# Full treatment effect table + lift bar chart
exp_df = get_experiment_summary_table()

with st.card(
    "Full experiment results table",
    icon=":material/table_chart:",
    caption="Welch t-tests at user level; customer-clustered SEs for order-level metrics",
) as exp_card:
    scope_filter = exp_card.header_extras.segmented_control(
        "Scope filter",
        ["All", "Balance check", "Post-launch", "Order-level"],
        default="All",
        required=True,
        label_visibility="collapsed",
        key="exp_scope",
    )
    shown = exp_df if scope_filter == "All" else exp_df[exp_df["Scope"] == scope_filter]

    st.dataframe(
        shown,
        hide_index=True,
        column_config={
            "Metric": st.column_config.TextColumn("Metric", pinned=True),
            "Scope": st.column_config.TextColumn("Scope"),
            "Free delivery": st.column_config.NumberColumn("Free delivery", format="%.4f"),
            "Control": st.column_config.NumberColumn("Control", format="%.4f"),
            "Diff": st.column_config.NumberColumn("Diff", format="%+.4f"),
            "CI 95% low": st.column_config.NumberColumn("CI low", format="%.4f"),
            "CI 95% high": st.column_config.NumberColumn("CI high", format="%.4f"),
            "Lift %": st.column_config.NumberColumn("Lift %", format="%+.2f%%"),
            "p-value": st.column_config.NumberColumn("p-value", format="%.4g"),
            "Verdict": st.column_config.TextColumn("Verdict"),
        },
        alt="Statistical summary of free-delivery experiment metrics, confidence intervals, and p-values",
    )

# Lift summary bar chart across post-launch & order-level metrics
lift_view = exp_df[exp_df["Scope"] != "Balance check"].sort_values("Lift %")
with st.card(
    "Treatment lift summary (%)",
    icon=":material/bar_chart:",
    caption="Order volume rises modestly (+14.9% night, +3.2% all) while contribution margin drops sharply",
):
    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}, "valueFormatter": "%.2f%%"},
            "grid": {"left": 210, "right": 36, "top": 14, "bottom": 28},
            "dataset": {"source": lift_view[["Metric", "Lift %"]]},
            "xAxis": {"type": "value", "name": "Lift (%)"},
            "yAxis": {"type": "category"},
            "series": [
                {
                    "type": "bar",
                    "encode": {"x": "Lift %", "y": "Metric"},
                    "label": {"show": True, "position": "right", "formatter": "%.1f%%"},
                    "markLine": {
                        "silent": True,
                        "symbol": "none",
                        "data": [{"xAxis": 0}],
                        "lineStyle": {"type": "dashed"},
                    },
                }
            ],
        },
        height=300,
        alt="Horizontal bar chart comparing percentage lift across experiment metrics",
    )
