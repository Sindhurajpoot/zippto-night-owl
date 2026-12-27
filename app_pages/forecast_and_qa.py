"""Bonus analysis — 4-week demand forecast, day-order halo check, and interactive Ask-the-Data chat."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from data_loader import (
    answer_data_question,
    apply_global_filters,
    get_active_margin_col,
    load_forecast,
    load_orders,
)

since_launch: bool = st.session_state.get("f_since_launch", True)
include_refunds: bool = st.session_state.get("f_include_refunds", False)
cities: list[str] = st.session_state.get("f_cities", [])
bands: list[str] = st.session_state.get("f_bands", [])
weeks: list = st.session_state.get("f_weeks", [])
groups: list[str] = st.session_state.get("f_groups", [])

df_all = load_orders()
df_filtered = apply_global_filters(df_all, since_launch, cities, bands, weeks, groups)
margin_col = get_active_margin_col(include_refunds)

st.title("Forecast, halo & ask the data", icon=":material/query_stats:", anchor=False)
st.caption("Bonus modules: 28-day weekday-mean night demand forecast, day-order halo check, and local dataset Q&A.")

# Bonus 1: 4-week demand forecast
post_night = df_all[df_all["since_launch"] & (df_all["period"] == "night")]
daily_actual = (
    post_night.groupby(post_night["ts"].dt.normalize())
    .size()
    .rename("actual")
    .reset_index()
    .rename(columns={"ts": "date"})
)
fc_base = load_forecast().copy()

col_fc, col_halo = st.columns([1.45, 0.95], gap="medium")

with col_fc.card(
    "4-week night demand forecast",
    icon=":material/timeline:",
    caption="Weekday-mean model trained on last 28 days (backtest MAPE: 3.70%)",
) as fc_card:
    growth_pct = fc_card.header_extras.slider(
        "Growth assumption (%)",
        min_value=-20,
        max_value=40,
        value=0,
        step=5,
        label_visibility="collapsed",
        key="fc_growth_pct",
    )
    fc_adj = fc_base.copy()
    fc_adj["forecast_adj"] = (fc_adj["forecast"] * (1 + growth_pct / 100.0)).round(0)

    combined = pd.concat(
        [
            daily_actual.assign(forecast=pd.NA),
            fc_adj[["date", "forecast_adj"]]
            .rename(columns={"forecast_adj": "forecast"})
            .assign(actual=pd.NA),
        ],
        ignore_index=True,
    )
    combined["date_str"] = combined["date"].dt.strftime("%Y-%m-%d")

    st.echarts_chart(
        {
            "legend": {"top": 0},
            "tooltip": {"trigger": "axis"},
            "grid": {"left": 50, "right": 18, "top": 36, "bottom": 56},
            "dataset": {"source": combined[["date_str", "actual", "forecast"]]},
            "xAxis": {"type": "category", "boundaryGap": False},
            "yAxis": {"type": "value", "min": 350},
            "dataZoom": [{"type": "inside"}, {"type": "slider", "height": 18, "bottom": 8}],
            "series": [
                {
                    "type": "line",
                    "name": "Actual daily night orders",
                    "encode": {"x": "date_str", "y": "actual"},
                    "showSymbol": False,
                    "lineStyle": {"width": 2.2},
                },
                {
                    "type": "line",
                    "name": f"Forecast ({growth_pct:+d}%)",
                    "encode": {"x": "date_str", "y": "forecast"},
                    "showSymbol": False,
                    "lineStyle": {"width": 2.2, "type": "dashed"},
                },
            ],
        },
        height=270,
        alt="Daily night order actuals and 4-week weekday-mean forecast",
    )
    st.caption(
        f"Projected 4-week total (23 Nov – 20 Dec 2026): **{fc_adj['forecast_adj'].sum():,.0f} orders** "
        f"(~**{fc_adj['forecast_adj'].sum()/4:,.0f}/week**, baseline 14,280)."
    )

with col_halo.card(
    "Day-order halo check",
    icon=":material/wb_sunny:",
    caption="Avg day orders / user / week before vs after launch",
):
    # Values reconciled with experiment_output.txt
    halo_df = pd.DataFrame(
        {
            "segment": ["Non-night users", "Night users"],
            "pre_launch": [0.4249, 0.4317],
            "post_launch": [0.4297, 0.4299],
        }
    )
    st.echarts_chart(
        {
            "legend": {"top": 0},
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "grid": {"left": 48, "right": 16, "top": 36, "bottom": 30},
            "dataset": {"source": halo_df},
            "xAxis": {"type": "category"},
            "yAxis": {"type": "value", "min": 0.40, "max": 0.45},
            "series": [
                {
                    "type": "bar",
                    "name": "Pre-launch (8 wks)",
                    "encode": {"x": "segment", "y": "pre_launch"},
                    "label": {"show": True, "position": "top", "formatter": "%.4f"},
                },
                {
                    "type": "bar",
                    "name": "Post-launch (8 wks)",
                    "encode": {"x": "segment", "y": "post_launch"},
                    "label": {"show": True, "position": "top", "formatter": "%.4f"},
                },
            ],
        },
        height=270,
        alt="Day orders per user per week before and after launch for night versus non-night users",
    )
    st.caption(
        "No measurable halo: night users placed **0.430** day orders/week post-launch vs **0.432** pre-launch."
    )

# Bonus 3: Interactive Ask the Data Chat
st.subheader("Ask the data", icon=":material/chat:", anchor=False)
st.caption("Local DuckDB/Pandas assistant over the cleaned dataset — zero API key required.")

SUGGESTIONS = [
    "Which city loses the most per night order?",
    "What is the net GMV by city?",
    "Summarize the free-delivery experiment lift",
    "What is the breakeven orders per store-night?",
    "Compare night vs day refund rate",
    "Show the 4-week night demand forecast",
]

picked_pill = st.pills(
    "Suggested questions",
    SUGGESTIONS,
    selection_mode="single",
    key="qa_suggested_pill",
    label_visibility="collapsed",
)

if "qa_history" not in st.session_state:
    st.session_state["qa_history"] = []

chat_prompt = st.chat_input(placeholder="Ask about night margin, cities, experiment lift, refunds, forecast, or current filters…")

# Handle pill click or typed prompt (avoid duplicating same pill rerun)
active_prompt = chat_prompt
if not active_prompt and picked_pill:
    last_pill = st.session_state.get("qa_last_pill")
    if picked_pill != last_pill:
        active_prompt = picked_pill
        st.session_state["qa_last_pill"] = picked_pill

if active_prompt:
    reply_text, reply_df = answer_data_question(active_prompt, df_all, df_filtered, margin_col)
    st.session_state["qa_history"].append(
        {"role": "user", "text": active_prompt, "table": None}
    )
    st.session_state["qa_history"].append(
        {"role": "assistant", "text": reply_text, "table": reply_df}
    )

with st.container(border=True):
    if not st.session_state["qa_history"]:
        st.caption("Pick a suggested question above or type your own below.")
    for idx, msg in enumerate(st.session_state["qa_history"]):
        with st.chat_message(msg["role"]):
            st.markdown(msg["text"])
            if msg["table"] is not None:
                st.dataframe(
                    msg["table"],
                    hide_index=True,
                    alt=f"Data table for answer {idx}",
                )

    if st.session_state["qa_history"]:
        if st.button("Clear chat", icon=":material/delete:", type="tertiary", key="qa_clear"):
            st.session_state["qa_history"] = []
            st.session_state["qa_last_pill"] = None
            st.rerun()
