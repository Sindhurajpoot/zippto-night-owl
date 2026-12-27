"""Overview & KPIs — Executive verdict, trend explorer, and City → Store → Orders drill-down."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from data_loader import (
    apply_global_filters,
    compute_repeat_rate,
    get_active_margin_col,
    load_orders,
    summarize_group,
)

# Read global filter state from sidebar
since_launch: bool = st.session_state.get("f_since_launch", True)
include_refunds: bool = st.session_state.get("f_include_refunds", False)
cities: list[str] = st.session_state.get("f_cities", [])
bands: list[str] = st.session_state.get("f_bands", [])
weeks: list = st.session_state.get("f_weeks", [])
groups: list[str] = st.session_state.get("f_groups", [])

margin_col = get_active_margin_col(include_refunds)
margin_label = "Refund-adj CM" if include_refunds else "Cost-sheet CM"

df_all = load_orders()
df = apply_global_filters(df_all, since_launch, cities, bands, weeks, groups)

# Header & verdict badge
with st.container(horizontal=True, vertical_alignment="center"):
    st.title("Zippto Night Owl", icon=":material/dark_mode:", anchor=False)
    st.badge(
        "Night verdict: unprofitable (−₹21.52 / order)",
        icon=":material/trending_down:",
        color="red",
    )

active_bits = [
    "Since launch (28 Sep)" if since_launch else "All 16 weeks",
    ", ".join(cities) if cities else "All 4 cities",
    ", ".join(bands) if bands else "All hours",
    f"{len(weeks)} week(s)" if weeks else "All weeks",
    ", ".join(groups) if groups else "All groups",
    margin_label,
]
st.caption(" · ".join(active_bits))

if df.empty:
    st.warning("No delivered orders match the current filters. Adjust or reset filters in the sidebar.", title="Empty selection")
    st.stop()

# Weekly sparkline series for KPI cards
wk_all = (
    df.groupby("week", observed=True)
    .agg(
        orders=("order_id", "size"),
        net_gmv=("net_gmv", "sum"),
        aov=("gmv", "mean"),
        margin=(margin_col, "mean"),
        on_time=("on_time_f", "mean"),
    )
    .sort_index()
)
wk_cust = df.groupby(["week", "customer_id"], observed=True).size()
wk_repeat = (wk_cust >= 2).groupby(level=0).mean().reindex(wk_all.index).fillna(0.0)

night_df = df[df["period"] == "night"]
day_df = df[df["period"] == "day"]
night_share = len(night_df) / len(df) if len(df) else 0.0
repeat_rate = compute_repeat_rate(df)
night_margin = float(night_df[margin_col].mean()) if not night_df.empty else None
day_margin = float(day_df[margin_col].mean()) if not day_df.empty else None

# KPI Row 1 (3 equal-width cards) + Row 2 (3 equal-width cards) using st.grid
with st.grid(3, gap="medium"):
    st.metric(
        "Delivered orders",
        f"{len(df):,}",
        f"{night_share:.1%} night orders",
        delta_color="off",
        border=True,
        height="stretch",
        chart_data=wk_all["orders"].tolist(),
        chart_type="area",
        help="Cleaned, delivered orders matching current filters (Q1 = 316,981 all 16 weeks; 173,726 since launch).",
    )
    st.metric(
        "Net GMV",
        f"₹{df['net_gmv'].sum() / 1e6:,.2f}M",
        f"Refund rate {df['refund'].sum() / df['gmv'].sum():.2%}",
        delta_color="off",
        border=True,
        height="stretch",
        chart_data=(wk_all["net_gmv"] / 1e6).round(3).tolist(),
        chart_type="area",
        help="Gross merchandise value minus rolled-up refunds.",
    )
    st.metric(
        "Average order value",
        f"₹{df['gmv'].mean():,.0f}",
        (
            f"Night ₹{night_df['gmv'].mean():,.0f} vs Day ₹{day_df['gmv'].mean():,.0f}"
            if not night_df.empty and not day_df.empty
            else "Single period selected"
        ),
        delta_color="off",
        border=True,
        height="stretch",
        chart_data=wk_all["aov"].round(1).tolist(),
        chart_type="line",
        help="Average GMV per delivered order before refunds.",
    )

with st.grid(3, gap="medium"):
    overall_cm = float(df[margin_col].mean())
    cm_delta = (
        f"Night ₹{night_margin:,.2f} | Day ₹{day_margin:,.2f}"
        if night_margin is not None and day_margin is not None
        else f"Total ₹{df[margin_col].sum()/1e6:,.2f}M"
    )
    st.metric(
        f"Margin / order ({'adj.' if include_refunds else 'sheet'})",
        f"₹{overall_cm:,.2f}",
        cm_delta,
        delta_color="normal" if (night_margin is None or overall_cm < 0) else "off",
        border=True,
        height="stretch",
        chart_data=wk_all["margin"].round(2).tolist(),
        chart_type="line",
        help="22% × (GMV − discount) + delivery fee − rider − packaging − night store cost (₹2,300/store-night). Toggle refund deduction in sidebar.",
    )
    st.metric(
        "Repeat rate",
        f"{repeat_rate:.1%}",
        f"{df['customer_id'].nunique():,} unique customers",
        delta_color="off",
        border=True,
        height="stretch",
        chart_data=(wk_repeat * 100).round(1).tolist(),
        chart_type="line",
        help="Share of customers in the current filter with 2 or more delivered orders. Q8 (night since launch) = 85.72%.",
    )
    st.metric(
        "On-time delivery",
        f"{df['on_time_f'].mean():.1%}",
        (
            f"Night {night_df['on_time_f'].mean():.1%} vs Day {day_df['on_time_f'].mean():.1%}"
            if not night_df.empty and not day_df.empty
            else "Single period selected"
        ),
        delta_color="off",
        border=True,
        height="stretch",
        chart_data=(wk_all["on_time"] * 100).round(1).tolist(),
        chart_type="line",
        help="Share of orders delivered within promised minutes.",
    )

st.caption(
    f"{margin_label} formula: `0.22 × (GMV − discount) + delivery_fee − rider_cost − packaging − store_cost`"
    + (" `− refund`." if include_refunds else " (refunds excluded per cost-sheet definition).")
)

# Interactive trend card with header controls
METRIC_OPTIONS = {
    "Margin / order (₹)": "margin_per_order",
    "Orders": "orders",
    "Net GMV (₹)": "net_gmv",
    "AOV (₹)": "aov",
    "On-time %": "on_time",
    "Repeat rate %": "repeat_rate",
}

wk_period = (
    df.groupby(["week", "period"], observed=True)
    .agg(
        orders=("order_id", "size"),
        net_gmv=("net_gmv", "sum"),
        aov=("gmv", "mean"),
        margin_per_order=(margin_col, "mean"),
        on_time=("on_time_f", "mean"),
    )
    .reset_index()
)
wk_p_cust = df.groupby(["week", "period", "customer_id"], observed=True).size()
wk_p_rep = (wk_p_cust >= 2).groupby(level=[0, 1]).mean().reset_index(name="repeat_rate")
wk_period = wk_period.merge(wk_p_rep, on=["week", "period"], how="left")
wk_period["week_str"] = wk_period["week"].astype(str)

with st.card(
    "Weekly trend: night vs day",
    icon=":material/trending_up:",
    caption="Compare weekly trajectories with zoom slider or switch to tabular view",
) as trend_card:
    sel_label = trend_card.header_extras.selectbox(
        "Trend metric",
        list(METRIC_OPTIONS.keys()),
        index=0,
        label_visibility="collapsed",
        key="ov_trend_metric",
    )
    view_mode = trend_card.header_extras.segmented_control(
        "Display mode",
        ["Chart", "Table"],
        default="Chart",
        required=True,
        label_visibility="collapsed",
        key="ov_trend_mode",
    )
    m_key = METRIC_OPTIONS[sel_label]
    wide = (
        wk_period.pivot(index="week_str", columns="period", values=m_key)
        .sort_index()
        .reset_index()
    )
    if m_key in ("on_time", "repeat_rate"):
        for col in [c for c in wide.columns if c != "week_str"]:
            wide[col] = (wide[col] * 100).round(2)
    else:
        for col in [c for c in wide.columns if c != "week_str"]:
            wide[col] = wide[col].round(2)

    if view_mode == "Chart":
        series = []
        for p_col in [c for c in ["night", "day"] if c in wide.columns]:
            series.append(
                {
                    "type": "line",
                    "name": "Night (00–04)" if p_col == "night" else "Day (04–24)",
                    "encode": {"x": "week_str", "y": p_col},
                    "smooth": True,
                    "symbolSize": 6,
                    "lineStyle": {"width": 2.5},
                    "markLine": (
                        {
                            "silent": True,
                            "symbol": "none",
                            "data": [{"yAxis": 0, "name": "Breakeven"}],
                            "lineStyle": {"type": "dashed"},
                        }
                        if m_key == "margin_per_order"
                        else None
                    ),
                }
            )
        # Clean None markLine entries
        for s in series:
            if s.get("markLine") is None:
                s.pop("markLine", None)

        val_fmt = "%,.0f"
        if m_key == "margin_per_order":
            val_fmt = "₹%.2f"
        elif m_key in ("aov", "net_gmv"):
            val_fmt = "₹%,.0f"
        elif m_key in ("on_time", "repeat_rate"):
            val_fmt = "%.1f%%"

        st.echarts_chart(
            {
                "legend": {"top": 0},
                "tooltip": {"trigger": "axis", "valueFormatter": val_fmt},
                "grid": {"left": 56, "right": 20, "top": 36, "bottom": 60},
                "dataset": {"source": wide},
                "xAxis": {"type": "category", "boundaryGap": False},
                "yAxis": {"type": "value", "scale": m_key in ("aov", "on_time", "repeat_rate")},
                "dataZoom": [{"type": "inside"}, {"type": "slider", "height": 18, "bottom": 8}],
                "series": series,
            },
            height=330,
            alt=f"Weekly {sel_label} comparing night and day orders",
        )
    else:
        st.dataframe(
            wide.rename(columns={"week_str": "Week starting", "night": "Night", "day": "Day"}),
            hide_index=True,
            alt=f"Weekly {sel_label} table by period",
        )

# Drill-down section: City -> Store -> Orders
st.subheader("Drill down: city → store → orders", icon=":material/location_city:", anchor=False)

city_summary = summarize_group(df, "city", margin_col).sort_values("net_gmv", ascending=False)

col_left, col_right = st.columns([1.05, 1.35], gap="medium")

with col_left.card(
    "City comparison (night vs day CM)",
    icon=":material/bar_chart:",
    caption="Click a city in the table to drill into its stores",
):
    city_period_cm = (
        df.groupby(["city", "period"], observed=True)[margin_col]
        .mean()
        .unstack()
        .round(2)
        .reset_index()
    )
    bar_series = []
    for p_col in [c for c in ["night", "day"] if c in city_period_cm.columns]:
        bar_series.append(
            {
                "type": "bar",
                "name": "Night (00–04)" if p_col == "night" else "Day (04–24)",
                "encode": {"x": "city", "y": p_col},
                "label": {"show": True, "position": "top", "formatter": "₹%.0f"},
            }
        )
    st.echarts_chart(
        {
            "legend": {"top": 0},
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}, "valueFormatter": "₹%.2f"},
            "grid": {"left": 50, "right": 16, "top": 36, "bottom": 32},
            "dataset": {"source": city_period_cm},
            "xAxis": {"type": "category"},
            "yAxis": {"type": "value"},
            "series": bar_series,
        },
        height=280,
        alt="Contribution margin per order by city for night versus day",
    )

with col_right.card(
    "City scoreboard",
    icon=":material/table_chart:",
    caption="Select a row below to inspect that city's stores",
):
    city_event = st.dataframe(
        city_summary[
            ["city", "orders", "net_gmv", "aov", "margin_per_order", "total_margin", "on_time", "repeat_rate", "refund_rate"]
        ],
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key="ov_city_table",
        height=280,
        column_config={
            "city": st.column_config.TextColumn("City", pinned=True),
            "orders": st.column_config.NumberColumn("Orders", format="%d"),
            "net_gmv": st.column_config.NumberColumn("Net GMV", format="₹%.0f"),
            "aov": st.column_config.NumberColumn("AOV", format="₹%.0f"),
            "margin_per_order": st.column_config.NumberColumn("CM / order", format="₹%.2f"),
            "total_margin": st.column_config.NumberColumn("Total CM", format="₹%.0f"),
            "on_time": st.column_config.NumberColumn("On-time", format="percent"),
            "repeat_rate": st.column_config.NumberColumn("Repeat", format="percent"),
            "refund_rate": st.column_config.NumberColumn("Refunds", format="percent"),
        },
        alt="City scoreboard with orders, GMV, AOV, margin, on-time, repeat, and refund rate",
    )

selected_city_rows = city_event.selection.rows if city_event and city_event.selection else []
default_city = (
    city_summary.iloc[selected_city_rows[0]]["city"]
    if selected_city_rows
    else city_summary.iloc[0]["city"]
)
city_df = df[df["city"] == default_city]
store_summary = summarize_group(city_df, "store_id", margin_col).sort_values("margin_per_order")

with st.card(
    f"Store breakdown — {default_city}",
    icon=":material/storefront:",
    caption="Select a store row to inspect individual delivered orders",
) as store_card:
    store_picker_city = store_card.header_extras.selectbox(
        "City for store breakdown",
        sorted(df["city"].unique()),
        index=sorted(df["city"].unique()).index(default_city),
        label_visibility="collapsed",
        key="ov_store_city_override",
    )
    if store_picker_city != default_city:
        default_city = store_picker_city
        city_df = df[df["city"] == default_city]
        store_summary = summarize_group(city_df, "store_id", margin_col).sort_values("margin_per_order")

    store_event = st.dataframe(
        store_summary[
            ["store_id", "orders", "net_gmv", "aov", "margin_per_order", "total_margin", "store_cost", "on_time", "repeat_rate", "refund_rate"]
        ],
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key="ov_store_table",
        column_config={
            "store_id": st.column_config.TextColumn("Store", pinned=True),
            "orders": st.column_config.NumberColumn("Orders", format="%d"),
            "net_gmv": st.column_config.NumberColumn("Net GMV", format="₹%.0f"),
            "aov": st.column_config.NumberColumn("AOV", format="₹%.0f"),
            "margin_per_order": st.column_config.NumberColumn("CM / order", format="₹%.2f"),
            "total_margin": st.column_config.NumberColumn("Total CM", format="₹%.0f"),
            "store_cost": st.column_config.NumberColumn("Store cost/ord", format="₹%.2f"),
            "on_time": st.column_config.NumberColumn("On-time", format="percent"),
            "repeat_rate": st.column_config.NumberColumn("Repeat", format="percent"),
            "refund_rate": st.column_config.NumberColumn("Refunds", format="percent"),
        },
        alt=f"Store performance breakdown for {default_city}",
    )

sel_store_rows = store_event.selection.rows if store_event and store_event.selection else []
selected_store = (
    store_summary.iloc[sel_store_rows[0]]["store_id"]
    if sel_store_rows
    else store_summary.iloc[0]["store_id"]
)
store_orders = (
    city_df[city_df["store_id"] == selected_store]
    .sort_values("ts", ascending=False)
    .head(500)
)

with st.card(
    f"Recent orders — {selected_store}",
    icon=":material/receipt_long:",
    caption=f"Showing latest {len(store_orders):,} delivered orders matching filters",
) as ord_card:
    ord_card.header_extras.download_button(
        "CSV",
        data=store_orders.to_csv(index=False).encode("utf-8"),
        file_name=f"zippto_{selected_store}_orders.csv",
        mime="text/csv",
        icon=":material/download:",
        type="tertiary",
    )
    st.dataframe(
        store_orders[
            [
                "order_id",
                "ts",
                "period",
                "band",
                "experiment_group",
                "gmv",
                "discount",
                "refund",
                "delivery_fee",
                "rider_cost",
                "store_cost",
                margin_col,
                "on_time",
            ]
        ],
        hide_index=True,
        height=300,
        column_config={
            "order_id": st.column_config.TextColumn("Order ID", pinned=True),
            "ts": st.column_config.DatetimeColumn("Timestamp (IST)", format="MMM DD, HH:mm"),
            "period": st.column_config.TextColumn("Period"),
            "band": st.column_config.TextColumn("Band"),
            "experiment_group": st.column_config.TextColumn("Group"),
            "gmv": st.column_config.NumberColumn("GMV", format="₹%.0f"),
            "discount": st.column_config.NumberColumn("Discount", format="₹%.0f"),
            "refund": st.column_config.NumberColumn("Refund", format="₹%.0f"),
            "delivery_fee": st.column_config.NumberColumn("Del. fee", format="₹%.0f"),
            "rider_cost": st.column_config.NumberColumn("Rider", format="₹%.0f"),
            "store_cost": st.column_config.NumberColumn("Store cost", format="₹%.2f"),
            margin_col: st.column_config.NumberColumn("CM", format="₹%.2f"),
            "on_time": st.column_config.CheckboxColumn("On-time"),
        },
        alt=f"Latest delivered orders for store {selected_store}",
    )
