"""Étape 3 — Mantra de Shneiderman : Filtres Globaux & Table Sparkbars (Slides 18, 20 & 21).

Effectuez les 2 courtes modifications TODO ci-dessous puis enregistrez (Cmd+S / Ctrl+S) !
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

st.title("3️⃣ Étape 3 : Filtrer, Zoomer & Détails à la Demande (Shneiderman)")
st.info(
    "**🎯 Objectif Métier (Interrogation en ComEx) :** En réunion, le COO demande : "
    "*« Montrez-moi UNIQUEMENT `LINE_B` en novembre — et la liste exacte des lots les plus déficitaires ! »* "
    "Chaque tuile KPI, courbe et table d'exceptions doit se recalculer en direct depuis DuckDB.\n\n"
    "**🧑‍🏫 Exercice au Tableau (`steps_fr/step3_filters_drillthrough.py`) :**\n"
    "1. Remplacez les valeurs figées `date_sel` et `sel_line` par les filtres **`st.sidebar.date_input`** et **`st.sidebar.selectbox`**.\n"
    "2. Vérifiez la protection anti-tranche vide (`st.warning`) pour ne jamais afficher `NaN%`.\n"
    "3. Activez **`SHOW_SPARKBAR_EXCEPTION_TABLE = True`** pour afficher la file d'exceptions avec sparkbars intégrés (Slide 18 !)."
)

# TODO (Ex 3.1) : Décommentez les 4 lignes sidebar ci-dessous et commentez les 2 lignes statiques !
date_sel = (min_d, max_d)
sel_line = "ALL"
# st.sidebar.divider()
# st.sidebar.subheader("Filtres Globaux")
# date_sel = st.sidebar.date_input("Plage de dates :", value=(min_d, max_d), min_value=min_d, max_value=max_d)
# sel_line = st.sidebar.selectbox("Ligne d'embouteillage :", options=line_options, index=0)

d_start, d_end = normalize_date_selection(date_sel, min_d, max_d)
kpi = get_coo_kpis(con, d_start, d_end, sel_line)

if pd.isna(kpi["weighted_oee_pct"]):
    st.warning(f"Aucun enregistrement pour {d_start} → {d_end} sur {sel_line}. Élargissez vos filtres !")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("TRS Pondéré", f"{kpi['weighted_oee_pct']:.2f}%", delta=f"{kpi['weighted_oee_pct'] - 85.0:+.2f} pt vs 85% WCM")
c2.metric("Unités Embouteillées", f"{int(kpi['bottled_units']):,}")
c3.metric("Taux de Rebuts", f"{kpi['reject_pct']:.2f}%", delta=f"{kpi['reject_pct'] - 2.0:+.2f} pt vs 2%", delta_color="inverse")
c4.metric("Pertes Totales (€)", f"€{kpi['total_loss_eur']:,.0f}")

roll_df = get_rolling_oee_df(con, d_start, d_end, sel_line)
fig_oee = build_oee_trend_chart(roll_df, title=f"TRS Glissant 7j ({sel_line} · {d_start} → {d_end})")
fig_oee.add_hline(y=85.0, line_dash="dash", line_color="#B91C1C", annotation_text="Cible 85% WCM")
st.plotly_chart(fig_oee, use_container_width=True)

# TODO (Ex 3.2) : Passez à True pour afficher la Table d'Exceptions avec Sparkbars (Slide 18) !
SHOW_SPARKBAR_EXCEPTION_TABLE = False

if SHOW_SPARKBAR_EXCEPTION_TABLE:
    st.subheader("📋 File d'Exceptions Actionnable (Triée par Perte Financière €)")
    exc_df = get_exception_table_df(con, d_start, d_end, sel_line)
    render_exception_sparkbar_table(exc_df, lang="fr")
else:
    st.caption("💡 Passez `SHOW_SPARKBAR_EXCEPTION_TABLE = True` pour ajouter la Rangée 3 Détails à la Demande !")
