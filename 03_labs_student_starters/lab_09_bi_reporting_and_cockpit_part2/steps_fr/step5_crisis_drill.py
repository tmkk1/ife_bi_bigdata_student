"""Étape 5 — Cockpit Bi-Piste Complet & Test de Crise en Direct (60 Secondes) !

Application complète réunissant les Étapes 1 à 4. Des volontaires passent au tableau,
lancent le chrono de 60 secondes et répondent en direct aux 3 questions du ComEx !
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

st.title("5️⃣ Étape 5 : Cockpit EuroPack Complet — Test de Crise 60 Secondes")

with st.expander("⏱️ Test de Crise ComEx en 60 Secondes (3 Questions à Froid !)", expanded=True):
    st.markdown(
        "**🎯 Objectif Métier :** Répétez le **Test de Crise 60 Secondes** exigé lors de la **Répétition Générale (TD #6)** "
        "et de la **Soutenance Finale** ! Un volontaire répond en direct à chaque question :\n"
        "1. **Question COO :** *« Filtrez uniquement `LINE_B` en novembre (`2026-11-01` → `2026-11-29`). Quel est le TRS pondéré, le taux de rebuts et le pire lot ? »*\n"
        "2. **Question Maintenance :** *« Gardez toutes les dates, isolez `LINE_D`. Combien d'arrêts imprévus, quelle MTTR et quelle est la cause racine n°1 ? »*\n"
        "3. **Question DAF :** *« Onglet What-If : en réallouant `100 %` du `GLASS_075` de nuit et en évitant `80 %` des pannes >150k, quel est le gain cash annuel (€/an) ? »*"
    )

with st.sidebar:
    st.divider()
    st.subheader("🎛️ Filtres Globaux")
    date_sel = st.date_input("Plage Opérationnelle :", value=(min_d, max_d), min_value=min_d, max_value=max_d)
    sel_line = st.selectbox("Ligne d'Embouteillage :", options=line_options, index=0)
    st.caption(f"🦆 Lecture seule : `{db_path.name}`")

d_start, d_end = normalize_date_selection(date_sel, min_d, max_d)
coo = get_coo_kpis(con, d_start, d_end, sel_line)
mnt = get_maintenance_kpis(con, d_start, d_end, sel_line)

tab1, tab2, tab3, tab4 = st.tabs([
    "👔 Onglet 1 : COO / Stratégique",
    "🔧 Onglet 2 : Maintenance & Fiabilité",
    "🚀 Onglet 3 : Simulateur What-If €",
    "🛡️ Onglet 4 : Confiance (DQ & 0-PII)",
])

with tab1:
    if pd.isna(coo["weighted_oee_pct"]):
        st.warning("Aucun enregistrement ne correspond aux filtres sélectionnés.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("TRS Pondéré Usine", f"{coo['weighted_oee_pct']:.2f}%", delta=f"{coo['weighted_oee_pct'] - 85.0:+.2f} pt vs 85% WCM")
        c2.metric("Unités Embouteillées", f"{int(coo['bottled_units']):,}")
        c3.metric("Taux de Rebuts", f"{coo['reject_pct']:.2f}%", delta=f"{coo['reject_pct'] - 2.0:+.2f} pt vs 2%", delta_color="inverse")
        c4.metric("Pertes Rebuts + Arrêts", f"€{coo['total_loss_eur']:,.0f}")

        roll_df = get_rolling_oee_df(con, d_start, d_end, sel_line)
        fig_oee = build_oee_trend_chart(roll_df, title=f"TRS Glissant 7j ({sel_line} · {d_start} → {d_end})")
        fig_oee.add_hline(y=85.0, line_dash="dash", line_color="#B91C1C", annotation_text="Cible 85% WCM")
        st.plotly_chart(fig_oee, use_container_width=True)

        st.subheader("📋 File d'Exceptions Actionnable (Triée par Perte €)")
        render_exception_sparkbar_table(get_exception_table_df(con, d_start, d_end, sel_line), lang="fr")

with tab2:
    if int(mnt["unplanned_count"]) == 0:
        st.warning("Aucun arrêt imprévu ne correspond aux filtres sélectionnés.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Arrêts Imprévus", f"{int(mnt['unplanned_count']):,}")
        m2.metric("MTTR Usine", f"{mnt['mttr_min']:.1f} min", delta=f"{mnt['mttr_min'] - 60.0:+.1f} min vs 60m", delta_color="inverse")
        m3.metric("MTBF", f"{mnt['mtbf_hrs']:.2f} h")
        m4.metric("Coût Arrêts Imprévus", f"€{mnt['downtime_cost_eur']:,.0f}")

        col_l, col_r = st.columns(2)
        pareto_df = get_stoppage_pareto_df(con, d_start, d_end, sel_line)
        fig_p = build_pareto_chart(
            pareto_df,
            color_map={"Unplanned": "#B91C1C", "Preventive": "#64748B", "Corrective": "#D97706"},
            title="Pareto des Causes Racines d'Arrêts (Minutes)",
        )
        col_l.plotly_chart(fig_p, use_container_width=True)

        tel_df = get_telemetry_scatter_df(con, d_start, d_end, sel_line)
        if not tel_df.empty:
            fig_t = build_telemetry_scatter(tel_df, title="Télémétrie 15 min : Falaise Thermique à 150k Cycles")
            fig_t.add_vline(x=150.0, line_dash="dash", line_color="#B91C1C", annotation_text="Seuil 150k")
            col_r.plotly_chart(fig_t, use_container_width=True)

with tab3:
    s_l, s_r = st.columns(2)
    r_pct = s_l.slider("🔄 Réallocation S3 GLASS_075 (%)", 0, 100, 80, 10, key="s5_realloc_fr")
    v_pct = s_r.slider("🔧 Remplacement Préventif Vannes 150k (%)", 0, 100, 90, 10, key="s5_valve_fr")
    sim = compute_whatif_scenario(con, r_pct, v_pct)
    w1, w2, w3 = st.columns(3)
    w1.metric("TRS Usine Projeté", f"{sim['sim_oee_pct']:.2f}%", delta=f"{sim['oee_gain_pp']:+.2f} pt vs {sim['base_oee_pct']:.2f}%")
    w2.metric("Taux de Rebuts Projeté", f"{sim['sim_reject_pct']:.2f}%", delta=f"{sim['sim_reject_pct'] - sim['base_reject_pct']:+.2f} pt", delta_color="inverse")
    w3.metric("Impact Cash Net Annualisé", f"+€{sim['annualized_cash_eur']:,.0f} / an", delta=f"€{sim['saved_60d_eur']:,.0f} / 60j")

with tab4:
    pii_hits, quar_summary, quar_total = get_quarantine_and_pii_audit(con, quar_path)
    q1, q2 = st.columns(2)
    q1.metric("Anomalies en Quarantaine (Lab 04)", f"{quar_total:,}")
    q2.metric("Colonnes PII Interdites en Gold", int(len(pii_hits)))
    if pii_hits.empty:
        st.success("✅ VALIDÉ — Zéro colonne PII interdite dans le schéma Gold DuckDB.")
    if not quar_summary.empty:
        st.dataframe(quar_summary, use_container_width=True, hide_index=True)
