"""Step 3 — Shneiderman's Mantra: Global Filters + Sparkbar Exception Table (Slides 18, 20 & 21).

Complete the 3 short TODO edits below and hit Save (Cmd+S / Ctrl+S)!
"""
import pandas as pd
import streamlit as st
from bi_helpers import (
    build_oee_trend_chart,
    get_coo_kpis,
    get_date_bounds,
    get_db,
    get_exception_table_df,
    get_line_options,
    get_rolling_oee_df,
    normalize_date_selection,
    render_exception_sparkbar_table,
)

con, _, _ = get_db()
min_d, max_d = get_date_bounds(con)
line_options = get_line_options(con)

st.title("3️⃣ Step 3: Zoom, Filter & Details-on-Demand (Shneiderman's Mantra)")
st.info(
    "**🎯 Business Goal (Executive Interrogation):** During a board review, the COO asks: "
    "*'Show me ONLY `LINE_B` during November — and give me the exact ranked list of batches losing money!'* "
    "Every KPI tile, trend chart, and drill-through exception table must recompute live from DuckDB.\n\n"
    "**🧑‍🏫 Board Exercise (`steps_en/step3_filters_drillthrough.py`):**\n"
    "1. Replace the static `date_sel` and `sel_line` with live **`st.sidebar.date_input`** and **`st.sidebar.selectbox`** controls.\n"
    "2. Keep the defensive **`st.warning`** guard so an empty slice never crashes with `NaN%`.\n"
    "3. Turn on **`SHOW_SPARKBAR_EXCEPTION_TABLE = True`** to expose the actionable drill-through queue with inline sparkbars (Slide 18!)."
)

# TODO (Board Ex 3.1): Uncomment the 2 live sidebar widgets below and comment out the 2 static lines!
date_sel = (min_d, max_d)
sel_line = "ALL"
# st.sidebar.divider()
# st.sidebar.subheader("Global Filters")
# date_sel = st.sidebar.date_input("Date Range:", value=(min_d, max_d), min_value=min_d, max_value=max_d)
# sel_line = st.sidebar.selectbox("Bottling Line:", options=line_options, index=0)

d_start, d_end = normalize_date_selection(date_sel, min_d, max_d)
kpi = get_coo_kpis(con, d_start, d_end, sel_line)

# Defensive Empty-Slice Guard (never show broken NaN% in front of executives!)
if pd.isna(kpi["weighted_oee_pct"]):
    st.warning(f"No production records match {d_start} → {d_end} on {sel_line}. Broaden your filter!")
    st.stop()

# Row 1: Overview (5-Second KPIs)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Weighted OEE", f"{kpi['weighted_oee_pct']:.2f}%", delta=f"{kpi['weighted_oee_pct'] - 85.0:+.2f} pp vs 85% WCM")
c2.metric("Bottled Units", f"{int(kpi['bottled_units']):,}")
c3.metric("Reject Rate", f"{kpi['reject_pct']:.2f}%", delta=f"{kpi['reject_pct'] - 2.0:+.2f} pp vs 2% Limit", delta_color="inverse")
c4.metric("Total Loss (€)", f"€{kpi['total_loss_eur']:,.0f}")

# Row 2: Diagnostic Trend
roll_df = get_rolling_oee_df(con, d_start, d_end, sel_line)
fig_oee = build_oee_trend_chart(roll_df, title=f"7-Day Rolling OEE ({sel_line} · {d_start} → {d_end})")
fig_oee.add_hline(y=85.0, line_dash="dash", line_color="#B91C1C", annotation_text="85% WCM Target")
st.plotly_chart(fig_oee, use_container_width=True)

# Row 3: Details-on-Demand (Actionable Exception Table with Inline Sparkbars — Slide 18!)
# TODO (Board Ex 3.2): Change False -> True to display the ranked Sparkbar Exception Table!
SHOW_SPARKBAR_EXCEPTION_TABLE = False

if SHOW_SPARKBAR_EXCEPTION_TABLE:
    st.subheader("📋 Actionable Exception Queue (Ranked by Financial Loss €)")
    exc_df = get_exception_table_df(con, d_start, d_end, sel_line)
    render_exception_sparkbar_table(exc_df, lang="en")
else:
    st.caption("💡 Set `SHOW_SPARKBAR_EXCEPTION_TABLE = True` to add Row 3 Details-on-Demand!")
