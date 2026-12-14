"""Zero-Lock DuckDB + IBCS Plotly BI Studio Engine (Lab 08 & Capstone Projects).

Key design principles:
1. Zero-Lock DuckDB Access: Every query opens DuckDB read-only, fetches results,
   and closes immediately (~10ms). Students can edit `CREATE OR REPLACE VIEW`
   live in DuckDB Visual SQL Console (localhost:4213), click "Refresh Views"
   here, and iterate smoothly (imitating the BigQuery <-> Data Studio loop).
2. Universal Across ALL Case Studies (EuroPack, SmartPress, DataCo, Nexis):
   KPI cards support three standard BI calculation modes:
     - Simple Aggregation (`sum`, `mean`, `median`, `min`, `max`, `count`, `nunique`)
     - Ratio of Sums (`SUM(num) / SUM(den) * scale`) for non-additive rates/margins
     - Custom DuckDB SQL Expression (e.g., 3-factor weighted OEE), dynamically filtered!
3. 100% Lecture #6 Visual Ergonomics: Direct data labels, European `1 234 €`
   formatting, 85%/150k reference lines, 80/20 Pareto Combo, 2D Heatmap with
   numbers inside tiles, Calm Gray + 1 Red Highlight, Direct End-of-Line Labels,
   Action Titles, IBCS KPI Polarity, and Sparkbar Tables.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any
import duckdb
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

LAB_DIR = Path(__file__).resolve().parent

CALM_GRAY = "#CBD5E1"
MUTED_SLATE = "#94A3B8"
DARK_SLATE = "#334155"
ALERT_RED = "#DC2626"
DEEP_RED = "#B91C1C"
AMBER = "#D97706"

SEMANTIC_STATUS_COLORS = {
    "Unplanned": "#B91C1C",
    "Preventive": "#64748B",
    "Corrective": "#D97706",
    "High Wear (>150k)": "#DC2626",
    "Normal (<=150k)": "#94A3B8",
}

RAINBOW_CLUTTER = [
    "#FF0055", "#FF8800", "#FFD500", "#00CC44", "#00AEEF",
    "#6633FF", "#FF33CC", "#00DDAA", "#AA4400", "#88CC00",
]

CALM_MULTI_PALETTE = ["#64748B", "#94A3B8", "#475569", "#CBD5E1", "#334155", "#0EA5E9"]

NUMERIC_AGGS = ("sum", "mean", "median", "min", "max")
COUNT_AGGS = ("count", "nunique")


# ---------------------------------------------------------------------------
# 1. Workspace & Zero-Lock DuckDB Discovery / Query Helpers
# ---------------------------------------------------------------------------
def resolve_repo_root() -> Path:
    for cand in [LAB_DIR, *LAB_DIR.parents]:
        if (cand / "03_labs_student_starters").exists():
            return cand
    raise FileNotFoundError(f"Could not locate 03_labs_student_starters above {LAB_DIR}")


def discover_duckdb_files() -> list[Path]:
    root = resolve_repo_root()
    found: list[Path] = []
    seen: set[Path] = set()
    for base in (
        root / "03_labs_student_starters" / "sandbox_outputs",
        root / "05_case_studies_reference_solutions",
    ):
        if not base.exists():
            continue
        for p in sorted(base.rglob("*.duckdb")):
            rp = p.resolve()
            if rp not in seen and p.is_file() and p.stat().st_size > 0:
                seen.add(rp)
                found.append(p)
    found.sort(key=lambda p: (0 if p.name == "europack_lab07.duckdb" else 1, str(p)))
    return found


def query_duckdb(db_path: str, sql: str) -> pd.DataFrame:
    con = duckdb.connect(db_path, read_only=True)
    try:
        return con.execute(sql).df()
    finally:
        con.close()


@st.cache_data(show_spinner=False, ttl=300)
def get_db_catalog(db_path: str, refresh_nonce: int = 0) -> dict[str, dict[str, Any]]:
    _ = refresh_nonce
    con = duckdb.connect(db_path, read_only=True)
    try:
        objs = con.execute(
            """
            SELECT table_name, table_type
            FROM information_schema.tables
            WHERE table_catalog = current_database()
              AND table_schema = 'main'
            ORDER BY CASE WHEN table_type = 'VIEW' THEN 0 ELSE 1 END, table_name
            """
        ).fetchall()
        catalog: dict[str, dict[str, Any]] = {}
        for name, ttype in objs:
            cols_info = con.execute(
                """
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_catalog = current_database()
                  AND table_schema = 'main'
                  AND table_name = ?
                ORDER BY ordinal_position
                """,
                [name],
            ).fetchall()
            cols = [c[0] for c in cols_info]
            dtypes = {c[0]: str(c[1]).upper() for c in cols_info}
            num_cols = [
                c for c, dt in dtypes.items()
                if any(k in dt for k in ("INT", "DOUBLE", "FLOAT", "DECIMAL", "NUMERIC", "BIGINT", "HUGEINT"))
            ]
            date_cols = [c for c, dt in dtypes.items() if any(k in dt for k in ("DATE", "TIME"))]
            cat_cols = [c for c in cols if c not in num_cols]
            catalog[name] = {
                "type": ttype,
                "columns": cols,
                "dtypes": dtypes,
                "numeric_cols": num_cols,
                "date_cols": date_cols,
                "categorical_cols": cat_cols,
            }
        return catalog
    finally:
        con.close()


@st.cache_data(show_spinner=False, ttl=300)
def load_source_df(
    db_path: str,
    source_name: str,
    custom_sql: str = "",
    refresh_nonce: int = 0,
    max_rows: int = 50000,
) -> pd.DataFrame:
    _ = refresh_nonce
    if custom_sql and custom_sql.strip():
        sql_clean = custom_sql.strip().rstrip(";")
        if not sql_clean.upper().lstrip().startswith(("SELECT", "WITH")):
            raise ValueError("Custom source SQL must start with SELECT or WITH (read-only).")
        return query_duckdb(db_path, sql_clean)

    safe_ident = '"' + source_name.replace('"', '""') + '"'
    con = duckdb.connect(db_path, read_only=True)
    try:
        cnt = con.execute(f"SELECT COUNT(*) FROM {safe_ident}").fetchone()[0]
        if cnt > max_rows:
            return con.execute(
                f"SELECT * FROM {safe_ident} USING SAMPLE reservoir({max_rows} ROWS) REPEATABLE (42)"
            ).df()
        return con.execute(f"SELECT * FROM {safe_ident}").df()
    finally:
        con.close()


# ---------------------------------------------------------------------------
# 2. European Number Formatting (`1 234 €`, `81k €`, `71.9%`, `12 030`)
# ---------------------------------------------------------------------------
FORMAT_LABELS = {
    "eur": "Euro (1 234 €)",
    "eur_k": "Compact Euro (81k €)",
    "pct": "Percent (71.9%)",
    "int": "Integer (12 030)",
    "dec1": "Decimal 1 (105.5)",
    "dec2": "Decimal 2 (25.26)",
    "min": "Minutes (105.5 min)",
    "hrs": "Hours (25.3 h)",
    "raw": "Raw / Unformatted",
}


def format_value(val: Any, fmt: str = "dec1") -> str:
    if val is None or (isinstance(val, float) and (np.isnan(val) or np.isinf(val))):
        return "—"
    try:
        num = float(val)
    except (TypeError, ValueError):
        return str(val)

    def _space_int(x: float) -> str:
        return f"{x:,.0f}".replace(",", "\u00a0")

    def _space_dec(x: float, d: int) -> str:
        return f"{x:,.{d}f}".replace(",", "\u00a0")

    if fmt == "eur":
        return f"{_space_int(num)}\u00a0€"
    if fmt == "eur_k":
        if abs(num) >= 1_000_000:
            return f"{num / 1e6:.2f}M\u00a0€"
        if abs(num) >= 1_000:
            return f"{num / 1e3:.1f}k\u00a0€"
        return f"{_space_int(num)}\u00a0€"
    if fmt == "pct":
        return f"{num:.2f}%"
    if fmt == "int":
        return _space_int(num)
    if fmt == "dec1":
        return _space_dec(num, 1)
    if fmt == "dec2":
        return _space_dec(num, 2)
    if fmt == "min":
        return f"{_space_dec(num, 1)}\u00a0min"
    if fmt == "hrs":
        return f"{_space_dec(num, 2)}\u00a0h"
    return f"{num:,.2f}"


def _plotly_axis_format(fmt: str) -> dict[str, Any]:
    if fmt == "eur":
        return {"tickformat": ",.0f", "ticksuffix": " €"}
    if fmt == "eur_k":
        return {"tickformat": "~s", "ticksuffix": " €"}
    if fmt == "pct":
        return {"tickformat": ".0f", "ticksuffix": "%"}
    if fmt == "int":
        return {"tickformat": ",.0f"}
    if fmt == "dec1":
        return {"tickformat": ",.1f"}
    if fmt == "dec2":
        return {"tickformat": ",.2f"}
    if fmt == "min":
        return {"tickformat": ",.0f", "ticksuffix": " min"}
    if fmt == "hrs":
        return {"tickformat": ",.1f", "ticksuffix": " h"}
    return {}


# ---------------------------------------------------------------------------
# 3. Global Filter Application (Date Range + Categorical Slicer)
# ---------------------------------------------------------------------------
def apply_global_filters(
    df: pd.DataFrame,
    date_col: str | None,
    date_range: tuple[date, date] | None,
    slicer_col: str | None,
    slicer_val: str | None,
) -> pd.DataFrame:
    out = df
    if date_col and date_range and date_col in out.columns:
        d_series = pd.to_datetime(out[date_col], errors="coerce").dt.date
        out = out[(d_series >= date_range[0]) & (d_series <= date_range[1])]
    if slicer_col and slicer_val and slicer_val != "ALL" and slicer_col in out.columns:
        out = out[out[slicer_col].astype(str) == str(slicer_val)]
    return out


# ---------------------------------------------------------------------------
# 4. Row 1: Universal 5-Second KPI Metric Calculator
# ---------------------------------------------------------------------------
def compute_kpi_card(
    db_path: str,
    kpi_cfg: dict[str, Any],
    date_col: str | None,
    date_range: tuple[date, date] | None,
    slicer_col: str | None,
    slicer_val: str | None,
    refresh_nonce: int = 0,
) -> tuple[float | None, str, str | None, str]:
    """Compute a KPI card cleanly across ANY DuckDB schema using 3 universal modes:
      - 'simple': Standard aggregation (SUM/MEAN/MEDIAN/MIN/MAX on numeric; COUNT/NUNIQUE on ANY col!)
      - 'ratio':  Ratio-of-Sums = SUM(metric_col) / SUM(denom_col) * scale (Reject %, Scrap %, Margin %, OTIF %)
      - 'sql_expr': Parameterized DuckDB SQL expression evaluated on the filtered source DataFrame!
    """
    try:
        df = load_source_df(
            db_path,
            kpi_cfg.get("source", ""),
            kpi_cfg.get("custom_sql", ""),
            refresh_nonce=refresh_nonce,
        )
    except Exception:
        return None, "SQL Error", None, "off"

    df = apply_global_filters(df, date_col, date_range, slicer_col, slicer_val)
    if df.empty:
        return None, "No data", None, "off"

    calc_mode = kpi_cfg.get("calc_mode", "simple")
    agg = kpi_cfg.get("agg", "sum")
    col = kpi_cfg.get("metric_col", "")
    denom_col = kpi_cfg.get("denom_col", "")
    scale = float(kpi_cfg.get("scale", 100.0) or 100.0)
    sql_expr = (kpi_cfg.get("sql_expr") or "").strip()
    fmt = kpi_cfg.get("fmt", "dec1")

    val: float | None = None

    if calc_mode == "ratio":
        if col in df.columns and denom_col in df.columns:
            num_sum = float(pd.to_numeric(df[col], errors="coerce").sum())
            den_sum = float(pd.to_numeric(df[denom_col], errors="coerce").sum())
            if den_sum != 0:
                val = (num_sum / den_sum) * scale
    elif calc_mode == "sql_expr" and sql_expr:
        try:
            # Evaluate user's DuckDB aggregate expression dynamically over the filtered slice!
            mem = duckdb.connect(":memory:")
            try:
                mem.register("_filtered_src", df)
                res = mem.execute(f"SELECT ({sql_expr}) AS val FROM _filtered_src").fetchone()
                if res and res[0] is not None:
                    val = float(res[0])
            finally:
                mem.close()
        except Exception:
            return None, "Formula Err", None, "off"
    else:
        # Simple aggregation mode — handle COUNT / NUNIQUE on ANY column (including text!) first
        if agg == "count":
            val = float(df[col].notna().sum()) if col in df.columns else float(len(df))
        elif agg == "nunique":
            val = float(df[col].nunique(dropna=True)) if col in df.columns else 0.0
        elif col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce").dropna()
            if not s.empty:
                if agg == "sum":
                    val = float(s.sum())
                elif agg == "mean":
                    val = float(s.mean())
                elif agg == "median":
                    val = float(s.median())
                elif agg == "min":
                    val = float(s.min())
                elif agg == "max":
                    val = float(s.max())
                elif agg == "first":
                    val = float(s.iloc[0])

    if val is None or (isinstance(val, float) and (np.isnan(val) or np.isinf(val))):
        return None, "—", None, "off"

    formatted = format_value(val, fmt)
    target = kpi_cfg.get("target")
    target_label = kpi_cfg.get("target_label", "Target")
    polarity = kpi_cfg.get("polarity", "normal")

    delta_str = None
    if target is not None and str(target).strip() != "":
        try:
            t_num = float(target)
            diff = val - t_num
            unit = " pp" if fmt == "pct" else (" min" if fmt == "min" else (" €" if fmt in ("eur", "eur_k") else ""))
            delta_str = f"{diff:+.2f}{unit} vs {target_label}" if fmt == "pct" else f"{diff:+.1f}{unit} vs {target_label}"
        except ValueError:
            delta_str = None

    return val, formatted, delta_str, polarity


# ---------------------------------------------------------------------------
# 5. Row 2 & 3: Publication-Grade Lecture #6 Visual Builders
# ---------------------------------------------------------------------------
def _aggregate_frame(
    df: pd.DataFrame,
    group_cols: list[str],
    y_col: str,
    agg: str,
) -> pd.DataFrame:
    if agg == "raw" or not group_cols or y_col not in df.columns:
        return df.copy()

    valid_groups = [c for c in group_cols if c and c in df.columns]
    if not valid_groups:
        return df.copy()

    if agg == "count":
        out = df.groupby(valid_groups, as_index=False, dropna=False)[y_col].count()
        return out
    if agg == "nunique":
        out = df.groupby(valid_groups, as_index=False, dropna=False)[y_col].nunique()
        return out

    tmp = df.copy()
    tmp[y_col] = pd.to_numeric(tmp[y_col], errors="coerce")
    agg_fn = agg if agg in NUMERIC_AGGS else "sum"
    return tmp.groupby(valid_groups, as_index=False, dropna=False).agg({y_col: agg_fn})


def build_tile_figure(
    db_path: str,
    tile: dict[str, Any],
    date_col: str | None = None,
    date_range: tuple[date, date] | None = None,
    slicer_col: str | None = None,
    slicer_val: str | None = None,
    refresh_nonce: int = 0,
) -> tuple[go.Figure | None, pd.DataFrame, str | None]:
    """Build an IBCS/Tufte Plotly figure (or DataFrame for table tiles) safely."""
    try:
        df = load_source_df(
            db_path,
            tile.get("source", ""),
            tile.get("custom_sql", ""),
            refresh_nonce=refresh_nonce,
        )
    except Exception as exc:
        return None, pd.DataFrame(), f"Query error: {exc}"

    df = apply_global_filters(df, date_col, date_range, slicer_col, slicer_val)
    if df.empty:
        return None, df, "No rows match the active global filter."

    chart_type = tile.get("chart_type", "bar_h")
    x_col = tile.get("x_col", "")
    y_col = tile.get("y_col", "")
    color_col = tile.get("color_col") or ""
    agg = tile.get("agg", "sum")
    fmt = tile.get("fmt", "dec1")
    title = tile.get("title", "Untitled Chart")
    subtitle = tile.get("subtitle", "")
    show_labels = bool(tile.get("show_labels", True))
    # Support explicit sort_order ('desc' | 'asc' | 'none') with backward compatibility for sort_desc
    sort_order = tile.get("sort_order")
    if sort_order not in ("desc", "asc", "none"):
        sort_order = "desc" if bool(tile.get("sort_desc", True)) else "none"
    declutter = bool(tile.get("declutter", True))
    highlight_val = (tile.get("highlight_val") or "").strip()
    rainbow_mode = bool(tile.get("rainbow_mode", False))
    ref_line = tile.get("ref_line")
    ref_label = tile.get("ref_label", "Target")
    zero_baseline = bool(tile.get("zero_baseline", True))
    top_n = int(tile.get("top_n", 0) or 0)
    direct_end_labels = bool(tile.get("direct_end_labels", False))

    if chart_type == "table":
        return None, df, None

    full_title = f"<b>{title}</b>" + (
        f"<br><span style='font-size:12px;color:#94A3B8'>{subtitle}</span>" if subtitle else ""
    )
    title_cfg = dict(text=full_title, x=0.0, xanchor="left", y=0.96, yanchor="top")
    bg_transparent = "rgba(0,0,0,0)"
    plot_bg = bg_transparent if declutter else "rgba(148,163,184,0.14)"
    grid_subtle = "rgba(148,163,184,0.22)"
    grid_heavy = "rgba(148,163,184,0.55)"
    # Dedicated strip between subtitle (y~0.96) and plot top (y=1.0) -> zero overlap with title OR tilted X labels!
    top_legend = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0.0, title="")

    try:
        # ---- 1. PIE CHART (Crime Scene #1 demo) ----
        if chart_type == "pie":
            if not x_col or not y_col or x_col not in df.columns or y_col not in df.columns:
                return None, df, "Select valid Category (X) and Metric (Y) columns."
            gdf = _aggregate_frame(df, [x_col], y_col, agg)
            if sort_order == "desc":
                gdf = gdf.sort_values(y_col, ascending=False)
            elif sort_order == "asc":
                gdf = gdf.sort_values(y_col, ascending=True)
            if top_n > 0:
                gdf = gdf.head(top_n)
            fig = px.pie(
                gdf,
                names=x_col,
                values=y_col,
                color_discrete_sequence=RAINBOW_CLUTTER if rainbow_mode else px.colors.qualitative.Set2,
            )
            fig.update_traces(textinfo="percent+label" if show_labels else "none")
            fig.update_layout(
                title=title_cfg,
                paper_bgcolor=bg_transparent,
                plot_bgcolor=bg_transparent,
                legend=top_legend,
                margin=dict(l=16, r=16, t=112, b=24),
                height=445,
            )
            return fig, gdf, None

        # ---- 2. HORIZONTAL OR VERTICAL BAR CHART ----
        if chart_type in ("bar_h", "bar_v"):
            if not x_col or not y_col or x_col not in df.columns or y_col not in df.columns:
                return None, df, "Select valid Category (X) and Metric (Y) columns."
            has_color = bool(color_col and color_col in df.columns)
            group_cols = [x_col] + ([color_col] if has_color and color_col != x_col else [])
            gdf = _aggregate_frame(df, group_cols, y_col, agg)
            gdf[y_col] = pd.to_numeric(gdf[y_col], errors="coerce")
            gdf = gdf.dropna(subset=[y_col])
            if gdf.empty:
                return None, gdf, f"Metric column `{y_col}` has no numeric values for aggregation `{agg}` (use `count` or `nunique` for text columns)."

            if sort_order == "desc":
                order = gdf.groupby(x_col)[y_col].sum().sort_values(ascending=False).index.tolist()
            elif sort_order == "asc":
                order = gdf.groupby(x_col)[y_col].sum().sort_values(ascending=True).index.tolist()
            else:
                order = gdf[x_col].drop_duplicates().tolist()
            if top_n > 0:
                order = order[:top_n]
                gdf = gdf[gdf[x_col].isin(order)].copy()

            gdf["_label"] = gdf[y_col].apply(lambda v: format_value(v, fmt))

            if highlight_val:
                gdf["_hl"] = np.where(gdf[x_col].astype(str) == highlight_val, highlight_val, "Other")
                c_arg = "_hl"
                c_map = {highlight_val: ALERT_RED, "Other": CALM_GRAY}
                c_seq = None
            elif has_color and color_col in gdf.columns:
                c_arg = color_col
                if rainbow_mode:
                    c_map = None
                    c_seq = RAINBOW_CLUTTER
                else:
                    unique_vals = set(gdf[color_col].astype(str).unique())
                    if unique_vals.intersection(SEMANTIC_STATUS_COLORS.keys()):
                        c_map = SEMANTIC_STATUS_COLORS
                        c_seq = None
                    else:
                        c_map = None
                        c_seq = CALM_MULTI_PALETTE
            else:
                # Empty Color / Series -> ALL bars share ONE uniform color!
                c_arg = None
                c_map = None
                c_seq = ["#3B82F6"]

            max_v = float(gdf[y_col].max()) if not gdf.empty else 1.0
            min_v = float(gdf[y_col].min()) if not gdf.empty else 0.0

            if chart_type == "bar_h":
                fig = px.bar(
                    gdf,
                    x=y_col,
                    y=x_col,
                    color=c_arg,
                    color_discrete_map=c_map,
                    color_discrete_sequence=c_seq,
                    orientation="h",
                    text="_label" if show_labels else None,
                    category_orders={x_col: order},
                )
                fig.update_traces(
                    textposition="outside" if show_labels else "none",
                    cliponaxis=False,
                    hovertemplate=f"<b>%{{y}}</b><br>{y_col}: %{{customdata[0]}}<extra></extra>",
                    customdata=gdf[["_label"]].values,
                )
                fig.update_xaxes(
                    **_plotly_axis_format(fmt),
                    title="" if declutter else y_col,
                    showgrid=not declutter,
                    gridcolor=grid_heavy if not declutter else grid_subtle,
                )
                fig.update_yaxes(title="", showgrid=False)
                if zero_baseline and max_v > 0:
                    low_b = min(0.0, min_v * 1.1)
                    fig.update_xaxes(range=[low_b, max_v * (1.26 if show_labels else 1.08)])
                if ref_line is not None and str(ref_line).strip() != "":
                    fig.add_vline(x=float(ref_line), line_dash="dash", line_color=DEEP_RED, annotation_text=ref_label)
            else:
                fig = px.bar(
                    gdf,
                    x=x_col,
                    y=y_col,
                    color=c_arg,
                    color_discrete_map=c_map,
                    color_discrete_sequence=c_seq,
                    orientation="v",
                    text="_label" if show_labels else None,
                    category_orders={x_col: order},
                )
                fig.update_traces(
                    textposition="outside" if show_labels else "none",
                    cliponaxis=False,
                    hovertemplate=f"<b>%{{x}}</b><br>{y_col}: %{{customdata[0]}}<extra></extra>",
                    customdata=gdf[["_label"]].values,
                )
                fig.update_yaxes(
                    **_plotly_axis_format(fmt),
                    title="" if declutter else y_col,
                    showgrid=True,
                    gridcolor=grid_subtle if declutter else grid_heavy,
                )
                fig.update_xaxes(title="", showgrid=not declutter, gridcolor=grid_heavy, tickangle=-35 if len(order) > 5 else 0)
                if zero_baseline and max_v > 0:
                    low_b = min(0.0, min_v * 1.1)
                    fig.update_yaxes(range=[low_b, max_v * (1.22 if show_labels else 1.08)])
                if ref_line is not None and str(ref_line).strip() != "":
                    fig.add_hline(y=float(ref_line), line_dash="dash", line_color=DEEP_RED, annotation_text=ref_label)

            if c_arg is None or highlight_val:
                fig.update_layout(showlegend=False)
                top_m = 82
            else:
                fig.update_layout(legend=top_legend)
                top_m = 114

            fig.update_layout(
                title=title_cfg,
                paper_bgcolor=bg_transparent,
                plot_bgcolor=plot_bg,
                margin=dict(l=16, r=36, t=top_m, b=40),
                height=450,
            )
            return fig, gdf, None

        # ---- 3. 80/20 PARETO COMBO ----
        if chart_type == "pareto":
            if not x_col or not y_col or x_col not in df.columns or y_col not in df.columns:
                return None, df, "Select valid Root Cause (X) and Impact Metric (Y) columns."
            group_cols = [x_col] + ([color_col] if color_col and color_col != x_col and color_col in df.columns else [])
            gdf = _aggregate_frame(df, group_cols, y_col, agg)
            gdf[y_col] = pd.to_numeric(gdf[y_col], errors="coerce")
            gdf = gdf.dropna(subset=[y_col]).sort_values(y_col, ascending=False).reset_index(drop=True)
            if top_n > 0:
                gdf = gdf.head(top_n)
            if gdf.empty:
                return None, gdf, f"Metric column `{y_col}` has no numeric values."

            total = float(gdf[y_col].sum()) or 1.0
            gdf["share_pct"] = gdf[y_col] / total * 100.0
            gdf["cum_pct"] = gdf["share_pct"].cumsum()
            gdf["_label"] = gdf[y_col].apply(lambda v: format_value(v, fmt))

            bar_colors = []
            for idx, row in gdf.iterrows():
                if color_col and color_col in gdf.columns and str(row[color_col]) in SEMANTIC_STATUS_COLORS:
                    bar_colors.append(SEMANTIC_STATUS_COLORS[str(row[color_col])])
                else:
                    prev_cum = float(gdf.loc[idx - 1, "cum_pct"]) if idx > 0 else 0.0
                    bar_colors.append(DEEP_RED if prev_cum < 80.0 else CALM_GRAY)

            fig = make_subplots(specs=[[{"secondary_y": True}]])
            fig.add_trace(
                go.Bar(
                    x=gdf[x_col],
                    y=gdf[y_col],
                    name=y_col,
                    marker_color=bar_colors,
                    text=gdf["_label"] if show_labels else None,
                    textposition="outside",
                    hovertemplate="<b>%{x}</b><br>Value: %{customdata[1]}<br>Share: %{customdata[0]:.1f}%<extra></extra>",
                    customdata=gdf[["share_pct", "_label"]].values,
                ),
                secondary_y=False,
            )
            fig.add_trace(
                go.Scatter(
                    x=gdf[x_col],
                    y=gdf["cum_pct"],
                    name="Cumulative %",
                    mode="lines+markers+text" if show_labels else "lines+markers",
                    line=dict(color="#64748B", width=2.5),
                    marker=dict(size=7, color="#94A3B8"),
                    text=[f"{v:.0f}%" for v in gdf["cum_pct"]] if show_labels else None,
                    textposition="top center",
                    hovertemplate="<b>%{x}</b><br>Cumulative: %{y:.1f}%<extra></extra>",
                ),
                secondary_y=True,
            )
            fig.add_hline(y=80.0, line_dash="dash", line_color=DEEP_RED, secondary_y=True)
            # Pin annotation cleanly onto secondary y2 axis (80% line) instead of primary y=80!
            fig.add_annotation(
                x=0.99,
                xref="paper",
                y=80.0,
                yref="y2",
                text="<b>80% Vital Few</b>",
                showarrow=False,
                xanchor="right",
                yanchor="bottom",
                font=dict(size=11, color=DEEP_RED),
            )
            fig.update_yaxes(title_text=y_col, **_plotly_axis_format(fmt), secondary_y=False, showgrid=True, gridcolor=grid_subtle)
            fig.update_yaxes(title_text="Cumulative %", range=[0, 114], ticksuffix="%", secondary_y=True, showgrid=False)
            fig.update_layout(
                title=title_cfg,
                paper_bgcolor=bg_transparent,
                plot_bgcolor=plot_bg,
                legend=top_legend,
                margin=dict(l=16, r=24, t=114, b=40),
                height=455,
            )
            return fig, gdf, None

        # ---- 4. TREND LINE CHART ----
        if chart_type == "line":
            if not x_col or not y_col or x_col not in df.columns or y_col not in df.columns:
                return None, df, "Select valid Time (X) and Metric (Y) columns."
            has_color = bool(color_col and color_col in df.columns)
            group_cols = [x_col] + ([color_col] if has_color and color_col != x_col else [])
            gdf = _aggregate_frame(df, group_cols, y_col, agg)
            gdf[y_col] = pd.to_numeric(gdf[y_col], errors="coerce")
            gdf = gdf.dropna(subset=[y_col]).sort_values(x_col)
            if gdf.empty:
                return None, gdf, f"Metric column `{y_col}` has no numeric values."

            if has_color and color_col in gdf.columns:
                series_list = sorted(gdf[color_col].astype(str).unique().tolist())
                if highlight_val:
                    c_map = {s: (ALERT_RED if s == highlight_val else MUTED_SLATE) for s in series_list}
                    c_seq = None
                elif rainbow_mode:
                    c_map = None
                    c_seq = RAINBOW_CLUTTER
                else:
                    c_map = None
                    c_seq = ["#3B82F6", "#EF4444", "#94A3B8", "#F59E0B", "#14B8A6"]
            else:
                series_list = []
                c_map = None
                c_seq = ["#3B82F6"]

            fig = px.line(
                gdf,
                x=x_col,
                y=y_col,
                color=color_col if (has_color and color_col in gdf.columns) else None,
                color_discrete_map=c_map,
                color_discrete_sequence=c_seq,
            )
            if highlight_val and has_color:
                for tr in fig.data:
                    tr.line.width = 3.5 if tr.name == highlight_val else 1.6
            else:
                fig.update_traces(line=dict(width=2.3))

            if direct_end_labels and has_color and color_col in gdf.columns:
                fig.update_layout(showlegend=False)
                top_m = 82
                for s_name in series_list:
                    sub = gdf[gdf[color_col].astype(str) == s_name].dropna(subset=[y_col])
                    if not sub.empty:
                        last = sub.iloc[-1]
                        txt_color = ALERT_RED if (highlight_val and s_name == highlight_val) else "#94A3B8"
                        lbl_txt = f" <b>{s_name}</b> ({format_value(last[y_col], fmt)})" if show_labels else f" <b>{s_name}</b>"
                        fig.add_annotation(
                            x=last[x_col],
                            y=last[y_col],
                            text=lbl_txt,
                            showarrow=False,
                            xanchor="left",
                            font=dict(size=11, color=txt_color),
                        )
            elif has_color:
                fig.update_layout(legend=top_legend)
                top_m = 114
            else:
                fig.update_layout(showlegend=False)
                top_m = 82

            if ref_line is not None and str(ref_line).strip() != "":
                fig.add_hline(
                    y=float(ref_line),
                    line_dash="dash",
                    line_color=DEEP_RED,
                    annotation_text=ref_label,
                    annotation_position="top left",
                )
            fig.update_yaxes(**_plotly_axis_format(fmt), title="" if declutter else y_col, showgrid=True, gridcolor=grid_subtle if declutter else grid_heavy)
            fig.update_xaxes(title="", showgrid=not declutter, gridcolor=grid_heavy)
            fig.update_layout(
                title=title_cfg,
                paper_bgcolor=bg_transparent,
                plot_bgcolor=plot_bg,
                margin=dict(l=16, r=125 if direct_end_labels else 24, t=top_m, b=36),
                height=445,
            )
            return fig, gdf, None

        # ---- 5. SCATTERPLOT ----
        if chart_type == "scatter":
            if not x_col or not y_col or x_col not in df.columns or y_col not in df.columns:
                return None, df, "Select valid numeric Cause (X) and Outcome (Y) columns."
            sdf = df.dropna(subset=[x_col, y_col])
            if sdf.empty:
                return None, sdf, "No non-null rows available for Scatterplot."
            if len(sdf) > 3000:
                sdf = sdf.sample(n=3000, random_state=42)
            has_color = bool(color_col and color_col in sdf.columns)
            c_map = (
                SEMANTIC_STATUS_COLORS
                if (has_color and set(sdf[color_col].astype(str)).intersection(SEMANTIC_STATUS_COLORS))
                else None
            )
            fig = px.scatter(
                sdf,
                x=x_col,
                y=y_col,
                color=color_col if has_color else None,
                color_discrete_map=c_map,
                opacity=0.45,
            )
            if ref_line is not None and str(ref_line).strip() != "":
                fig.add_vline(
                    x=float(ref_line),
                    line_dash="dash",
                    line_color=DEEP_RED,
                    annotation_text=ref_label,
                    annotation_position="top right",
                )
            fig.update_layout(
                title=title_cfg,
                paper_bgcolor=bg_transparent,
                plot_bgcolor=plot_bg,
                legend=top_legend,
                margin=dict(l=16, r=24, t=114 if has_color else 82, b=36),
                height=445,
            )
            return fig, sdf, None

        # ---- 6. 2D MATRIX HEATMAP ----
        if chart_type == "heatmap":
            if not (x_col and y_col and color_col) or any(c not in df.columns for c in (x_col, y_col, color_col)):
                return None, df, "Heatmap needs X (Columns), Y (Rows), and Color/Value (Numeric Metric)."
            tmp = df.copy()
            tmp[color_col] = pd.to_numeric(tmp[color_col], errors="coerce")
            agg_fn = agg if agg in NUMERIC_AGGS else "mean"
            piv = tmp.pivot_table(index=y_col, columns=x_col, values=color_col, aggfunc=agg_fn)
            if piv.empty:
                return None, df, f"No numeric values in `{color_col}` for Heatmap."
            text_matrix = piv.apply(lambda col_s: col_s.map(lambda v: format_value(v, fmt)))
            invert_scale = bool(tile.get("invert_heatmap", False))
            fig = go.Figure(
                data=go.Heatmap(
                    z=piv.values,
                    x=[str(c) for c in piv.columns],
                    y=[str(r) for r in piv.index],
                    text=text_matrix.values if show_labels else None,
                    texttemplate="<b>%{text}</b>" if show_labels else None,
                    textfont=dict(size=13),
                    colorscale="RdYlBu" if invert_scale else "YlOrRd",
                    hovertemplate=f"<b>%{{y}} × %{{x}}</b><br>{color_col}: %{{text}}<extra></extra>",
                )
            )
            fig.update_layout(
                title=title_cfg,
                paper_bgcolor=bg_transparent,
                plot_bgcolor=bg_transparent,
                xaxis_title="",
                yaxis_title="",
                yaxis=dict(autorange="reversed"),
                margin=dict(l=16, r=16, t=82, b=28),
                height=420,
            )
            return fig, piv.reset_index(), None

    except Exception as exc:
        return None, df, f"Chart rendering error: {exc}"

    return None, df, f"Unsupported chart type: {chart_type}"


def render_sparkbar_table(df: pd.DataFrame, tile: dict[str, Any]) -> None:
    cols = [c for c in (tile.get("table_cols") or list(df.columns)) if c in df.columns]
    view_df = df[cols].copy()
    sort_col = tile.get("y_col")
    sort_order = tile.get("sort_order")
    if sort_order not in ("desc", "asc", "none"):
        sort_order = "desc" if bool(tile.get("sort_desc", True)) else "none"
    if sort_col and sort_col in view_df.columns and sort_order != "none":
        view_df = view_df.sort_values(sort_col, ascending=(sort_order == "asc"))
    top_n = int(tile.get("top_n", 15) or 15)
    if top_n > 0:
        view_df = view_df.head(top_n)

    col_cfg: dict[str, Any] = {}
    spark_col = tile.get("spark_col") or sort_col
    for c in view_df.columns:
        if pd.api.types.is_numeric_dtype(view_df[c]):
            low = c.lower()
            if c == spark_col:
                max_val = max(1.0, float(view_df[c].max()))
                if "eur" in low or "cost" in low or "loss" in low:
                    col_cfg[c] = st.column_config.ProgressColumn(c, format="%,.0f €", min_value=0, max_value=max_val)
                elif "pct" in low or "oee" in low or "rate" in low:
                    col_cfg[c] = st.column_config.ProgressColumn(c, format="%.2f%%", min_value=0, max_value=100)
                else:
                    col_cfg[c] = st.column_config.ProgressColumn(c, format="%,.1f", min_value=0, max_value=max_val)
            elif "eur" in low or "cost" in low or "loss" in low:
                col_cfg[c] = st.column_config.NumberColumn(c, format="%,.0f €")
            elif "pct" in low or "oee" in low or "rate" in low:
                col_cfg[c] = st.column_config.NumberColumn(c, format="%.2f%%")
            else:
                col_cfg[c] = st.column_config.NumberColumn(c, format="%,.0f")

    st.dataframe(view_df, use_container_width=True, hide_index=True, column_config=col_cfg)
