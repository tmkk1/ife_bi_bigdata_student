"""Étape 1 — Zone 5 Secondes & Polarité IBCS (Cours #6 Slides 5, 20 & 24).

Ouvrez ce fichier dans VS Code, effectuez les 3 petites modifications TODO,
appuyez sur Enregistrer (Cmd+S / Ctrl+S) et observez la mise à jour en direct !
"""
import streamlit as st
from bi_helpers import get_coo_kpis, get_date_bounds, get_db, get_maintenance_kpis

con, db_path, _ = get_db()
min_d, max_d = get_date_bounds(con)
coo = get_coo_kpis(con, min_d, max_d, "ALL")
mnt = get_maintenance_kpis(con, min_d, max_d, "ALL")

st.title("1️⃣ Étape 1 : La Zone des 5 Secondes & Polarité IBCS")
st.info(
    "**🎯 Objectif Métier (COO & Responsable Maintenance) :** Lorsqu'un dirigeant ouvre son cockpit lundi à 8h00, "
    "il doit évaluer la santé de l'usine et repérer les alertes critiques en **moins de 5 secondes** — sans être "
    "trompé par un badge vert/rouge inversé !\n\n"
    "**🧑‍🏫 Exercice au Tableau (`steps_fr/step1_5sec_kpis.py`) :**\n"
    "1. Rassemblez les **4 KPIs COO** sur UNE seule ligne en Z (`st.columns(4)` au lieu de 2).\n"
    "2. Corrigez le **piège de polarité IBCS** (`delta_color=\"inverse\"`) sur le **Taux de Rebuts** (`+0,28 pt` au-dessus de 2 % est **ROUGE**, pas vert !).\n"
    "3. Corrigez le même **piège de polarité IBCS** sur la **MTTR Usine** (`+45,5 min` au-dessus de 60 min est **ROUGE** !)."
)

st.subheader("👔 Piste A (COO) — Pouls Exécutif en 5 Secondes")

# TODO (Ex 1.1) : Remplacez st.columns(2) -> st.columns(4) pour aligner les 4 KPIs sur 1 ligne !
cols = st.columns(2)

cols[0].metric(
    "TRS Pondéré Usine",
    f"{coo['weighted_oee_pct']:.2f}%",
    delta=f"{coo['weighted_oee_pct'] - 85.0:+.2f} pt vs 85% WCM",
    delta_color="normal",
)
cols[1].metric(
    "Volume Embouteillé",
    f"{coo['bottled_units'] / 1e6:.2f}M unités",
)

c_rej = cols[2] if len(cols) >= 4 else cols[0]
c_loss = cols[3] if len(cols) >= 4 else cols[1]

# TODO (Ex 1.2) : Un taux de rebut en hausse est MAUVAIS ! Changez delta_color="normal" -> "inverse"
c_rej.metric(
    "Taux de Rebuts",
    f"{coo['reject_pct']:.2f}%",
    delta=f"{coo['reject_pct'] - 2.0:+.2f} pt vs Seuil 2%",
    delta_color="normal",
)
c_loss.metric(
    "Pertes 60j (Rebuts + Arrêts)",
    f"€{coo['total_loss_eur']:,.0f}",
)

st.divider()
st.subheader("🔧 Piste B (Responsable Maintenance) — Pouls Fiabilité")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Arrêts Imprévus", f"{int(mnt['unplanned_count']):,}")

# TODO (Ex 1.3) : Une MTTR > 60 min est MAUVAISE ! Changez delta_color="normal" -> "inverse"
m2.metric(
    "MTTR Usine",
    f"{mnt['mttr_min']:.1f} min",
    delta=f"{mnt['mttr_min'] - 60.0:+.1f} min vs Cible 60m",
    delta_color="normal",
)
m3.metric("MTBF Usine", f"{mnt['mtbf_hrs']:.2f} h")
m4.metric("Coût des Arrêts Imprévus", f"€{mnt['downtime_cost_eur']:,.0f}")
