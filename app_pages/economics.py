"""Unit economics (M2) — Margin waterfall, hour-band × city heatmap, store-night breakeven, and interactive simulator."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from data_loader import (
    CITIES,
    HOUR_BANDS,
    apply_global_filters,
    load_margin_band_city,
    load_orders,
    load_store_nights,
)

since_launch: bool = st.session_state.get("f_since_launch", True)
include_refunds: bool = st.session_state.get("f_include_refunds", False)
cities: list[str] = st.session_state.get("f_cities", [])
bands: list[str] = st.session_state.get("f_bands", [])
weeks: list = st.session_state.get("f_weeks", [])
groups: list[str] = st.session_state.get("f_groups", [])

df_all = load_orders()
sn = load_store_nights()
df = apply_global_filters(df_all, since_launch, cities, bands, weeks, groups)

st.title("Unit economics & simulator", icon=":material/account_balance_wallet:", anchor=False)
st.caption(
    "Build-up from GMV → gross margin (22%) → delivery fee → rider → packaging → night store cost"
    + (" → refund" if include_refunds else "")
)

# Baseline post-launch night/day economics for breakeven metrics
post_all = df_all[df_all["since_launch"]]
night_all = post_all[post_all["period"] == "night"]
base_var_cm = float(night_all["var_margin"].mean())
base_store_nights = len(sn)
base_orders_per_sn = len(night_all) / base_store_nights
base_be_orders = 2300.0 / base_var_cm
base_night_loss = float(night_all["margin"].sum())

with st.grid(4, gap="medium"):
    st.metric(
        "Night variable CM / order",
        f"₹{base_var_cm:,.2f}",
        "Before ₹2,300 store-night",
        delta_color="off",
        border=True,
        height="stretch",
        help="Every night order generates positive variable margin before fixed dark-store opening cost.",
    )
    st.metric(
        "Store cost / night order",
        f"₹{sn['cost'].sum() / len(night_all):,.2f}",
        f"{base_orders_per_sn:.1f} orders / store-night",
        delta_color="off",
        border=True,
        height="stretch",
        help="₹2,300 fixed store-night cost spread over actual average orders per night-enabled store.",
    )
    st.metric(
        "Breakeven orders / store-night",
        f"{base_be_orders:.1f}",
        f"Gap: −{base_be_orders - base_orders_per_sn:.1f} orders/night",
        delta_color="off",
        border=True,
        height="stretch",
        help="Orders needed per store-night for variable margin to cover the ₹2,300 fixed night cost.",
    )
    st.metric(
        "8-week total night P&L",
        f"−₹{abs(base_night_loss) / 1e5:,.2f}L",
        f"{len(night_all):,} night orders",
        delta_color="off",
        border=True,
        height="stretch",
        help="Total night contribution margin (cost-sheet definition) across all 4 cities since 28 Sep 2026.",
    )

# Section 1: Waterfall + Heatmap
col_w, col_h = st.columns([1.05, 1.05], gap="medium")

with col_w.card(
    "Margin waterfall (per order)",
    icon=":material/waterfall_chart:",
    caption="How ₹475 of night GMV turns into a ₹21.52 loss",
) as wf_card:
    wf_city = wf_card.header_extras.selectbox(
        "Waterfall city",
        ["All cities", *CITIES],
        index=0,
        label_visibility="collapsed",
        key="econ_wf_city",
    )
    wf_scope = post_all if wf_city == "All cities" else post_all[post_all["city"] == wf_city]
    wf_night = wf_scope[wf_scope["period"] == "night"]

    gm_after_disc = float((0.22 * (wf_night["gmv"] - wf_night["discount"])).mean())
    del_fee = float(wf_night["delivery_fee"].mean())
    rider = float(-wf_night["rider_cost"].mean())
    pkg = float(-wf_night["packaging"].mean())
    store = float(-wf_night["store_cost"].mean())
    ref = float(-wf_night["refund"].mean()) if include_refunds else 0.0

    steps = [
        ("Goods GM (22%)", gm_after_disc),
        ("Delivery fee", del_fee),
        ("Rider cost", rider),
        ("Packaging", pkg),
        ("Store cost", store),
    ]
    if include_refunds:
        steps.append(("Refunds", ref))

    running = 0.0
    wf_rows = []
    for label, val in steps:
        if val >= 0:
            base = running
            height = val
        else:
            base = running + val
            height = -val
        running += val
        wf_rows.append(
            {
                "step": label,
                "base": round(min(base, base + height), 2),
                "delta": round(abs(val), 2),
                "signed": round(val, 2),
                "is_neg": val < 0,
            }
        )
    # Final total bar from 0
    wf_rows.append(
        {
            "step": "Net CM",
            "base": round(min(0.0, running), 2),
            "delta": round(abs(running), 2),
            "signed": round(running, 2),
            "is_neg": running < 0,
        }
    )

    # Split positive/negative/total series so ECharts colors clearly without JS callbacks
    wf_df = pd.DataFrame(
        {
            "step": [r["step"] for r in wf_rows],
            "base": [r["base"] for r in wf_rows],
            "pos": [r["delta"] if (not r["is_neg"] and r["step"] != "Net CM") else 0 for r in wf_rows],
            "neg": [r["delta"] if (r["is_neg"] and r["step"] != "Net CM") else 0 for r in wf_rows],
            "total": [r["delta"] if r["step"] == "Net CM" else 0 for r in wf_rows],
            "signed": [r["signed"] for r in wf_rows],
        }
    )
    st.echarts_chart(
        {
            "legend": {"top": 0, "data": ["Gain", "Cost", "Net CM"]},
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "grid": {"left": 52, "right": 16, "top": 36, "bottom": 36},
            "dataset": {"source": wf_df},
            "xAxis": {"type": "category"},
            "yAxis": {"type": "value"},
            "series": [
                {
                    "type": "bar",
                    "name": "base",
                    "stack": "wf",
                    "silent": True,
                    "itemStyle": {"color": "transparent"},
                    "tooltip": {"show": False},
                    "encode": {"x": "step", "y": "base"},
                },
                {
                    "type": "bar",
                    "name": "Gain",
                    "stack": "wf",
                    "itemStyle": {"color": "#16A34A"},
                    "encode": {"x": "step", "y": "pos", "tooltip": ["signed"]},
                },
                {
                    "type": "bar",
                    "name": "Cost",
                    "stack": "wf",
                    "itemStyle": {"color": "#DC2626"},
                    "encode": {"x": "step", "y": "neg", "tooltip": ["signed"]},
                },
                {
                    "type": "bar",
                    "name": "Net CM",
                    "stack": "wf",
                    "itemStyle": {"color": "#5B5BD6"},
                    "encode": {"x": "step", "y": "total", "tooltip": ["signed"]},
                },
            ],
        },
        height=310,
        alt=f"Night order contribution margin waterfall for {wf_city}",
    )

with col_h.card(
    "CM / order by hour band × city",
    icon=":material/grid_view:",
    caption="00–04 is the only unprofitable hour band in every city",
):
    heat_df = load_margin_band_city()
    heat_long = heat_df.melt(id_vars="band", var_name="city", value_name="cm")
    heat_points = [
        [CITIES.index(row["city"]), HOUR_BANDS.index(row["band"]), round(float(row["cm"]), 2)]
        for _, row in heat_long.iterrows()
    ]
    st.echarts_chart(
        {
            "tooltip": {"position": "top", "valueFormatter": "₹%.2f"},
            "grid": {"left": 56, "right": 20, "top": 12, "bottom": 68},
            "xAxis": {"type": "category", "data": CITIES, "splitArea": {"show": True}},
            "yAxis": {"type": "category", "data": HOUR_BANDS, "inverse": True, "splitArea": {"show": True}},
            "visualMap": {
                "min": -55,
                "max": 105,
                "calculable": True,
                "orient": "horizontal",
                "left": "center",
                "bottom": 4,
                "inRange": {"color": ["#DC2626", "#FCA5A5", "#F8FAFC", "#86EFAC", "#16A34A"]},
            },
            "series": [
                {
                    "type": "heatmap",
                    "data": heat_points,
                    "label": {"show": True, "formatter": "₹{@[2]}"},
                }
            ],
        },
        height=310,
        alt="Contribution margin per order heatmap across hour bands and cities",
    )

# Section 2: Store-night utilization vs breakeven
city_sn = (
    night_all.groupby("city", observed=True)
    .agg(
        night_orders=("order_id", "size"),
        var_cm=("var_margin", "mean"),
        night_cm=("margin", "mean"),
        aov=("gmv", "mean"),
        rider_cost=("rider_cost", "mean"),
        net_revenue=("net_revenue", "mean"),
    )
    .reset_index()
)
city_sn_counts = sn.groupby("city").size().rename("store_nights").reset_index()
city_sn = city_sn.merge(city_sn_counts, on="city")
city_sn["orders_per_sn"] = (city_sn["night_orders"] / city_sn["store_nights"]).round(2)
city_sn["breakeven_per_sn"] = (2300.0 / city_sn["var_cm"]).round(2)
city_sn["gap_to_be"] = (city_sn["orders_per_sn"] - city_sn["breakeven_per_sn"]).round(2)

with st.card(
    "Orders per store-night vs breakeven",
    icon=":material/speed:",
    caption="Bengaluru and Mumbai are close to breakeven; Gurugram and Hyderabad are ~20 orders/night short",
):
    st.echarts_chart(
        {
            "legend": {"top": 0},
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "grid": {"left": 50, "right": 20, "top": 36, "bottom": 32},
            "dataset": {"source": city_sn[["city", "orders_per_sn", "breakeven_per_sn"]].sort_values("orders_per_sn", ascending=False)},
            "xAxis": {"type": "category"},
            "yAxis": {"type": "value", "name": "Orders / store-night"},
            "series": [
                {
                    "type": "bar",
                    "name": "Actual orders / store-night",
                    "encode": {"x": "city", "y": "orders_per_sn"},
                    "label": {"show": True, "position": "top"},
                },
                {
                    "type": "bar",
                    "name": "Breakeven required",
                    "encode": {"x": "city", "y": "breakeven_per_sn"},
                    "label": {"show": True, "position": "top"},
                },
            ],
        },
        height=270,
        alt="Actual orders per store-night versus breakeven threshold by city",
    )

# Section 3: Interactive What-If Simulator
st.subheader("Interactive what-if simulator", icon=":material/tune:", anchor=False)
st.caption("Test pricing, rider cost, AOV, store cost, and volume levers to see when night delivery turns profitable.")

with st.container(border=True):
    s_cols = st.columns(5, gap="medium")
    sim_fee = s_cols[0].slider("Delivery fee (₹)", 0, 60, 25, 5, key="sim_fee")
    sim_rider = s_cols[1].slider("Rider cost / order (₹)", 30, 75, 58, 1, key="sim_rider")
    sim_aov_pct = s_cols[2].slider("AOV change (%)", -10, 40, 0, 5, key="sim_aov")
    sim_store_cost = s_cols[3].slider("Store cost / night (₹)", 1000, 3500, 2300, 100, key="sim_store")
    sim_vol_mult = s_cols[4].slider("Order volume (×)", 0.5, 2.5, 1.0, 0.1, key="sim_vol")

    base_gmv = float(night_all["gmv"].mean())
    base_disc = float(night_all["discount"].mean())
    sim_gmv = base_gmv * (1 + sim_aov_pct / 100.0)
    sim_net_rev = 0.22 * (sim_gmv - base_disc) + sim_fee
    sim_var_cm = sim_net_rev - sim_rider - 7.0 - (float(night_all["refund"].mean()) if include_refunds else 0.0)
    sim_orders = len(night_all) * sim_vol_mult
    sim_orders_per_sn = sim_orders / base_store_nights
    sim_store_per_ord = sim_store_cost / sim_orders_per_sn
    sim_cm = sim_var_cm - sim_store_per_ord
    sim_pnl = sim_cm * sim_orders
    sim_be = sim_store_cost / sim_var_cm if sim_var_cm > 0 else float("inf")

    r_cols = st.columns(4, gap="medium")
    r_cols[0].metric(
        "Simulated CM / order",
        f"₹{sim_cm:,.2f}",
        f"{sim_cm - float(night_all['margin'].mean()):+,.2f} vs actual",
        delta_color="normal",
        border=True,
    )
    r_cols[1].metric(
        "Simulated 8-wk P&L",
        f"₹{sim_pnl / 1e5:,.2f}L",
        "Profitable" if sim_pnl >= 0 else "Loss-making",
        delta_color="off",
        border=True,
    )
    r_cols[2].metric(
        "Simulated variable CM",
        f"₹{sim_var_cm:,.2f}",
        f"Store cost ₹{sim_store_per_ord:,.2f}/ord",
        delta_color="off",
        border=True,
    )
    r_cols[3].metric(
        "Required breakeven",
        f"{sim_be:.1f} / sn" if sim_var_cm > 0 else "Never",
        f"Simulated {sim_orders_per_sn:.1f} / sn",
        delta_color="off",
        border=True,
    )

    # Sensitivity curve: CM/order across orders per store-night
    vols = list(range(15, 85, 5))
    curve_df = pd.DataFrame(
        {
            "orders_per_sn": vols,
            "simulated_cm": [round(sim_var_cm - sim_store_cost / v, 2) for v in vols],
            "baseline_cm": [round(base_var_cm - 2300.0 / v, 2) for v in vols],
        }
    )
    st.echarts_chart(
        {
            "legend": {"top": 0},
            "tooltip": {"trigger": "axis", "valueFormatter": "₹%.2f"},
            "grid": {"left": 54, "right": 20, "top": 34, "bottom": 36},
            "dataset": {"source": curve_df},
            "xAxis": {"type": "category", "name": "Orders / store-night", "nameLocation": "middle", "nameGap": 22},
            "yAxis": {"type": "value", "name": "CM / order (₹)"},
            "series": [
                {
                    "type": "line",
                    "name": "Simulated levers",
                    "encode": {"x": "orders_per_sn", "y": "simulated_cm"},
                    "smooth": True,
                    "lineStyle": {"width": 3},
                    "markLine": {
                        "silent": True,
                        "symbol": "none",
                        "data": [{"yAxis": 0, "name": "Breakeven"}],
                        "lineStyle": {"type": "dashed"},
                    },
                },
                {
                    "type": "line",
                    "name": "Current baseline",
                    "encode": {"x": "orders_per_sn", "y": "baseline_cm"},
                    "smooth": True,
                    "lineStyle": {"type": "dashed", "width": 2},
                },
            ],
        },
        height=240,
        alt="Simulated contribution margin per order across store-night order volume",
    )
