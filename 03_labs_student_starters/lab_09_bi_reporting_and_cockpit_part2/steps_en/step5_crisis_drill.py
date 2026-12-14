"""Step 5 — Complete Assembled Dual-Track Cockpit & 60-Second Live Crisis Drill!

Ready-to-run executive app combining Steps 1–4. Volunteers come to the board,
open the Crisis Drill box, and answer 3 cold boardroom questions in < 60 seconds each!
"""
import pandas as pd
import streamlit as st
from bi_helpers import (
    build_oee_trend_chart,
    build_pareto_chart,
    build_telemetry_scatter,
    compute_whatif_scenario,
    get_coo_kpis,
    get_date_bounds,
    get_db,
    get_exception_table_df,
    get_line_options,
    get_maintenance_kpis,
    get_quarantine_and_pii_audit,
    get_rolling_oee_df,
    get_stoppage_pareto_df,
    get_telemetry_scatter_df,
    normalize_date_selection,
    render_exception_sparkbar_table,
)

con, db_path, quar_path = get_db()
min_d, max_d = get_date_bounds(con)
line_options = get_line_options(con)

st.title("5️⃣ Step 5: EuroPack Dual-Track Cockpit — 60-Second Crisis Drill")

with st.expander("⏱️ 60-Second Live Boardroom Crisis Drill (3 Cold Executive Questions!)", expanded=True):
    st.markdown(
        "**🎯 Business Goal:** Rehearse the exact **60-Second Live Filter Crisis Drill** you will face in "
        "**Tutorial #6 Dry Run** and the **Final Boardroom Defense**! Volunteers answer each question live:\n"
        "1. **COO Question:** *'Filter to `LINE_B` only in November (`2026-11-01` → `2026-11-29`). What is our Weighted OEE, Reject Rate, and top loss-making batch?'*\n"
        "2. **Maintenance Question:** *'Keep all dates, switch to `LINE_D` only. How many unplanned stoppages happened, what is the MTTR, and which root cause is #1?'*\n"
        "3. **CFO Question:** *'Open the What-If tab: if we reallocate `100%` of night-shift `GLASS_075` and prevent `80%` of high-wear valve failures, what is the annualized EUR cash impact?'*"
    )

with st.sidebar:
    st.divider()
    st.subheader("🎛️ Global Slicers")
    date_sel = st.date_input("Operational Date Range:", value=(min_d, max_d), min_value=min_d, max_value=max_d)
    sel_line = st.selectbox("Bottling Line:", options=line_options, index=0)
    st.caption(f"🦆 Connected Read-Only: `{db_path.name}`")

d_start, d_end = normalize_date_selection(date_sel, min_d, max_d)
coo = get_coo_kpis(con, d_start, d_end, sel_line)
mnt = get_maintenance_kpis(con, d_start, d_end, sel_line)

tab1, tab2, tab3, tab4 = st.tabs([
    "👔 Tab 1: COO / Strategic",
    "🔧 Tab 2: Maintenance & Reliability",
    "🚀 Tab 3: What-If EUR ROI",
    "🛡️ Tab 4: Trust Layer (DQ & 0-PII)",
])

with tab1:
    if pd.isna(coo["weighted_oee_pct"]):
        st.warning("No production records match the selected date/line filter.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Weighted Plant OEE", f"{coo['weighted_oee_pct']:.2f}%", delta=f"{coo['weighted_oee_pct'] - 85.0:+.2f} pp vs 85% WCM")
        c2.metric("Bottled Units", f"{int(coo['bottled_units']):,}")
        c3.metric("Reject Rate", f"{coo['reject_pct']:.2f}%", delta=f"{coo['reject_pct'] - 2.0:+.2f} pp vs 2% Limit", delta_color="inverse")
        c4.metric("Scrap + Downtime Loss", f"€{coo['total_loss_eur']:,.0f}")

        roll_df = get_rolling_oee_df(con, d_start, d_end, sel_line)
        fig_oee = build_oee_trend_chart(roll_df, title=f"7-Day Rolling Weighted OEE ({sel_line} · {d_start} → {d_end})")
        fig_oee.add_hline(y=85.0, line_dash="dash", line_color="#B91C1C", annotation_text="85% WCM Target")
        st.plotly_chart(fig_oee, use_container_width=True)

        st.subheader("📋 Actionable Exception Queue (Ranked by Total Loss €)")
        render_exception_sparkbar_table(get_exception_table_df(con, d_start, d_end, sel_line), lang="en")

