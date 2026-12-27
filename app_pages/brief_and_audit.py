"""Brief & audit — 12 business questions (M3), data quality (M1), CFO memo (M6), and AI judgment (M7)."""

from __future__ import annotations

import streamlit as st

from data_loader import (
    get_12_questions_table,
    get_city_spelling_table,
    get_data_quality_table,
)

st.title("Brief, CFO memo & audit", icon=":material/fact_check:", anchor=False)
st.caption("Complete submission artifacts: 12 verified questions (M3), data quality log (M1), CFO memo (M6), and AI judgment (M7).")

section = st.segmented_control(
    "Section",
    ["12 questions (M3)", "Data quality (M1)", "CFO memo (M6)", "AI judgment (M7)"],
    default="12 questions (M3)",
    required=True,
    label_visibility="collapsed",
    key="audit_section",
)

if section == "12 questions (M3)":
    q_df = get_12_questions_table()
    with st.card(
        "The 12 business questions & SQL",
        icon=":material/quiz:",
        caption="All answers verified against sql/questions.sql on DuckDB",
    ) as q_card:
        q_card.header_extras.download_button(
            "Download CSV",
            data=q_df.to_csv(index=False).encode("utf-8"),
            file_name="zippto_12_questions.csv",
            mime="text/csv",
            icon=":material/download:",
            type="tertiary",
        )
        st.dataframe(
            q_df[["#", "Question", "Answer"]],
            hide_index=True,
            column_config={
                "#": st.column_config.TextColumn("ID", width="small", pinned=True),
                "Question": st.column_config.TextColumn("Business question"),
                "Answer": st.column_config.TextColumn("Verified answer"),
            },
            alt="Table of the 12 Zippto Night Owl business questions and verified answers",
        )

    st.subheader("SQL query reference", icon=":material/data_object:", anchor=False)
    for _, row in q_df.iterrows():
        with st.expander(f"{row['#']} — {row['Question']}"):
            st.markdown(f"**Answer:** {row['Answer']}")
            st.code(row["SQL"], language="sql")

elif section == "Data quality (M1)":
    dq_df = get_data_quality_table()
    with st.grid(4, gap="medium"):
        st.metric("Raw rows ingested", "340,249", "orders.csv", delta_color="off", border=True, height="stretch")
        st.metric("UTC rows shifted", "102,224", "+330 min → IST", delta_color="off", border=True, height="stretch")
        st.metric("Duplicates removed", "3,702", "(order_id, status)", delta_color="off", border=True, height="stretch")
        st.metric("Clean delivered", "316,981", "16 weeks total", delta_color="off", border=True, height="stretch")

    with st.card(
        "Data cleaning log (before & after)",
        icon=":material/cleaning_services:",
        caption="Every planted data quality issue identified and fixed in sql/clean.sql",
    ):
        st.dataframe(
            dq_df,
            hide_index=True,
            alt="Data quality audit table detailing every issue, rows affected, before state, fix, and after state",
        )

    with st.card(
        "City spelling normalization (13 → 4)",
        icon=":material/spellcheck:",
        caption="Mapped via CASE lower(trim(city)) before any city-level aggregation",
    ):
        st.dataframe(
            get_city_spelling_table(),
            hide_index=True,
            column_config={
                "Raw spelling": st.column_config.TextColumn("Raw spelling"),
                "Canonical city": st.column_config.TextColumn("Canonical city"),
                "Raw rows": st.column_config.NumberColumn("Raw rows", format="%d"),
            },
            alt="Mapping of 13 raw city spellings to 4 canonical city names",
        )

