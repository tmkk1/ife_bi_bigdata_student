"""Step 1 — 5-Second Zone & IBCS Variance Polarity (Lecture #6 Slides 5, 20 & 24).

Open this file in VS Code, complete the 3 short TODO edits below, hit Save (Cmd+S / Ctrl+S),
and watch the Executive KPI Row transform live!
"""
import streamlit as st
from bi_helpers import get_coo_kpis, get_date_bounds, get_db, get_maintenance_kpis

con, db_path, _ = get_db()
min_d, max_d = get_date_bounds(con)
coo = get_coo_kpis(con, min_d, max_d, "ALL")
mnt = get_maintenance_kpis(con, min_d, max_d, "ALL")

st.title("1️⃣ Step 1: The 5-Second Executive Zone & IBCS Polarity")
st.info(
    "**🎯 Business Goal (COO & Maintenance Head):** When an executive opens the dashboard at 08:00 Monday, "
    "they must grasp overall plant health and spot red alerts **within 5 seconds** — without being tricked by "
    "backwards green/red variance badges!\n\n"
    "**🧑‍🏫 Board Exercise (`steps_en/step1_5sec_kpis.py`):**\n"
    "1. Put all **4 COO Hero KPIs** into ONE scannable Z-pattern row (`st.columns(4)` instead of 2).\n"
    "2. Fix the **IBCS Polarity Trap** (`delta_color=\"inverse\"`) on **Reject Rate** (`+0.28 pp` above 2% limit is **BAD/RED**, not green!).\n"
    "3. Fix the same **IBCS Polarity Trap** on **Plant MTTR** (`+45.5 min` above 60m target is **BAD/RED**!)."
)

st.subheader("👔 Track A (COO) — 5-Second Executive Pulse")

# TODO (Board Ex 1.1): Change st.columns(2) -> st.columns(4) so all 4 Hero KPIs sit in ONE top row!
cols = st.columns(2)

cols[0].metric(
    "Weighted Plant OEE",
    f"{coo['weighted_oee_pct']:.2f}%",
    delta=f"{coo['weighted_oee_pct'] - 85.0:+.2f} pp vs 85% WCM",
    delta_color="normal",
)
cols[1].metric(
    "Bottled Volume",
    f"{coo['bottled_units'] / 1e6:.2f}M units",
)

# When you switch to st.columns(4), place these two cards in cols[2] and cols[3]!
c_rej = cols[2] if len(cols) >= 4 else cols[0]
c_loss = cols[3] if len(cols) >= 4 else cols[1]

# TODO (Board Ex 1.2): Reject Rate going UP is BAD! Change delta_color="normal" -> "inverse"
c_rej.metric(
    "Reject Rate",
    f"{coo['reject_pct']:.2f}%",
    delta=f"{coo['reject_pct'] - 2.0:+.2f} pp vs 2% Limit",
    delta_color="normal",
)
c_loss.metric(
    "60-Day Scrap + Downtime Loss",
    f"€{coo['total_loss_eur']:,.0f}",
)

st.divider()
st.subheader("🔧 Track B (Head of Maintenance) — Reliability Pulse")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Unplanned Stoppages", f"{int(mnt['unplanned_count']):,}")

# TODO (Board Ex 1.3): MTTR above 60 min is BAD! Change delta_color="normal" -> "inverse"
m2.metric(
    "Plant MTTR",
    f"{mnt['mttr_min']:.1f} min",
    delta=f"{mnt['mttr_min'] - 60.0:+.1f} min vs 60m Target",
    delta_color="normal",
)
m3.metric("Plant MTBF", f"{mnt['mtbf_hrs']:.2f} hrs")
m4.metric("Unplanned Downtime Cost", f"€{mnt['downtime_cost_eur']:,.0f}")
