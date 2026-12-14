"""Lab 09 — EuroPack 5-Step Multipage Streamlit Cockpit Studio.

Launch once via Jupyter notebook (1-click) or directly:
    streamlit run lab09_studio.py -- --lang en
    streamlit run lab09_studio.py -- --lang fr

Each step is a tiny ~40-line file under steps_en/ (or steps_fr/).
Edit a step file in VS Code, press Cmd+S / Ctrl+S, and watch the live app update!
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
import streamlit as st

LAB_DIR = Path(__file__).resolve().parent


def _parse_default_lang() -> str:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--lang", choices=["en", "fr"], default="en")
    args, _ = parser.parse_known_args(sys.argv[1:])
    return args.lang


DEFAULT_LANG = _parse_default_lang()

st.set_page_config(
    page_title="Lab 09 — EuroPack Streamlit Cockpit Studio",
    page_icon="🍾",
    layout="wide",
)

if "lab09_lang" not in st.session_state:
    st.session_state["lab09_lang"] = DEFAULT_LANG

with st.sidebar:
    lang = st.radio(
        "Language / Langue",
        options=["en", "fr"],
        format_func=lambda x: "🇬🇧 English" if x == "en" else "🇫🇷 Français",
        horizontal=True,
        index=0 if st.session_state["lab09_lang"] == "en" else 1,
    )
    st.session_state["lab09_lang"] = lang

if lang == "en":
    steps_dir = LAB_DIR / "steps_en"
    pages = [
        st.Page(str(steps_dir / "step1_5sec_kpis.py"), title="Step 1 · 5-Second KPIs & Polarity", icon="1️⃣"),
        st.Page(str(steps_dir / "step2_multitrack_charts.py"), title="Step 2 · 3-Track Tabs & IBCS Charts", icon="2️⃣"),
        st.Page(str(steps_dir / "step3_filters_drillthrough.py"), title="Step 3 · Filters & Sparkbar Table", icon="3️⃣"),
        st.Page(str(steps_dir / "step4_whatif_simulator.py"), title="Step 4 · What-If EUR ROI Simulator", icon="4️⃣"),
        st.Page(str(steps_dir / "step5_crisis_drill.py"), title="Step 5 · 60-Second Crisis Drill", icon="5️⃣"),
    ]
else:
    steps_dir = LAB_DIR / "steps_fr"
    pages = [
        st.Page(str(steps_dir / "step1_5sec_kpis.py"), title="Étape 1 · KPIs 5s & Polarité IBCS", icon="1️⃣"),
        st.Page(str(steps_dir / "step2_multitrack_charts.py"), title="Étape 2 · 3 Pistes & Graphiques IBCS", icon="2️⃣"),
        st.Page(str(steps_dir / "step3_filters_drillthrough.py"), title="Étape 3 · Filtres & Table Sparkbars", icon="3️⃣"),
        st.Page(str(steps_dir / "step4_whatif_simulator.py"), title="Étape 4 · Simulateur What-If ROI €", icon="4️⃣"),
        st.Page(str(steps_dir / "step5_crisis_drill.py"), title="Étape 5 · Test de Crise 60 Secondes", icon="5️⃣"),
    ]

nav = st.navigation(pages)
nav.run()
