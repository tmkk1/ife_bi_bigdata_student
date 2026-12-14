"""Step 2 — Multi-Track Persona Separation + Targeted IBCS Plotly Tweaks (Slides 11, 12, 14 & 25).

Complete the 4 crisp TODO edits below and press Save (Cmd+S / Ctrl+S)!
"""
import streamlit as st
from bi_helpers import (
    build_oee_trend_chart,
    build_pareto_chart,
    build_telemetry_scatter,
    get_date_bounds,
    get_db,
    get_quarantine_and_pii_audit,
    get_rolling_oee_df,
    get_stoppage_pareto_df,
    get_telemetry_scatter_df,
)

con, _, quar_path = get_db()
min_d, max_d = get_date_bounds(con)
roll_df = get_rolling_oee_df(con, min_d, max_d, "ALL")
pareto_df = get_stoppage_pareto_df(con, min_d, max_d, "ALL")
tel_df = get_telemetry_scatter_df(con, min_d, max_d, "ALL")
pii_hits, quar_summary, quar_total = get_quarantine_and_pii_audit(con, quar_path)

st.title("2️⃣ Step 2: 3-Track Persona Separation & IBCS Chart Polish")
st.info(
    "**🎯 Business Goal (Boardroom vs. Shopfloor vs. Auditor):** Never force the COO, Head of Maintenance, "
    "and Data Steward onto one overcrowded page! Separate each audience onto its own clean track, and add "
    "reference thresholds + semantic severity colors so every anomaly pops pre-attentively.\n\n"
    "**🧑‍🏫 Board Exercise (`steps_en/step2_multitrack_charts.py`):**\n"
    "1. Switch `USE_MULTI_TRACK_TABS = False` → **`True`** to split this single crowded page into **3 clean tabs**.\n"
    "2. Add the **85% World-Class target line** on the OEE trend (`fig_oee.add_hline(...)`).\n"
    "3. Replace default rainbow Pareto colors with **IBCS semantic colors** (`Unplanned` Red `#B91C1C`, `Preventive` Gray `#64748B`).\n"
    "4. Add the **150k Valve-Wear Cliff vertical line** on the Telemetry scatter (`fig_tel.add_vline(...)`)."
)

# TODO (Board Ex 2.1): Set to True to separate COO, Maintenance & Trust Layer into st.tabs(...)!
USE_MULTI_TRACK_TABS = False

# --- Build the 3 EuroPack Playbook Plotly figures (zero boilerplate!) ---
fig_oee = build_oee_trend_chart(roll_df, title="All 4 lines stay below the 85% WCM target; LINE_D averages 64%")
# TODO (Board Ex 2.2): Uncomment the 1-line benchmark threshold below!
# fig_oee.add_hline(y=85.0, line_dash="dash", line_color="#B91C1C", annotation_text="85% WCM Target")

# TODO (Board Ex 2.3): Replace None with {"Unplanned": "#B91C1C", "Preventive": "#64748B", "Corrective": "#D97706"}
SEVERITY_COLORS = None
fig_pareto = build_pareto_chart(
    pareto_df,
    color_map=SEVERITY_COLORS,
    title="Top 2 failure modes (Valve Seals & Pasteurizer) drive 84.2% of plant downtime",
)

fig_tel = build_telemetry_scatter(
    tel_df,
    title="Thermal drift accelerates sharply once filler valves exceed 150k cycles",
)
# TODO (Board Ex 2.4): Uncomment the 1-line operating threshold cliff below!
# fig_tel.add_vline(x=150.0, line_dash="dash", line_color="#B91C1C", annotation_text="150k Valve Cliff")


def render_trust_layer():
    c1, c2 = st.columns(2)
    c1.metric("Quarantined Anomalies (Lab 04)", f"{quar_total:,}")
    c2.metric("Forbidden PII Columns in Gold", int(len(pii_hits)))
    if pii_hits.empty:
        st.success("✅ 0-PII COMPLIANCE VERIFIED — Zero prohibited personal columns exist in Gold DuckDB.")
    if not quar_summary.empty:
        st.dataframe(quar_summary, use_container_width=True, hide_index=True)


if USE_MULTI_TRACK_TABS:
    tab1, tab2, tab3 = st.tabs([
        "👔 Tab 1: COO / Strategic",
        "🔧 Tab 2: Maintenance / Shopfloor",
        "🛡️ Tab 3: Trust Layer (DQ & 0-PII)",
    ])
    with tab1:
        st.plotly_chart(fig_oee, use_container_width=True)
    with tab2:
        col_l, col_r = st.columns(2)
        col_l.plotly_chart(fig_pareto, use_container_width=True)
        col_r.plotly_chart(fig_tel, use_container_width=True)
    with tab3:
        render_trust_layer()
else:
    st.warning("⚠️ Cluttered Single-Page Anti-Pattern! Set `USE_MULTI_TRACK_TABS = True` to fix.")
    st.plotly_chart(fig_oee, use_container_width=True)
    st.plotly_chart(fig_pareto, use_container_width=True)
    st.plotly_chart(fig_tel, use_container_width=True)
    render_trust_layer()
