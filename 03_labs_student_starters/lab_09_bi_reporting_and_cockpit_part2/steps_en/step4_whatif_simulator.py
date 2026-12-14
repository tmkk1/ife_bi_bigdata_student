"""Step 4 — Parameterized BI & What-If EUR ROI Simulator (Lecture #6 Slide 22).

Complete the 2 short slider TODOs below and hit Save (Cmd+S / Ctrl+S)!
"""
import streamlit as st
from bi_helpers import compute_whatif_scenario, get_db

con, _, _ = get_db()

st.title("4️⃣ Step 4: Beyond Static Reporting — What-If EUR ROI Simulator")
st.info(
    "**🎯 Business Goal (COO & CFO Investment Decision):** Historical dashboards tell leadership *what broke* — "
    "a **Parameterized What-If Data App** tells them *how much cash they will save next year* if they approve two actions:\n"
    "1. **Scheduling Lever:** Reallocate Night-Shift `S3 × LINE_B × GLASS_075` batches (`12.47%` scrap!) onto high-speed servo lines.\n"
    "2. **Maintenance Lever:** Enforce preventive valve seal swaps at **150k cycles** (eliminating `>150k` unplanned breakdowns, net of €175/swap).\n\n"
    "**🧑‍🏫 Board Exercise (`steps_en/step4_whatif_simulator.py`):**\n"
    "1. Replace the hardcoded `realloc_pct = 0` and `valve_prevent_pct = 0` with live **`st.slider(...)`** controls.\n"
    "2. Test **`80%` reallocation + `90%` preventive valve swaps** live at the board and present the Annualized Cash Impact (€/yr) to the CFO!"
)

col_ctrl1, col_ctrl2 = st.columns(2)

# TODO (Board Ex 4.1): Replace the 2 hardcoded zeros below with live st.slider() widgets!
realloc_pct = 0
valve_prevent_pct = 0
# realloc_pct = col_ctrl1.slider("🔄 Night-Shift S3 GLASS_075 Reallocation (%)", min_value=0, max_value=100, value=80, step=10)
# valve_prevent_pct = col_ctrl2.slider("🔧 Preventive Valve Replacement at 150k Cycles (%)", min_value=0, max_value=100, value=90, step=10)

res = compute_whatif_scenario(con, realloc_pct=realloc_pct, valve_prevent_pct=valve_prevent_pct)

st.divider()
left, right = st.columns(2, gap="large")

with left:
    st.subheader("📉 Status Quo (Current 60-Day Baseline)")
    st.metric("Baseline Plant OEE", f"{res['base_oee_pct']:.2f}%")
    st.metric("Baseline Reject Rate", f"{res['base_reject_pct']:.2f}%")
    st.metric("Baseline 60-Day Losses", f"€{res['base_loss_60d']:,.0f}")

with right:
    st.subheader("🚀 Simulated Scenario (What-If Output)")
    st.metric(
        "Projected Plant OEE",
        f"{res['sim_oee_pct']:.2f}%",
        delta=f"{res['oee_gain_pp']:+.2f} pp",
    )
    st.metric(
        "Projected Reject Rate",
        f"{res['sim_reject_pct']:.2f}%",
        delta=f"{res['sim_reject_pct'] - res['base_reject_pct']:+.2f} pp",
        delta_color="inverse",
    )
    st.metric(
        "Annualized Net Cash Impact",
        f"+€{res['annualized_cash_eur']:,.0f} / yr",
        delta=f"Saves €{res['saved_60d_eur']:,.0f} every 60 days",
    )

st.caption(
    f"Breakdown (60 days): Scrap savings = €{res['saved_rej_eur']:,.0f} | "
    f"Net downtime savings (after €175/swap preventive cost) = €{res['saved_dt_eur']:,.0f}."
)
