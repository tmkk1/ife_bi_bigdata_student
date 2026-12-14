"""Étape 2 — Architecture Multi-Pistes & Finitions IBCS Plotly (Slides 11, 12, 14 & 25).

Effectuez les 4 courtes modifications TODO ci-dessous puis enregistrez (Cmd+S / Ctrl+S) !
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

st.title("2️⃣ Étape 2 : Architecture 3 Pistes & Finitions IBCS")
st.info(
    "**🎯 Objectif Métier (ComEx vs Atelier vs Auditeur) :** Ne forcez jamais le COO, le Responsable Maintenance "
    "et le Data Steward sur un seul écran surchargé ! Séparez chaque audience dans son onglet dédié, et ajoutez "
    "les lignes de seuil + couleurs sémantiques pour un repérage pré-attentif immédiat.\n\n"
    "**🧑‍🏫 Exercice au Tableau (`steps_fr/step2_multitrack_charts.py`) :**\n"
    "1. Passez `USE_MULTI_TRACK_TABS = False` → **`True`** pour séparer l'écran en **3 onglets**.\n"
    "2. Ajoutez la **ligne cible 85 % WCM** sur la courbe TRS (`fig_oee.add_hline(...)`).\n"
    "3. Remplacez les couleurs par défaut du Pareto par une **palette sémantique IBCS** (`Unplanned` Rouge `#B91C1C`, `Preventive` Gris `#64748B`).\n"
    "4. Ajoutez le **seuil vertical d'usure 150k cycles** sur le nuage télémétrie (`fig_tel.add_vline(...)`)."
)

# TODO (Ex 2.1) : Passez à True pour séparer COO, Maintenance & Couche Confiance dans st.tabs(...) !
USE_MULTI_TRACK_TABS = False

fig_oee = build_oee_trend_chart(roll_df, title="Les 4 lignes restent sous 85 % WCM ; LINE_D stagne autour de 64 %")
# TODO (Ex 2.2) : Décommentez la ligne cible 85 % ci-dessous !
# fig_oee.add_hline(y=85.0, line_dash="dash", line_color="#B91C1C", annotation_text="Cible 85% WCM")

# TODO (Ex 2.3) : Remplacez None par {"Unplanned": "#B91C1C", "Preventive": "#64748B", "Corrective": "#D97706"}
SEVERITY_COLORS = None
fig_pareto = build_pareto_chart(
    pareto_df,
    color_map=SEVERITY_COLORS,
    title="2 causes (Joints de vannes & Pasteurisateur) génèrent 84,2 % des arrêts",
)

fig_tel = build_telemetry_scatter(
    tel_df,
    title="La dérive thermique s'emballe dès que les vannes dépassent 150k cycles",
)
# TODO (Ex 2.4) : Décommentez le seuil vertical 150k cycles ci-dessous !
# fig_tel.add_vline(x=150.0, line_dash="dash", line_color="#B91C1C", annotation_text="Seuil 150k cycles")


def render_trust_layer():
    c1, c2 = st.columns(2)
    c1.metric("Anomalies en Quarantaine (Lab 04)", f"{quar_total:,}")
    c2.metric("Colonnes PII Interdites en Gold", int(len(pii_hits)))
    if pii_hits.empty:
        st.success("✅ CONFORMITÉ 0-PII VÉRIFIÉE — Aucune colonne personnelle interdite dans DuckDB Gold.")
    if not quar_summary.empty:
        st.dataframe(quar_summary, use_container_width=True, hide_index=True)


if USE_MULTI_TRACK_TABS:
    tab1, tab2, tab3 = st.tabs([
        "👔 Onglet 1 : COO / Stratégique",
        "🔧 Onglet 2 : Maintenance / Atelier",
        "🛡️ Onglet 3 : Confiance (DQ & 0-PII)",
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
    st.warning("⚠️ Anti-Pattern Écran Unique Surchargé ! Passez `USE_MULTI_TRACK_TABS = True` pour corriger.")
    st.plotly_chart(fig_oee, use_container_width=True)
    st.plotly_chart(fig_pareto, use_container_width=True)
    st.plotly_chart(fig_tel, use_container_width=True)
    render_trust_layer()