with tab2:
    if int(mnt["unplanned_count"]) == 0:
        st.warning("No unplanned stoppages match the selected date/line filter.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Unplanned Stoppages", f"{int(mnt['unplanned_count']):,}")
        m2.metric("Plant MTTR", f"{mnt['mttr_min']:.1f} min", delta=f"{mnt['mttr_min'] - 60.0:+.1f} min vs 60m Target", delta_color="inverse")
        m3.metric("MTBF", f"{mnt['mtbf_hrs']:.2f} hrs")
        m4.metric("Unplanned Downtime Cost", f"€{mnt['downtime_cost_eur']:,.0f}")

        col_l, col_r = st.columns(2)
        pareto_df = get_stoppage_pareto_df(con, d_start, d_end, sel_line)
        fig_p = build_pareto_chart(
            pareto_df,
            color_map={"Unplanned": "#B91C1C", "Preventive": "#64748B", "Corrective": "#D97706"},
            title="Stoppage Root-Cause Pareto (Downtime Minutes)",
        )
        col_l.plotly_chart(fig_p, use_container_width=True)

        tel_df = get_telemetry_scatter_df(con, d_start, d_end, sel_line)
        if not tel_df.empty:
            fig_t = build_telemetry_scatter(tel_df, title="15-Min Telemetry: 150k Valve-Wear Thermal Cliff")
            fig_t.add_vline(x=150.0, line_dash="dash", line_color="#B91C1C", annotation_text="150k Valve Cliff")
            col_r.plotly_chart(fig_t, use_container_width=True)

with tab3:
    s_l, s_r = st.columns(2)
    r_pct = s_l.slider("🔄 Night-Shift S3 GLASS_075 Reallocation (%)", 0, 100, 80, 10, key="s5_realloc")
    v_pct = s_r.slider("🔧 Preventive Valve Replacement at 150k Cycles (%)", 0, 100, 90, 10, key="s5_valve")
    sim = compute_whatif_scenario(con, r_pct, v_pct)
    w1, w2, w3 = st.columns(3)
    w1.metric("Projected Plant OEE", f"{sim['sim_oee_pct']:.2f}%", delta=f"{sim['oee_gain_pp']:+.2f} pp vs {sim['base_oee_pct']:.2f}%")
    w2.metric("Projected Reject Rate", f"{sim['sim_reject_pct']:.2f}%", delta=f"{sim['sim_reject_pct'] - sim['base_reject_pct']:+.2f} pp", delta_color="inverse")
    w3.metric("Annualized Net Cash Impact", f"+€{sim['annualized_cash_eur']:,.0f} / yr", delta=f"€{sim['saved_60d_eur']:,.0f} per 60d")

with tab4:
    pii_hits, quar_summary, quar_total = get_quarantine_and_pii_audit(con, quar_path)
    q1, q2 = st.columns(2)
    q1.metric("Quarantined Anomalies (Lab 04)", f"{quar_total:,}")
    q2.metric("Forbidden PII Columns in Gold", int(len(pii_hits)))
    if pii_hits.empty:
        st.success("✅ PASSED — Zero forbidden PII columns exist in DuckDB Gold schema.")
    if not quar_summary.empty:
        st.dataframe(quar_summary, use_container_width=True, hide_index=True)
