"""Étape 4 — BI Paramétrée & Simulateur What-If ROI € (Cours #6 Slide 22).

Complétez les 2 curseurs TODO ci-dessous puis enregistrez (Cmd+S / Ctrl+S) !
"""
import streamlit as st
from bi_helpers import compute_whatif_scenario, get_db

con, _, _ = get_db()

st.title("4️⃣ Étape 4 : Au-delà du Reporting Statique — Simulateur What-If ROI €")
st.info(
    "**🎯 Objectif Métier (Décision d'Investissement COO & DAF) :** Un tableau de bord historique dit *ce qui a cassé* — "
    "une **Application What-If Paramétrée** calcule *combien d'euros nous économiserons l'an prochain* si la direction valide deux leviers :\n"
    "1. **Levier Planification :** Réallouer les lots nocturnes `S3 × LINE_B × GLASS_075` (`12,47 %` de rebuts !) vers une ligne servo.\n"
    "2. **Levier Maintenance :** Imposer le remplacement préventif des joints de vannes à **150k cycles** (net du coût préventif de 175 €/vanne).\n\n"
    "**🧑‍🏫 Exercice au Tableau (`steps_fr/step4_whatif_simulator.py`) :**\n"
    "1. Remplacez les zéros figés `realloc_pct = 0` et `valve_prevent_pct = 0` par deux curseurs **`st.slider(...)`**.\n"
    "2. Simulez **`80 %` réallocation + `90 %` préventif** au tableau et annoncez l'Impact Cash Annualisé (€/an) au DAF !"
)

col_ctrl1, col_ctrl2 = st.columns(2)

# TODO (Ex 4.1) : Décommentez les 2 curseurs st.slider() et commentez les 2 zéros statiques !
realloc_pct = 0
valve_prevent_pct = 0
# realloc_pct = col_ctrl1.slider("🔄 Réallocation S3 GLASS_075 (%)", min_value=0, max_value=100, value=80, step=10)
# valve_prevent_pct = col_ctrl2.slider("🔧 Remplacement Préventif Vannes à 150k (%)", min_value=0, max_value=100, value=90, step=10)

res = compute_whatif_scenario(con, realloc_pct=realloc_pct, valve_prevent_pct=valve_prevent_pct)

st.divider()
left, right = st.columns(2, gap="large")

with left:
    st.subheader("📉 Statu Quo (Base Historique 60 Jours)")
    st.metric("TRS Usine Actuel", f"{res['base_oee_pct']:.2f}%")
    st.metric("Taux de Rebuts Actuel", f"{res['base_reject_pct']:.2f}%")
    st.metric("Pertes Actuelles (60j)", f"€{res['base_loss_60d']:,.0f}")

with right:
    st.subheader("🚀 Scénario Simulé (Sortie What-If)")
    st.metric(
        "TRS Usine Projeté",
        f"{res['sim_oee_pct']:.2f}%",
        delta=f"{res['oee_gain_pp']:+.2f} pt",
    )
    st.metric(
        "Taux de Rebuts Projeté",
        f"{res['sim_reject_pct']:.2f}%",
        delta=f"{res['sim_reject_pct'] - res['base_reject_pct']:+.2f} pt",
        delta_color="inverse",
    )
    st.metric(
        "Impact Cash Net Annualisé",
        f"+€{res['annualized_cash_eur']:,.0f} / an",
        delta=f"Économise €{res['saved_60d_eur']:,.0f} tous les 60j",
    )

st.caption(
    f"Détail (60j) : Gains rebuts = €{res['saved_rej_eur']:,.0f} | "
    f"Gains arrêts nets (après 175 €/remplacement préventif) = €{res['saved_dt_eur']:,.0f}."
)