elif section == "CFO memo (M6)":
    with st.card(
        "Executive memo: Zippto Night Owl",
        icon=":material/description:",
        caption="To: CFO & Growth Lead · Subject: Keep Night Owl selectively, end free-delivery promo",
    ):
        st.success(
            "**Decision: Pause Night Owl in Hyderabad & Gurugram immediately; end the free-delivery test; "
            "run Bengaluru & Mumbai with a ₹25+ delivery fee and higher basket threshold while targeting ≥47 orders/store-night.**",
            icon=":material/gavel:",
            title="Recommendation",
        )
        st.markdown(
            """
#### 3 pieces of evidence

1. **Night orders lose money at current store utilization — fixed costs, not unit economics, are the bottleneck.**
   Since launch (28 Sep 2026), night orders earn **+₹48.71 variable CM/order** before dark-store opening cost,
   but spreading ₹2,300/store-night over **32.7 orders/store-night** adds **₹70.23/order** — resulting in **−₹21.52 CM/order**
   (**−₹6.32L total loss** over 8 weeks; **−₹34.44/order** after refunds).
   Hyderabad (**−₹52.14**) and Gurugram (**−₹50.65**) drive most of the burn, while Bengaluru (**−₹1.77**) and Mumbai (**−₹9.41**) are near breakeven (**47.2 orders/store-night**).

2. **Free delivery erodes margin without building a lasting habit.**
   The randomized experiment (SRM *p* = 0.34, city balance *p* = 0.49) showed **+14.85% night orders/user overall**,
   but **lift decayed at −4.26 pts/week (*p* = 0.0022)**: from **+36.6% in Week 1** to **−0.0% in Week 8**.
   Meanwhile, AOV did not move (+₹0.99, *p* = 0.71), so waiving the ₹25 fee cut night variable CM/user by **−30.96% (−₹12.48/user)**.

3. **No incremental day-time halo offsets the night loss.**
   Night repeat rate is high (85.72%), but comparing night users' day orders pre- vs post-launch shows **no uplift**
   (0.430 vs 0.432 day orders/user/week). Night orders also carry a **50% higher refund rate** (2.719% vs 1.810% day).

#### Key risks & mitigations

- **Competitor share loss in paused cities:** Keep Gurugram/Hyderabad capped to **22:00–24:00** (still **+₹90/order** CM!) instead of exiting late evening completely.
- **Demand shock from removing free delivery:** Because Week-8 lift already reverted to 0%, removing the subsidy carries low churn risk; monitor Bengaluru/Mumbai orders weekly.
- **Refund leakage at night:** Investigate why night refunds are 50% higher (likely missing SKUs / cold-chain / order accuracy between 00:00–04:00).
"""
        )

elif section == "AI judgment (M7)":
    with st.card(
        "AI judgment: where it helped, how we checked it, and where it was wrong",
        icon=":material/psychology:",
        caption="Specific and honest reflection on Gen-AI usage in this analysis",
    ):
        st.markdown(
            """
#### Where AI helped
- **Rapid SQL pipeline & reconciliation:** Drafted the DuckDB cleaning script (`sql/clean.sql`) handling UTC→IST conversion (`+330 min`), deduplication, city normalization, and refund roll-up across 340K rows.
- **Experiment diagnostics:** Scaffolded Welch t-tests, customer-clustered standard errors for order-level metrics (`gmv`, `cm`, `cm_r`), and weekly novelty-decay OLS regression.
- **Interactive BI redesign:** Migrated a basic single-page chart script into a multipage Streamlit 1.69 dashboard with ECharts, drill-down tables, what-if simulator, and local Q&A.

#### How we checked it
- **Exact reconciliation checks:** Verified that `sum(store_cost)` across `orders_clean.parquet` equals `sum(cost)` in `store_nights.csv` (**₹2,060,800**, diff `< 1e-9`).
- **Independent DuckDB vs Pandas verification:** Cross-checked Q1–Q12 counts and margins between SQL (`answers.txt`) and dashboard aggregations.
- **Live runtime check:** Exercised the redesigned app end-to-end with Streamlit's agent API and inspected server logs for warnings/tracebacks.

#### One concrete place AI was wrong (caught & fixed)
- **Original dashboard bug in refund & store-night attribution:** The initial prototype computed margin solely on delivered rows without clearly flagging whether refunds were deducted (cost-sheet CM **−₹21.52** vs refund-adjusted CM **−₹34.44**), and naive `groupby` averages ignore empty store-nights if any exist in future periods.
- **Fixing it:** Added an explicit **refund-deduction toggle** in the sidebar with clear formula labels, and reconciled store-night cost directly against `store_nights.csv` (896 store-nights = 16 night-enabled stores × 56 nights).
"""
        )
