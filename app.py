"""Zippto Night Owl — interactive analytics dashboard entrypoint."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from data_loader import (
    CITIES,
    EXPERIMENT_GROUPS,
    HOUR_BANDS,
    load_orders,
)

st.set_page_config(
    page_icon=":material/dark_mode:",
    layout="wide",
)

# Register multipage navigation with descriptive per-page tab titles
overview_page = st.Page(
    "app_pages/overview.py",
    title="Overview",
    icon=":material/dashboard:",
    default=True,
)
economics_page = st.Page(
    "app_pages/economics.py",
    title="Unit economics",
    icon=":material/account_balance_wallet:",
)
experiment_page = st.Page(
    "app_pages/experiment.py",
    title="Experiment",
    icon=":material/science:",
)
forecast_page = st.Page(
    "app_pages/forecast_and_qa.py",
    title="Forecast & Q&A",
    icon=":material/query_stats:",
)
audit_page = st.Page(
    "app_pages/brief_and_audit.py",
    title="Brief & audit",
    icon=":material/fact_check:",
)

pg = st.navigation(
    {
        "Analysis": [overview_page, economics_page, experiment_page],
        "Planning & governance": [forecast_page, audit_page],
    }
)

# Pre-load week options once for the sidebar
_orders_meta = load_orders()
ALL_WEEKS_ALL = sorted(_orders_meta["week"].unique())
ALL_WEEKS_POST = sorted(_orders_meta.loc[_orders_meta["since_launch"], "week"].unique())


def _reset_filters() -> None:
    st.session_state["f_since_launch"] = True
    st.session_state["f_cities"] = []
    st.session_state["f_bands"] = []
    st.session_state["f_weeks"] = []
    st.session_state["f_groups"] = []
    st.session_state["f_include_refunds"] = False


# Global sidebar filters shared across every page
with st.sidebar:
    st.markdown("### Zippto Night Owl")
    st.caption("Midnight–4 AM grocery economics across 4 cities")

    st.toggle(
        "Since launch only (28 Sep)",
        value=True,
        key="f_since_launch",
        help="Show orders placed on or after 28 Sep 2026, 00:00 IST (8-week Night Owl period).",
    )
    st.toggle(
        "Deduct refunds from margin",
        value=False,
        key="f_include_refunds",
        help="Off = cost-sheet CM (matches Q6/Q7 answer key: −₹21.52/night order). On = refund-adjusted CM (−₹34.44).",
    )

    st.pills(
        "City",
        CITIES,
        selection_mode="multi",
        key="f_cities",
        help="Leave empty for all 4 cities.",
    )
    st.pills(
        "Hour band (IST)",
        HOUR_BANDS,
        selection_mode="multi",
        key="f_bands",
        help="00-04 is night; all other bands are day.",
    )
    st.pills(
        "Experiment group",
        EXPERIMENT_GROUPS,
        selection_mode="multi",
        key="f_groups",
        help="Randomised free-delivery test vs control.",
    )

    week_options = ALL_WEEKS_POST if st.session_state.get("f_since_launch", True) else ALL_WEEKS_ALL
    # Keep previously selected weeks valid when toggling since_launch
    current_weeks = st.session_state.get("f_weeks", [])
    if current_weeks:
        st.session_state["f_weeks"] = [w for w in current_weeks if w in week_options]

    st.multiselect(
        "Week starting",
        week_options,
        key="f_weeks",
        placeholder="All weeks",
        help="Filter to one or more weeks (Mon–Sun).",
    )

    st.button(
        "Reset filters",
        icon=":material/restart_alt:",
        type="secondary",
        width="stretch",
        on_click=_reset_filters,
    )

    st.caption(
        ":material/info: All timestamps unified to IST. Night store cost (₹2,300/store-night) "
        "reconciles 100% with `store_nights.csv`."
    )
    st.subheader("Experiment: weekly lift in night orders (%), all users")
    st.line_chart(pd.read_csv("data/weekly_lift.csv").set_index("week")["lift_pct"])
    st.subheader("Margin per order (₹) by hour band and city, since launch")
    st.dataframe(pd.read_csv("data/margin_band_city.csv").set_index("band"))
    st.subheader("4-week night order forecast")
    st.line_chart(pd.read_csv("data/forecast.csv").set_index("date"))

pg.run()
