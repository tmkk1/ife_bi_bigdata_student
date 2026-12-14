"""Lab 08 & Capstone — Zero-Install DuckDB BI Studio (Builder + Presentation Mode).

Launch via Jupyter notebook (1-click) or directly:
    streamlit run lab08_bi_studio.py -- --lang en
    streamlit run lab08_bi_studio.py -- --lang fr

Connects read-only per query (zero DuckDB file locks!) to `europack_lab07.duckdb`
or ANY student squad Capstone `.duckdb` database (Cases 1–3).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
import uuid
from pathlib import Path
from typing import Any
import pandas as pd
import streamlit as st

from bi_studio_engine import (
    COUNT_AGGS,
    FORMAT_LABELS,
    build_tile_figure,
    compute_kpi_card,
    discover_duckdb_files,
    get_db_catalog,
    load_source_df,
    render_sparkbar_table,
)

LAB_DIR = Path(__file__).resolve().parent
DASH_DIR = LAB_DIR / "dashboards"
SAVED_DIR = LAB_DIR / "saved_dashboards"
SAVED_DIR.mkdir(parents=True, exist_ok=True)


def _parse_default_lang() -> str:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--lang", choices=["en", "fr"], default="en")
    args, _ = parser.parse_known_args(sys.argv[1:])
    return args.lang


DEFAULT_LANG = _parse_default_lang()

st.set_page_config(
    page_title="DuckDB BI Studio — Lab 08 & Capstone Dashboard Builder",
    page_icon="📊",
    layout="wide",
)

CHART_TYPES = {
    "bar_h": ("Horizontal Bar", "Barres Horizontales"),
    "bar_v": ("Vertical Column Bar", "Barres Verticales"),
    "pareto": ("80/20 Pareto Combo", "Pareto 80/20 Combiné"),
    "line": ("Trend Line Chart", "Courbe de Tendance"),
    "scatter": ("Scatterplot (+ Threshold)", "Nuage de Points (+ Seuil)"),
    "heatmap": ("2D Matrix Heatmap", "Heatmap 2D"),
    "table": ("Sparkbar Operational Table", "Table Opérationnelle Sparkbars"),
    "pie": ("Pie Chart (Anti-Pattern)", "Camembert (Anti-Pattern)"),
}

TILE_AGG_OPTIONS = ["sum", "mean", "median", "min", "max", "count", "nunique", "raw"]
KPI_SIMPLE_AGGS = ["sum", "mean", "median", "min", "max", "count", "nunique", "first"]
KPI_CALC_MODES = {
    "simple": ("Simple Aggregation (SUM / MEAN / COUNT)", "Agrégation Simple (SUM / MEAN / COUNT)"),
    "ratio": ("Ratio of Sums (SUM(A) / SUM(B))", "Ratio de Sommes (SUM(A) / SUM(B))"),
    "sql_expr": ("Custom DuckDB SQL Measure (Filtered)", "Formule SQL DuckDB (Dynamique)"),
}
RATIO_MULTIPLIERS = {
    100.0: ("× 100 (Percentage %)", "× 100 (Pourcentage %)"),
    1.0: ("× 1 (Raw Ratio — e.g. MTTR, EUR/unit)", "× 1 (Ratio Brut — ex. MTTR, €/unité)"),
    1000.0: ("× 1 000 (Per Thousand)", "× 1 000 (Pour Mille)"),
}
SORT_ORDERS = {
    "desc": ("Descending (Largest first)", "Décroissant (Plus grand d'abord)"),
    "asc": ("Ascending (Smallest first)", "Croissant (Plus petit d'abord)"),
    "none": ("Natural (SQL order)", "Naturel (Ordre SQL)"),
}

UI = {
    "en": {
        "mode_label": "Studio Mode",
        "builder": "🛠️ Builder Mode",
        "present": "🎥 Presentation Mode",
        "db_section": "1. DuckDB Warehouse Connection",
        "db_select": "Select DuckDB File:",
        "db_custom": "Or paste custom .duckdb path:",
        "refresh_btn": "🔄 Refresh DuckDB Views",
        "refresh_ok": "Schema & queries refreshed from DuckDB (zero lock)!",
        "inspect_views": "👁️ Inspect Live Views & Tables",
        "dash_section": "2. Dashboard Workspace",
        "dash_select": "Load Dashboard Template / Saved:",
        "save_name": "Save As Filename:",
        "save_btn": "💾 Save JSON",
        "save_ok": "Saved dashboard to",
        "download_btn": "⬇️ Download JSON (Git)",
        "upload_lbl": "⬆️ Import Dashboard JSON",
        "reset_btn": "↩️ Reset Dashboard",
        "reset_done": "Dashboard restored to clean template state!",
        "filters_section": "3. Global Dashboard Filters",
        "date_lbl": "Date Range:",
        "slicer_lbl": "Filter:",
        "goal_hdr": "🎯 Business Goal & Board Exercise",
        "add_kpi": "➕ Add Hero KPI Card",
        "edit_kpi": "✏️ Edit Hero KPI Cards (Row 1)",
        "add_tile": "➕ Add Chart / Table Tile",
        "edit_tile": "✏️ Edit Tile",
        "empty_tab": "This tab is empty — click **➕ Add Hero KPI Card** or **➕ Add Chart / Table Tile** below to start building!",
        "no_db": "No `.duckdb` file found. Paste the full path to your DuckDB file in the sidebar.",
    },
    "fr": {
        "mode_label": "Mode du Studio",
        "builder": "🛠️ Mode Édition",
        "present": "🎥 Mode Présentation",
        "db_section": "1. Connexion Entrepôt DuckDB",
        "db_select": "Choisir la base DuckDB :",
        "db_custom": "Ou coller un chemin .duckdb :",
        "refresh_btn": "🔄 Rafraîchir les Vues DuckDB",
        "refresh_ok": "Schéma & données rafraîchis depuis DuckDB (zéro verrou) !",
        "inspect_views": "👁️ Inspecter Vues & Tables Live",
        "dash_section": "2. Tableau de Bord",
        "dash_select": "Charger un modèle / sauvegarde :",
        "save_name": "Nom du fichier de sauvegarde :",
        "save_btn": "💾 Enregistrer JSON",
        "save_ok": "Tableau de bord enregistré dans",
        "download_btn": "⬇️ Télécharger JSON (Git)",
        "upload_lbl": "⬆️ Importer un JSON",
        "reset_btn": "↩️ Réinitialiser le Dashboard",
        "reset_done": "Tableau de bord restauré à son état initial !",
        "filters_section": "3. Filtres Globaux",
        "date_lbl": "Plage de dates :",
        "slicer_lbl": "Filtre :",
        "goal_hdr": "🎯 Objectif Métier & Exercice au Tableau",
        "add_kpi": "➕ Ajouter une Carte Hero KPI",
        "edit_kpi": "✏️ Modifier les Cartes Hero KPI (Rangée 1)",
        "add_tile": "➕ Ajouter un Graphique / Table",
        "edit_tile": "✏️ Modifier la Tuile",
        "empty_tab": "Cet onglet est vide — cliquez sur **➕ Ajouter une Carte Hero KPI** ou **➕ Ajouter un Graphique** ci-dessous !",
        "no_db": "Aucun fichier `.duckdb` trouvé. Collez le chemin de votre base dans la barre latérale.",
    },
}


# ---------------------------------------------------------------------------
# 1. Load Available Starter & Saved Dashboards
# ---------------------------------------------------------------------------
def list_dashboards(lang: str) -> list[tuple[str, Path]]:
    items: list[tuple[str, Path]] = []
    if DASH_DIR.exists():
        for p in sorted(DASH_DIR.glob("*.json")):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                lbl = data.get(f"name_{lang}") or data.get("title") or p.stem
            except Exception:
                lbl = p.stem
            items.append((lbl, p))
    if SAVED_DIR.exists():
        for p in sorted(SAVED_DIR.glob("*.json")):
            items.append((f"💾 {p.stem} (Saved)", p))
    return items


def load_dashboard_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _reset_current_dashboard() -> None:
    st.session_state["dashboard"] = load_dashboard_json(Path(st.session_state["selected_dash_path"]))
    st.session_state["widget_epoch"] = st.session_state.get("widget_epoch", 0) + 1


# ---------------------------------------------------------------------------
# 2. Session State Init
# ---------------------------------------------------------------------------
if "studio_lang" not in st.session_state:
    st.session_state["studio_lang"] = DEFAULT_LANG
if "refresh_nonce" not in st.session_state:
    st.session_state["refresh_nonce"] = 0
if "widget_epoch" not in st.session_state:
    st.session_state["widget_epoch"] = 0

lang = st.session_state["studio_lang"]
T = UI[lang]

# ---------------------------------------------------------------------------
# 3. Sidebar: Mode, DuckDB Connection, Dashboard Save/Load & Global Filters
# ---------------------------------------------------------------------------
with st.sidebar:
    lang_sel = st.radio(
        "Language / Langue",
        options=["en", "fr"],
        format_func=lambda x: "🇬🇧 English" if x == "en" else "🇫🇷 Français",
        horizontal=True,
        index=0 if lang == "en" else 1,
        key="lang_radio",
    )
    if lang_sel != lang:
        st.session_state["studio_lang"] = lang_sel
        st.rerun()
    lang = lang_sel
    T = UI[lang]

    mode = st.radio(
        T["mode_label"],
        options=["builder", "present"],
        format_func=lambda m: T[m],
        horizontal=True,
        index=0,
        key="mode_radio",
    )
    is_builder = mode == "builder"

    # --- 1. DuckDB Connection ---
    st.divider()
    st.subheader(T["db_section"])
    db_files = discover_duckdb_files()
    db_labels = [f"{p.parent.parent.name}/{p.name}" for p in db_files]
    active_db_path: Path | None = None
    if db_files:
        sel_idx = st.selectbox(T["db_select"], range(len(db_files)), format_func=lambda i: db_labels[i], key="db_selector")
        active_db_path = db_files[sel_idx]

    if is_builder:
        custom_db_str = st.text_input(T["db_custom"], value="", placeholder="/path/to/my_capstone.duckdb", key="custom_db_input")
        if custom_db_str.strip():
            cand = Path(custom_db_str.strip()).expanduser()
            if cand.exists() and cand.is_file():
                active_db_path = cand
            else:
                st.error(f"File not found: {cand}")

    if active_db_path is None:
        st.error(T["no_db"])
        st.stop()

    db_str = str(active_db_path)

    if st.button(T["refresh_btn"], use_container_width=True, key="refresh_db_btn"):
        st.session_state["refresh_nonce"] += 1
        st.cache_data.clear()
        st.toast(T["refresh_ok"])
        st.rerun()

    catalog = get_db_catalog(db_str, refresh_nonce=st.session_state["refresh_nonce"])
    all_sources = list(catalog.keys())
    view_count = sum(1 for v in catalog.values() if v["type"] == "VIEW")
    table_count = len(catalog) - view_count
    st.caption(f"🦆 `{active_db_path.name}` · {view_count} Views · {table_count} Tables *(read-only, zero lock)*")

    if is_builder:
        with st.expander(T["inspect_views"], expanded=False):
            for s_name, meta in catalog.items():
                icon = "👁️" if meta["type"] == "VIEW" else "🗄️"
                st.markdown(f"**{icon} `{s_name}`**")
                st.caption(", ".join(f"`{c}`" for c in meta["columns"][:12]) + (" ..." if len(meta["columns"]) > 12 else ""))

    # --- 2. Dashboard Workspace (Load / Save / Import / Export JSON) ---
    st.divider()
    st.subheader(T["dash_section"])
    dash_items = list_dashboards(lang)
    dash_labels = [d[0] for d in dash_items]
    dash_paths = [d[1] for d in dash_items]

    if "selected_dash_path" not in st.session_state and dash_paths:
        st.session_state["selected_dash_path"] = str(dash_paths[0])
        st.session_state["dashboard"] = load_dashboard_json(dash_paths[0])

    cur_idx = 0
    for i, p in enumerate(dash_paths):
        if str(p) == st.session_state.get("selected_dash_path"):
            cur_idx = i
            break

    picked_idx = st.selectbox(
        T["dash_select"],
        range(len(dash_labels)),
        format_func=lambda i: dash_labels[i],
        index=cur_idx,
        key="dash_selector",
    )
    if str(dash_paths[picked_idx]) != st.session_state.get("selected_dash_path"):
        st.session_state["selected_dash_path"] = str(dash_paths[picked_idx])
        st.session_state["dashboard"] = load_dashboard_json(dash_paths[picked_idx])
        st.session_state["widget_epoch"] = st.session_state.get("widget_epoch", 0) + 1
        st.rerun()

    dashboard: dict[str, Any] = st.session_state["dashboard"]

    if is_builder:
        default_save = dashboard.get("id", "my_dashboard")
        if default_save.startswith(("01_", "02_", "03_", "04_")):
            default_save = default_save + "_edited"
        save_stem = st.text_input(T["save_name"], value=default_save, key=f"save_name_{st.session_state['widget_epoch']}")
        c_s1, c_s2 = st.columns(2)
        if c_s1.button(T["save_btn"], use_container_width=True, type="primary", key="save_json_btn"):
            clean_stem = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in save_stem.strip()) or "my_dashboard"
            out_file = SAVED_DIR / f"{clean_stem}.json"
            dashboard["id"] = clean_stem
            out_file.write_text(json.dumps(dashboard, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            st.toast(f"✅ {T['save_ok']} saved_dashboards/{clean_stem}.json")
        if c_s2.button(T["reset_btn"], use_container_width=True, key="sidebar_reset_btn"):
            _reset_current_dashboard()
            st.toast(T["reset_done"])
            st.rerun()

        st.download_button(
            T["download_btn"],
            data=json.dumps(dashboard, indent=2, ensure_ascii=False),
            file_name=f"{save_stem or 'dashboard'}.json",
            mime="application/json",
            use_container_width=True,
        )
        uploaded = st.file_uploader(T["upload_lbl"], type=["json"], label_visibility="collapsed")
        if uploaded is not None:
            try:
                loaded_up = json.loads(uploaded.getvalue().decode("utf-8"))
                if "tabs" in loaded_up:
                    st.session_state["dashboard"] = loaded_up
                    st.session_state["widget_epoch"] = st.session_state.get("widget_epoch", 0) + 1
                    st.toast("✅ Imported dashboard JSON!")
                    st.rerun()
            except Exception as exc:
                st.error(f"Invalid dashboard JSON: {exc}")

    # --- 3. Global Dashboard Filters ---
    gf = dashboard.setdefault("global_filters", {"date_col": "", "slicer_col": ""})
    gf_date_col = gf.get("date_col") or ""
    gf_slicer_col = gf.get("slicer_col") or ""

    active_date_range = None
    active_slicer_val = "ALL"

    date_source = next((s for s, m in catalog.items() if gf_date_col and gf_date_col in m["columns"]), None)
    slicer_source = next((s for s, m in catalog.items() if gf_slicer_col and gf_slicer_col in m["columns"]), None)

    if date_source or slicer_source:
        st.divider()
        st.subheader(T["filters_section"])
        if date_source:
            ddf = load_source_df(db_str, date_source, refresh_nonce=st.session_state["refresh_nonce"])
            parsed_d = pd.to_datetime(ddf[gf_date_col], errors="coerce").dropna().dt.date
            if not parsed_d.empty:
                min_d, max_d = parsed_d.min(), parsed_d.max()
                dsel = st.date_input(
                    f"{T['date_lbl']} (`{gf_date_col}`)",
                    value=(min_d, max_d),
                    min_value=min_d,
                    max_value=max_d,
                    key=f"gf_date_{gf_date_col}",
                )
                if isinstance(dsel, tuple) and len(dsel) == 2:
                    active_date_range = (dsel[0], dsel[1])
                elif isinstance(dsel, tuple) and len(dsel) == 1:
                    active_date_range = (dsel[0], dsel[0])
                else:
                    active_date_range = (dsel, dsel)
        if slicer_source:
            sdf = load_source_df(db_str, slicer_source, refresh_nonce=st.session_state["refresh_nonce"])
            opts = ["ALL", *sorted(sdf[gf_slicer_col].dropna().astype(str).unique().tolist())]
            active_slicer_val = st.selectbox(
                f"{T['slicer_lbl']} (`{gf_slicer_col}`)",
                options=opts,
                index=0,
                key=f"gf_slicer_{gf_slicer_col}",
            )


# ---------------------------------------------------------------------------
# 4. Main Canvas Header, Always-Visible Reset Button & Business Goal Banner
# ---------------------------------------------------------------------------
epoch = st.session_state["widget_epoch"]

if is_builder:
    h_l, h_m, h_r = st.columns([2.2, 1.0, 0.75], vertical_alignment="center")
    with h_l:
        st.title(dashboard.get("title", "BI Dashboard"))
        if dashboard.get("subtitle"):
            st.caption(dashboard["subtitle"])
    with h_m:
        with st.expander("✏️ Header & Tabs", expanded=False):
            before_hdr = (
                dashboard.get("title", ""),
                dashboard.get("subtitle", ""),
                gf.get("date_col", ""),
                gf.get("slicer_col", ""),
                [t.get("name", "") for t in dashboard.get("tabs", [])],
            )
            dashboard["title"] = st.text_input("Dashboard Title", value=dashboard.get("title", ""), key=f"hdr_title_{epoch}")
            dashboard["subtitle"] = st.text_input("Subtitle", value=dashboard.get("subtitle", ""), key=f"hdr_sub_{epoch}")
            all_date_cols = sorted({c for m in catalog.values() for c in m["date_cols"]})
            all_cat_cols = sorted({c for m in catalog.values() for c in m["categorical_cols"]})
            d_opts = ["(None)", *all_date_cols]
            s_opts = ["(None)", *all_cat_cols]
            cur_d = gf_date_col if gf_date_col in all_date_cols else "(None)"
            cur_s = gf_slicer_col if gf_slicer_col in all_cat_cols else "(None)"
            new_d = st.selectbox("Global Date Column", d_opts, index=d_opts.index(cur_d), key=f"hdr_dcol_{epoch}")
            new_s = st.selectbox("Global Slicer Column", s_opts, index=s_opts.index(cur_s), key=f"hdr_scol_{epoch}")
            gf["date_col"] = "" if new_d == "(None)" else new_d
            gf["slicer_col"] = "" if new_s == "(None)" else new_s

            st.markdown("**Rename / Manage Tabs**")
            for ti, t_item in enumerate(list(dashboard.get("tabs", []))):
                tc1, tc2 = st.columns([3.2, 0.8], vertical_alignment="center")
                t_item["name"] = tc1.text_input(
                    f"Tab #{ti + 1}",
                    value=t_item.get("name", f"Tab {ti + 1}"),
                    key=f"tab_ren_{epoch}_{ti}",
                    label_visibility="collapsed",
                )
                if len(dashboard.get("tabs", [])) > 1 and tc2.button("🗑", key=f"tab_del_{epoch}_{ti}"):
                    dashboard["tabs"].pop(ti)
                    st.rerun()

            after_hdr = (
                dashboard["title"],
                dashboard["subtitle"],
                gf["date_col"],
                gf["slicer_col"],
                [t.get("name", "") for t in dashboard.get("tabs", [])],
            )
            if after_hdr != before_hdr:
                st.rerun()

            new_tab_name = st.text_input("New Tab Name", value="", placeholder="e.g. 🛡️ Tab 3: Trust Layer", key=f"new_tab_nm_{epoch}")
            if st.button("➕ Add Tab", use_container_width=True, key=f"add_tab_btn_{epoch}") and new_tab_name.strip():
                dashboard["tabs"].append({"name": new_tab_name.strip(), "kpis": [], "tiles": []})
                st.rerun()
    with h_r:
        if st.button(T["reset_btn"], use_container_width=True, key="top_reset_btn"):
            _reset_current_dashboard()
            st.toast(T["reset_done"])
            st.rerun()

    goal_text = dashboard.get(f"business_goal_{lang}") or dashboard.get("business_goal_en")
    if goal_text:
        st.info(f"**{T['goal_hdr']}:** {goal_text}")
else:
    st.title(dashboard.get("title", "BI Dashboard"))
    if dashboard.get("subtitle"):
        st.caption(dashboard["subtitle"])


# ---------------------------------------------------------------------------
# 5. Column Type Helpers (Strict Numeric vs All-Column Filtering)
# ---------------------------------------------------------------------------
def _source_col_lists(source_name: str, custom_sql: str = "") -> tuple[list[str], list[str]]:
    """Return (all_cols, numeric_cols) for a DuckDB View/Table or custom SQL query."""
    if custom_sql and custom_sql.strip():
        try:
            tmp = load_source_df(db_str, source_name, custom_sql, refresh_nonce=st.session_state["refresh_nonce"])
            all_c = list(tmp.columns)
            num_c = [c for c in all_c if pd.api.types.is_numeric_dtype(tmp[c])]
            return all_c, num_c
        except Exception:
            pass
    if source_name in catalog:
        return catalog[source_name]["columns"], catalog[source_name]["numeric_cols"]
    return [], []


# ---------------------------------------------------------------------------
# 6. Immediate-Sync Editors (Mutate + st.rerun() on ANY change -> ZERO 1-click lag!)
# ---------------------------------------------------------------------------
def render_kpi_editor(tab_obj: dict[str, Any], tab_idx: int) -> None:
    kpis: list[dict[str, Any]] = tab_obj.setdefault("kpis", [])
    col_e1, col_e2 = st.columns([1.3, 1.0])
    with col_e1:
        with st.expander(T["edit_kpi"], expanded=False):
            if not kpis:
                st.caption("No KPI cards on this tab yet.")
            changed = False
            for ki, k in enumerate(list(kpis)):
                before = copy.deepcopy(k)
                kp = f"kpi_{epoch}_{tab_idx}_{k.get('id', ki)}"
                st.markdown(f"**KPI #{ki + 1}: `{k.get('label', '')}`**")

                r1c1, r1c2, r1c3 = st.columns([1.2, 1.0, 1.2])
                k["label"] = r1c1.text_input("Label", value=k.get("label", ""), key=f"{kp}_lbl")
                src_idx = all_sources.index(k["source"]) if k.get("source") in all_sources else 0
                k["source"] = r1c2.selectbox("DuckDB View/Table", all_sources, index=src_idx, key=f"{kp}_src")

                cm_keys = list(KPI_CALC_MODES.keys())
                cur_cm = k.get("calc_mode", "simple")
                cm_idx = cm_keys.index(cur_cm) if cur_cm in cm_keys else 0
                k["calc_mode"] = r1c3.selectbox(
                    "Calculation Mode",
                    cm_keys,
                    format_func=lambda m: KPI_CALC_MODES[m][0 if lang == "en" else 1],
                    index=cm_idx,
                    key=f"{kp}_cmode",
                )

                all_cols, num_cols = _source_col_lists(k["source"])

                if k["calc_mode"] == "simple":
                    r2c1, r2c2 = st.columns(2)
                    agg_idx = KPI_SIMPLE_AGGS.index(k["agg"]) if k.get("agg") in KPI_SIMPLE_AGGS else 0
                    k["agg"] = r2c1.selectbox("Aggregation", KPI_SIMPLE_AGGS, index=agg_idx, key=f"{kp}_agg")
                    # Strict type hygiene: COUNT/NUNIQUE allow ALL cols (incl. text!); numeric aggs show numeric cols only!
                    eligible_cols = all_cols if k["agg"] in COUNT_AGGS else (num_cols or all_cols)
                    col_idx = eligible_cols.index(k["metric_col"]) if k.get("metric_col") in eligible_cols else 0
                    k["metric_col"] = r2c2.selectbox("Metric Column", eligible_cols or [""], index=col_idx, key=f"{kp}_col")
                elif k["calc_mode"] == "ratio":
                    r2c1, r2c2, r2c3 = st.columns([1.0, 1.0, 1.1])
                    num_eligible = num_cols or all_cols
                    n_idx = num_eligible.index(k["metric_col"]) if k.get("metric_col") in num_eligible else 0
                    d_idx = num_eligible.index(k.get("denom_col", "")) if k.get("denom_col") in num_eligible else 0
                    k["metric_col"] = r2c1.selectbox("Numerator SUM(A)", num_eligible or [""], index=n_idx, key=f"{kp}_num")
                    k["denom_col"] = r2c2.selectbox("Denominator SUM(B)", num_eligible or [""], index=d_idx, key=f"{kp}_den")
                    mult_keys = list(RATIO_MULTIPLIERS.keys())
                    cur_m = float(k.get("scale", 100.0) or 100.0)
                    m_idx = mult_keys.index(cur_m) if cur_m in mult_keys else 0
                    k["scale"] = r2c3.selectbox(
                        "Result Multiplier",
                        mult_keys,
                        format_func=lambda mv: RATIO_MULTIPLIERS[mv][0 if lang == "en" else 1],
                        index=m_idx,
                        key=f"{kp}_scale",
                    )
                else:
                    k["sql_expr"] = st.text_area(
                        "DuckDB SQL Aggregate Formula (evaluated dynamically on filtered rows)",
                        value=k.get("sql_expr", ""),
                        height=75,
                        key=f"{kp}_sqlexpr",
                        placeholder="e.g. (SUM(operating_time_min)/NULLIF(SUM(planned_time_min),0)) * 100.0",
                    )

                r3c1, r3c2, r3c3, r3c4 = st.columns(4)
                fmt_keys = list(FORMAT_LABELS.keys())
                fmt_idx = fmt_keys.index(k["fmt"]) if k.get("fmt") in fmt_keys else 0
                k["fmt"] = r3c1.selectbox("Number Format", fmt_keys, format_func=lambda x: FORMAT_LABELS[x], index=fmt_idx, key=f"{kp}_fmt")
                pol_opts = ["normal", "inverse", "off"]
                pol_idx = pol_opts.index(k.get("polarity", "normal")) if k.get("polarity") in pol_opts else 0
                k["polarity"] = r3c2.selectbox("IBCS Polarity", pol_opts, index=pol_idx, key=f"{kp}_pol")
                t_val = r3c3.text_input("Target (optional)", value="" if k.get("target") is None else str(k.get("target")), key=f"{kp}_tgt")
                try:
                    k["target"] = float(t_val) if t_val.strip() else None
                except ValueError:
                    k["target"] = None
                k["target_label"] = r3c4.text_input("Target Label", value=k.get("target_label", "Target"), key=f"{kp}_tgtlbl")

                if k != before:
                    changed = True

                if st.button("🗑 Remove KPI", key=f"{kp}_del"):
                    kpis.pop(ki)
                    st.rerun()
                st.divider()

            if changed:
                st.rerun()

    with col_e2:
        if st.button(T["add_kpi"], key=f"kadd_{epoch}_{tab_idx}", use_container_width=True):
            default_src = all_sources[0] if all_sources else ""
            _, num_c = _source_col_lists(default_src)
            default_num = num_c[0] if num_c else ""
            kpis.append(
                {
                    "id": f"k_{uuid.uuid4().hex[:6]}",
                    "label": f"New KPI ({default_num or 'Count'})",
                    "source": default_src,
                    "calc_mode": "simple",
                    "metric_col": default_num,
                    "denom_col": "",
                    "scale": 100.0,
                    "sql_expr": "",
                    "agg": "sum" if default_num else "count",
                    "fmt": "eur" if "eur" in default_num.lower() else ("pct" if "pct" in default_num.lower() else "dec1"),
                    "target": None,
                    "target_label": "Target",
                    "polarity": "normal",
                }
            )
            st.rerun()


def render_tile_editor(tile: dict[str, Any], tab_tiles: list[dict[str, Any]], tile_idx: int, tab_idx: int) -> None:
    before = copy.deepcopy(tile)
    key_p = f"tile_{epoch}_{tab_idx}_{tile.get('id', tile_idx)}"

    with st.expander(f"{T['edit_tile']}: {tile.get('title', 'Tile')[:48]}", expanded=False):
        c1, c2 = st.columns([2.0, 1.0])
        tile["title"] = c1.text_input("Action Title (Slide 7!)", value=tile.get("title", ""), key=f"{key_p}_title")
        ct_keys = list(CHART_TYPES.keys())
        ct_idx = ct_keys.index(tile["chart_type"]) if tile.get("chart_type") in ct_keys else 0
        tile["chart_type"] = c2.selectbox(
            "Chart Geometry",
            ct_keys,
            format_func=lambda k: CHART_TYPES[k][0 if lang == "en" else 1],
            index=ct_idx,
            key=f"{key_p}_ctype",
        )
        tile["subtitle"] = st.text_input("Subtitle / Business Note", value=tile.get("subtitle", ""), key=f"{key_p}_sub")

        d1, d2, d3 = st.columns([1.3, 1.0, 0.8])
        src_idx = all_sources.index(tile["source"]) if tile.get("source") in all_sources else 0
        new_src = d1.selectbox("DuckDB View / Table", all_sources, index=src_idx, key=f"{key_p}_src")
        if new_src != tile.get("source"):
            tile["source"] = new_src
            tile["custom_sql"] = ""
        fmt_keys = list(FORMAT_LABELS.keys())
        fmt_idx = fmt_keys.index(tile.get("fmt", "dec1")) if tile.get("fmt") in fmt_keys else 0
        tile["fmt"] = d2.selectbox("Number Format", fmt_keys, format_func=lambda x: FORMAT_LABELS[x], index=fmt_idx, key=f"{key_p}_fmt")
        tile["width"] = d3.selectbox("Tile Width", ["half", "full"], index=0 if tile.get("width", "half") == "half" else 1, key=f"{key_p}_w")

        all_cols, num_cols = _source_col_lists(tile["source"], tile.get("custom_sql", ""))
        all_opts = ["", *all_cols]

        e1, e2, e3, e4 = st.columns(4)
        a_idx = TILE_AGG_OPTIONS.index(tile.get("agg", "sum")) if tile.get("agg") in TILE_AGG_OPTIONS else 0
        tile["agg"] = e4.selectbox("Aggregation", TILE_AGG_OPTIONS, index=a_idx, key=f"{key_p}_agg")

        # Strict type hygiene: Y metric shows numeric cols only unless COUNT/NUNIQUE or Heatmap/Table!
        if tile["chart_type"] in ("heatmap", "table") or tile["agg"] in COUNT_AGGS:
            y_opts = all_opts
        else:
            y_opts = ["", *(num_cols or all_cols)]

        x_idx = all_opts.index(tile["x_col"]) if tile.get("x_col") in all_opts else 0
        y_idx = y_opts.index(tile["y_col"]) if tile.get("y_col") in y_opts else 0
        c_opts = ["", *(num_cols or all_cols)] if tile["chart_type"] == "heatmap" else all_opts
        c_idx = c_opts.index(tile.get("color_col", "")) if tile.get("color_col", "") in c_opts else 0

        tile["x_col"] = e1.selectbox("X / Category / Time", all_opts, index=x_idx, key=f"{key_p}_x")
        tile["y_col"] = e2.selectbox(
            "Y / Rows (Heatmap)" if tile["chart_type"] == "heatmap" else "Y / Metric",
            y_opts,
            index=y_idx,
            key=f"{key_p}_y",
        )
        tile["color_col"] = e3.selectbox(
            "Cell Metric (Heatmap)" if tile["chart_type"] == "heatmap" else "Color / Series",
            c_opts,
            index=c_idx,
            key=f"{key_p}_c",
        )

        # Contextual Lecture #6 IBCS Controls (show only controls relevant to this chart geometry!)
        ct = tile["chart_type"]
        ctrl_cols = st.columns(4)
        col_i = 0

        if ct in ("bar_h", "bar_v", "pie", "table"):
            cur_sort = tile.get("sort_order")
            if cur_sort not in SORT_ORDERS:
                cur_sort = "desc" if bool(tile.get("sort_desc", True)) else "none"
            s_keys = list(SORT_ORDERS.keys())
            tile["sort_order"] = ctrl_cols[col_i].selectbox(
                "Sort Order",
                s_keys,
                format_func=lambda sk: SORT_ORDERS[sk][0 if lang == "en" else 1],
                index=s_keys.index(cur_sort),
                key=f"{key_p}_sort_order",
            )
            tile["sort_desc"] = tile["sort_order"] == "desc"
            col_i += 1

        if ct in ("bar_h", "bar_v", "line", "pie"):
            pal_opts = ["ibcs", "rainbow"]
            cur_pal = "rainbow" if bool(tile.get("rainbow_mode", False)) else "ibcs"
            chosen_pal = ctrl_cols[col_i].selectbox(
                "Color Palette",
                pal_opts,
                format_func=lambda pv: ("IBCS Calm / Semantic" if pv == "ibcs" else "Rainbow (Anti-Pattern)"),
                index=pal_opts.index(cur_pal),
                key=f"{key_p}_palette",
            )
            tile["rainbow_mode"] = chosen_pal == "rainbow"
            col_i += 1

        if ct in ("bar_h", "bar_v", "pareto", "line", "heatmap", "pie"):
            tile["show_labels"] = ctrl_cols[col_i].checkbox(
                "Direct Data Labels",
                value=bool(tile.get("show_labels", True)),
                key=f"{key_p}_lbl",
            )
            col_i += 1

        if ct in ("bar_h", "bar_v", "line", "scatter"):
            tile["declutter"] = ctrl_cols[min(col_i, 3)].checkbox(
                "Tufte Declutter",
                value=bool(tile.get("declutter", True)),
                key=f"{key_p}_dec",
            )

        if ct == "line":
            tile["direct_end_labels"] = st.checkbox(
                "Direct End-of-Line Labels (replace legend with labels at right end of each line — Slide 7)",
                value=bool(tile.get("direct_end_labels", False)),
                key=f"{key_p}_end",
            )

        f1, f2, f3, f4 = st.columns([1.4, 0.9, 1.1, 0.7])
        if ct in ("bar_h", "bar_v", "line"):
            tile["highlight_val"] = f1.text_input(
                "Highlight 1 Category/Series Red (Rest Gray)",
                value=tile.get("highlight_val", ""),
                placeholder="e.g. S3 | LINE_B | GLASS_075 or LINE_D",
                key=f"{key_p}_hl",
            )
        if ct in ("bar_h", "bar_v", "line", "scatter"):
            ref_str = f2.text_input(
                "Reference Line (e.g. 85 / 150)",
                value="" if tile.get("ref_line") is None else str(tile.get("ref_line")),
                key=f"{key_p}_ref",
            )
            try:
                tile["ref_line"] = float(ref_str) if ref_str.strip() else None
            except ValueError:
                tile["ref_line"] = None
            tile["ref_label"] = f3.text_input("Reference Label", value=tile.get("ref_label", "Target"), key=f"{key_p}_reflbl")
        if ct in ("bar_h", "bar_v", "pareto", "pie", "table"):
            tile["top_n"] = int(f4.number_input("Top N (0=All)", min_value=0, max_value=100, value=int(tile.get("top_n", 0) or 0), key=f"{key_p}_topn"))

        if tile["chart_type"] == "table":
            t_c1, t_c2 = st.columns([2.0, 1.0])
            cur_tcols = [c for c in (tile.get("table_cols") or all_cols[:7]) if c in all_cols]
            tile["table_cols"] = t_c1.multiselect("Table Columns", all_cols, default=cur_tcols, key=f"{key_p}_tcols")
            sp_opts = ["", *(num_cols or all_cols)]
            sp_idx = sp_opts.index(tile.get("spark_col", "")) if tile.get("spark_col", "") in sp_opts else 0
            tile["spark_col"] = t_c2.selectbox("Sparkbar Column", sp_opts, index=sp_idx, key=f"{key_p}_spark")

        with st.expander("🔍 Optional Custom Read-Only SQL (Advanced)", expanded=False):
            tile["custom_sql"] = st.text_area(
                "SQL (leave blank to query selected View/Table directly)",
                value=tile.get("custom_sql", ""),
                height=90,
                key=f"{key_p}_sql",
            )

        b1, b2, b3 = st.columns(3)
        if b1.button("⬆️ Move Up", key=f"{key_p}_up", disabled=(tile_idx == 0), use_container_width=True):
            tab_tiles[tile_idx - 1], tab_tiles[tile_idx] = tab_tiles[tile_idx], tab_tiles[tile_idx - 1]
            st.rerun()
        if b2.button("📋 Duplicate", key=f"{key_p}_dup", use_container_width=True):
            dup = copy.deepcopy(tile)
            dup["id"] = f"t_{uuid.uuid4().hex[:6]}"
            dup["title"] = dup.get("title", "") + " (Copy)"
            tab_tiles.insert(tile_idx + 1, dup)
            st.rerun()
        if b3.button("🗑 Delete Tile", key=f"{key_p}_del", use_container_width=True):
            tab_tiles.pop(tile_idx)
            st.rerun()

    # Immediate rerun on ANY change -> eliminates 1-click lag completely!
    if tile != before:
        st.rerun()


# ---------------------------------------------------------------------------
# 7. Render Active Dashboard Tabs (Z-Pattern: Row 1 KPIs -> Row 2/3 Tiles)
# ---------------------------------------------------------------------------
tabs_cfg: list[dict[str, Any]] = dashboard.get("tabs", [])
if not tabs_cfg:
    st.warning("Dashboard has no tabs. Click ↩️ Reset Dashboard or add a tab.")
    st.stop()

st_tabs = st.tabs([t["name"] for t in tabs_cfg])

for tab_idx, (st_tab, tab_obj) in enumerate(zip(st_tabs, tabs_cfg)):
    with st_tab:
        # Per-tab Business Goal & Build-From-Scratch To-Do Checklist (Builder Mode only!)
        if is_builder:
            tab_todo = tab_obj.get(f"todo_{lang}") or tab_obj.get("todo_en")
            if tab_todo:
                with st.expander(
                    "📋 Tab Business Goal & Build-From-Scratch To-Do List"
                    if lang == "en"
                    else "📋 Objectif Métier & Liste des Tâches de cet Onglet",
                    expanded=True,
                ):
                    st.markdown(tab_todo)

        kpis = tab_obj.get("kpis", [])
        tiles = tab_obj.get("tiles", [])

        # --- Row 1: 5-Second KPI Cards ---
        if kpis:
            k_cols = st.columns(len(kpis))
            for col_slot, k_cfg in zip(k_cols, kpis):
                _, fmt_val, delta_str, pol = compute_kpi_card(
                    db_str,
                    k_cfg,
                    gf_date_col,
                    active_date_range,
                    gf_slicer_col,
                    active_slicer_val,
                    refresh_nonce=st.session_state["refresh_nonce"],
                )
                col_slot.metric(
                    label=k_cfg.get("label", "KPI"),
                    value=fmt_val,
                    delta=delta_str,
                    delta_color=pol if pol in ("normal", "inverse", "off") else "normal",
                )

        if is_builder:
            render_kpi_editor(tab_obj, tab_idx)

        if not kpis and not tiles:
            st.info(T["empty_tab"])

        # --- Row 2 & 3: Diagnostic Charts & Sparkbar Tables ---
        i = 0
        while i < len(tiles):
            tile = tiles[i]
            if tile.get("width", "half") == "half" and i + 1 < len(tiles) and tiles[i + 1].get("width", "half") == "half":
                col_l, col_r = st.columns(2, gap="medium")
                pair = [(col_l, i, tiles[i]), (col_r, i + 1, tiles[i + 1])]
                i += 2
            else:
                pair = [(st.container(), i, tile)]
                i += 1

            for container, t_idx, t_obj in pair:
                with container:
                    fig, t_df, err = build_tile_figure(
                        db_str,
                        t_obj,
                        date_col=gf_date_col,
                        date_range=active_date_range,
                        slicer_col=gf_slicer_col,
                        slicer_val=active_slicer_val,
                        refresh_nonce=st.session_state["refresh_nonce"],
                    )
                    if err:
                        st.warning(f"**{t_obj.get('title', 'Tile')}:** {err}")
                    elif t_obj.get("chart_type") == "table":
                        st.markdown(f"#### {t_obj.get('title', 'Table')}")
                        if t_obj.get("subtitle"):
                            st.caption(t_obj["subtitle"])
                        render_sparkbar_table(t_df, t_obj)
                    elif fig is not None:
                        # Fresh deterministic chart key on geometry/style changes prevents Plotly.js blanking!
                        sig = hashlib.md5(
                            json.dumps(t_obj, sort_keys=True, default=str).encode("utf-8")
                        ).hexdigest()[:10]
                        st.plotly_chart(
                            fig,
                            use_container_width=True,
                            theme="streamlit",
                            key=f"plt_{epoch}_{tab_idx}_{t_idx}_{sig}",
                        )

                    if is_builder:
                        render_tile_editor(t_obj, tiles, t_idx, tab_idx)

        if is_builder:
            st.divider()
            if st.button(T["add_tile"], key=f"add_tile_btn_{epoch}_{tab_idx}", type="primary"):
                def_src = all_sources[0] if all_sources else ""
                all_c, num_c = _source_col_lists(def_src)
                def_cat = catalog[def_src]["categorical_cols"][0] if def_src in catalog and catalog[def_src]["categorical_cols"] else (all_c[0] if all_c else "")
                def_num = num_c[0] if num_c else (all_c[0] if all_c else "")
                tiles.append(
                    {
                        "id": f"t_{uuid.uuid4().hex[:6]}",
                        "width": "half",
                        "chart_type": "bar_h",
                        "title": f"New Chart: {def_num} by {def_cat}",
                        "subtitle": "Click ✏️ Edit Tile below to configure columns, format, labels & Action Title",
                        "source": def_src,
                        "custom_sql": "",
                        "x_col": def_cat,
                        "y_col": def_num,
                        "color_col": "",
                        "agg": "sum" if def_num in num_c else "count",
                        "fmt": "eur" if "eur" in def_num.lower() else ("pct" if "pct" in def_num.lower() else "dec1"),
                        "show_labels": True,
                        "sort_desc": True,
                        "declutter": True,
                        "rainbow_mode": False,
                        "highlight_val": "",
                        "ref_line": None,
                        "ref_label": "Target",
                        "zero_baseline": True,
                        "top_n": 10,
                        "direct_end_labels": False,
                    }
                )
                st.rerun()
