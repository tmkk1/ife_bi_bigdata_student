"""Shared Pure-Gold DuckDB & IBCS Chart Helpers for Lab 09 Streamlit Studio.

All database caching, SQL queries, and Plotly layout boilerplate live here so
students can focus 100% on BI ergonomics, interactivity, and executive design
inside the short step files (steps_en/ and steps_fr/).
"""
from __future__ import annotations

from datetime import date
from pathlib import Path
import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

LAB_DIR = Path(__file__).resolve().parent

PII_FORBIDDEN_COLS = {
    "first_name", "last_name", "full_name", "corporate_email",
    "national_id_masked", "details_medical_note", "medical_note", "national_id",
}

REQUIRED_VIEWS = (
    "v_oee_executive",
    "v_oee_rolling_7d",
    "v_stoppage_pareto",
    "v_night_shift_format_misallocation",
    "v_valve_wear_stoppage_correlation",
)


def resolve_paths() -> tuple[Path, Path]:
    repo_root = None
    for cand in [LAB_DIR, *LAB_DIR.parents]:
        if (cand / "03_labs_student_starters").exists():
            repo_root = cand
            break
    if repo_root is None:
        raise FileNotFoundError(f"Could not locate 03_labs_student_starters above {LAB_DIR}")

    sandbox = repo_root / "03_labs_student_starters" / "sandbox_outputs" / "case0_europack_bottling"
    ref_data = repo_root / "05_case_studies_reference_solutions" / "case0_europack_bottling" / "data"

    db_path = None
    for cand in (
        sandbox / "gold" / "europack_lab07.duckdb",
        ref_data / "gold" / "europack_lab07.duckdb",
        ref_data / "gold" / "europack_warehouse.duckdb",
    ):
        if cand.exists():
            db_path = cand
            break
    if db_path is None:
        raise FileNotFoundError(
            "europack_lab07.duckdb not found! Pull the latest student repository or run Lab 07."
        )

    quar_path = sandbox / "silver" / "quarantine_errors.parquet"
    if not quar_path.exists():
        quar_path = ref_data / "silver" / "quarantine_errors.parquet"
    return db_path, quar_path


@st.cache_resource
def get_connection(db_path: str) -> duckdb.DuckDBPyConnection:
    return duckdb.connect(db_path, read_only=True)


@st.cache_data
def run_sql(_con: duckdb.DuckDBPyConnection, query: str) -> pd.DataFrame:
    return _con.execute(query).df()


def get_db() -> tuple[duckdb.DuckDBPyConnection, Path, Path]:
    db_path, quar_path = resolve_paths()
    return get_connection(str(db_path)), db_path, quar_path


def get_date_bounds(con: duckdb.DuckDBPyConnection) -> tuple[date, date]:
    row = run_sql(con, "SELECT MIN(calendar_date) AS min_d, MAX(calendar_date) AS max_d FROM Dim_Date").iloc[0]
    return pd.to_datetime(row["min_d"]).date(), pd.to_datetime(row["max_d"]).date()


def get_line_options(con: duckdb.DuckDBPyConnection) -> list[str]:
    lines = run_sql(con, "SELECT DISTINCT line_code FROM Dim_Line ORDER BY 1")["line_code"].tolist()
    return ["ALL", *lines]


def normalize_date_selection(date_sel, default_min: date, default_max: date) -> tuple[date, date]:
    if isinstance(date_sel, tuple) and len(date_sel) == 2:
        return date_sel[0], date_sel[1]
    if isinstance(date_sel, tuple) and len(date_sel) == 1:
        return date_sel[0], date_sel[0]
    if date_sel is None:
        return default_min, default_max
    return date_sel, date_sel


def _where_clauses(d_start: date, d_end: date, line_code: str) -> tuple[str, str]:
    where_oee = f"WHERE calendar_date BETWEEN DATE '{d_start}' AND DATE '{d_end}'"
    where_stop = f"WHERE d.calendar_date BETWEEN DATE '{d_start}' AND DATE '{d_end}'"
    if line_code and line_code != "ALL":
        safe_line = line_code.replace("'", "''")
        where_oee += f" AND line_code = '{safe_line}'"
        where_stop += f" AND l.line_code = '{safe_line}'"
    return where_oee, where_stop


def get_coo_kpis(con: duckdb.DuckDBPyConnection, d_start: date, d_end: date, line_code: str = "ALL") -> dict:
    where_oee, _ = _where_clauses(d_start, d_end, line_code)
    row = run_sql(
        con,
        f"""
        SELECT
            ROUND((SUM(operating_time_min)/NULLIF(SUM(planned_time_min),0)) *
                  LEAST(1.0, SUM(bottled_units*nominal_cycle_time_sec)/NULLIF(SUM(operating_time_min)*60.0,0)) *
                  (SUM(good_units)::DOUBLE/NULLIF(SUM(bottled_units),0))*100.0, 2) AS weighted_oee_pct,
            ROUND(AVG(oee_pct), 2) AS naive_oee_pct,
            COALESCE(SUM(bottled_units), 0) AS bottled_units,
            ROUND(SUM(rejected_units)::DOUBLE/NULLIF(SUM(bottled_units),0)*100.0, 2) AS reject_pct,
            ROUND(COALESCE(SUM(unplanned_downtime_cost_eur + reject_material_cost_eur), 0), 2) AS total_loss_eur,
            ROUND(COALESCE(SUM(unplanned_downtime_cost_eur), 0), 2) AS downtime_loss_eur,
            ROUND(COALESCE(SUM(reject_material_cost_eur), 0), 2) AS reject_loss_eur
        FROM v_oee_executive {where_oee}
        """,
    ).iloc[0]
    return row.to_dict()


def get_maintenance_kpis(con: duckdb.DuckDBPyConnection, d_start: date, d_end: date, line_code: str = "ALL") -> dict:
    where_oee, where_stop = _where_clauses(d_start, d_end, line_code)
    row = run_sql(
        con,
        f"""
        WITH op AS (
            SELECT COALESCE(SUM(operating_time_min)/60.0, 0) AS op_hrs
            FROM v_oee_executive {where_oee}
        ),
        fail AS (
            SELECT COUNT(*) AS unplanned_count,
                   COALESCE(AVG(f.downtime_min), 0) AS mttr_min,
                   COALESCE(SUM(f.downtime_cost_eur), 0) AS downtime_cost_eur,
                   SUM(CASE WHEN f.is_valve_wear_zone THEN 1 ELSE 0 END) AS high_wear_count,
                   COALESCE(SUM(CASE WHEN f.is_valve_wear_zone THEN f.downtime_cost_eur ELSE 0 END), 0) AS high_wear_cost_eur
            FROM Fact_Stoppage_Events f
            JOIN Dim_Date d ON f.date_key = d.date_key
            JOIN Dim_Line l ON f.line_key = l.line_key
            {where_stop} AND f.stoppage_type = 'Unplanned'
        )
        SELECT unplanned_count,
               ROUND(mttr_min, 1) AS mttr_min,
               ROUND(op_hrs / NULLIF(unplanned_count, 0), 2) AS mtbf_hrs,
               ROUND(downtime_cost_eur, 2) AS downtime_cost_eur,
               ROUND(high_wear_count * 100.0 / NULLIF(unplanned_count, 0), 2) AS high_wear_share_pct,
               ROUND(high_wear_cost_eur, 2) AS high_wear_cost_eur
        FROM op, fail
        """,
    ).iloc[0]
    return row.to_dict()


def get_rolling_oee_df(con: duckdb.DuckDBPyConnection, d_start: date, d_end: date, line_code: str = "ALL") -> pd.DataFrame:
    where_oee, _ = _where_clauses(d_start, d_end, line_code)
    return run_sql(
        con,
        f"""
        SELECT calendar_date, line_code, rolling_7d_oee_pct
        FROM v_oee_rolling_7d {where_oee}
        ORDER BY calendar_date, line_code
        """,
    )


def get_stoppage_pareto_df(con: duckdb.DuckDBPyConnection, d_start: date, d_end: date, line_code: str = "ALL") -> pd.DataFrame:
    _, where_stop = _where_clauses(d_start, d_end, line_code)
    return run_sql(
        con,
        f"""
        SELECT f.root_cause, f.stoppage_type,
               COUNT(*) AS incident_count,
               SUM(f.downtime_min) AS total_downtime_min,
               ROUND(SUM(f.downtime_cost_eur), 2) AS total_cost_eur
        FROM Fact_Stoppage_Events f
        JOIN Dim_Date d ON f.date_key = d.date_key
        JOIN Dim_Line l ON f.line_key = l.line_key
        {where_stop}
        GROUP BY 1, 2
        ORDER BY total_downtime_min ASC
        """,
    )


def get_telemetry_scatter_df(con: duckdb.DuckDBPyConnection, d_start: date, d_end: date, line_code: str = "ALL") -> pd.DataFrame:
    _, where_stop = _where_clauses(d_start, d_end, line_code)
    return run_sql(
        con,
        f"""
        SELECT l.line_code, f.valve_cycles_k, f.delta_temp_C
        FROM Fact_Telemetry_15min f
        JOIN Dim_Date d ON f.date_key = d.date_key
        JOIN Dim_Line l ON f.line_key = l.line_key
        {where_stop} AND f.valve_cycles_k IS NOT NULL AND f.delta_temp_C IS NOT NULL
        USING SAMPLE reservoir(2500 ROWS) REPEATABLE (42)
        """,
    )


def get_exception_table_df(con: duckdb.DuckDBPyConnection, d_start: date, d_end: date, line_code: str = "ALL") -> pd.DataFrame:
    where_oee, _ = _where_clauses(d_start, d_end, line_code)
    return run_sql(
        con,
        f"""
        SELECT shift_code, line_code, format_code,
               COUNT(*) AS batches,
               ROUND((SUM(operating_time_min)/NULLIF(SUM(planned_time_min),0)) *
                     LEAST(1.0, SUM(bottled_units*nominal_cycle_time_sec)/NULLIF(SUM(operating_time_min)*60.0,0)) *
                     (SUM(good_units)::DOUBLE/NULLIF(SUM(bottled_units),0))*100.0, 2) AS weighted_oee_pct,
               ROUND(SUM(rejected_units)::DOUBLE/NULLIF(SUM(bottled_units),0)*100.0, 2) AS reject_rate_pct,
               ROUND(SUM(unplanned_downtime_cost_eur + reject_material_cost_eur), 2) AS total_loss_eur
        FROM v_oee_executive {where_oee}
        GROUP BY 1, 2, 3
        ORDER BY total_loss_eur DESC
        """,
    )


def get_quarantine_and_pii_audit(con: duckdb.DuckDBPyConnection, quar_path: Path) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    cols_df = run_sql(con, "SELECT table_name, column_name FROM information_schema.columns")
    pii_hits = cols_df[cols_df["column_name"].str.lower().isin(PII_FORBIDDEN_COLS)]
    if quar_path.exists():
        qdf = pd.read_parquet(quar_path)
        summary = (
            qdf.groupby(["dq_rule_id", "error_code", "dama_criterion", "source_table"])
            .size()
            .reset_index(name="quarantined_rows")
            .sort_values("quarantined_rows", ascending=False)
        )
        return pii_hits, summary, len(qdf)
    return pii_hits, pd.DataFrame(), 0


def compute_whatif_scenario(
    con: duckdb.DuckDBPyConnection,
    realloc_pct: float,
    valve_prevent_pct: float,
) -> dict:
    """Transparent 60-day -> Annualized What-If ROI model grounded in EuroPack Gold data."""
    base = run_sql(
        con,
        """
        SELECT SUM(planned_time_min) AS planned_min,
               SUM(operating_time_min) AS op_min,
               SUM(bottled_units) AS bottled,
               SUM(good_units) AS good,
               SUM(rejected_units) AS rejected,
               SUM(bottled_units * nominal_cycle_time_sec) AS ideal_sec,
               SUM(unplanned_downtime_cost_eur + reject_material_cost_eur) AS total_loss_eur
        FROM v_oee_executive
        """,
    ).iloc[0]

    s3_glass = run_sql(
        con,
        """
        SELECT SUM(rejected_units) AS s3_rej,
               SUM(bottled_units) AS s3_bot,
               SUM(unplanned_downtime_min) AS s3_dt_min,
               SUM(reject_material_cost_eur) AS s3_rej_eur,
               SUM(unplanned_downtime_cost_eur) AS s3_dt_eur
        FROM v_oee_executive
        WHERE shift_code = 'S3' AND line_code = 'LINE_B' AND format_code = 'GLASS_075'
        """,
    ).iloc[0]

    wear = run_sql(
        con,
        """
        SELECT COUNT(*) AS hi_stops,
               SUM(downtime_min) AS hi_dt_min,
               SUM(downtime_cost_eur) AS hi_dt_eur
        FROM Fact_Stoppage_Events
        WHERE stoppage_type = 'Unplanned' AND is_valve_wear_zone = TRUE
        """,
    ).iloc[0]

    base_oee = (
        (base["op_min"] / base["planned_min"])
        * min(1.0, base["ideal_sec"] / (base["op_min"] * 60.0))
        * (base["good"] / base["bottled"])
        * 100.0
    )
    base_loss = float(base["total_loss_eur"])
    base_reject_pct = float(base["rejected"] / base["bottled"] * 100.0)

    r_frac = max(0.0, min(1.0, realloc_pct / 100.0))
    v_frac = max(0.0, min(1.0, valve_prevent_pct / 100.0))

    # Lever 1: Reallocating S3 LINE_B GLASS_075 cuts excess scrap (12.47% -> 1.85% baseline -> ~85% scrap reduction)
    excess_scrap_ratio = 0.85
    saved_rej_units = float(s3_glass["s3_rej"]) * excess_scrap_ratio * r_frac
    saved_rej_eur = float(s3_glass["s3_rej_eur"]) * excess_scrap_ratio * r_frac

    # Lever 2: Preventive valve swaps at 150k cycles avoid unplanned >150k downtime, minus €175/swap preventive cost
    prevented_stops = float(wear["hi_stops"]) * v_frac
    preventive_swap_cost = prevented_stops * 175.0
    saved_dt_min = float(wear["hi_dt_min"]) * v_frac * 0.70  # net of shorter 30-min scheduled swaps
    saved_dt_eur = max(0.0, float(wear["hi_dt_eur"]) * v_frac - preventive_swap_cost)

    sim_op_min = min(float(base["planned_min"]), float(base["op_min"]) + saved_dt_min)
    sim_good = min(float(base["bottled"]), float(base["good"]) + saved_rej_units)
    sim_ideal_sec = float(base["ideal_sec"]) * (sim_op_min / float(base["op_min"]))
    sim_oee = (
        (sim_op_min / float(base["planned_min"]))
        * min(1.0, sim_ideal_sec / (sim_op_min * 60.0))
        * (sim_good / float(base["bottled"]))
        * 100.0
    )
    sim_reject_pct = (float(base["rejected"]) - saved_rej_units) / float(base["bottled"]) * 100.0
    saved_60d_eur = saved_rej_eur + saved_dt_eur
    sim_loss_60d = max(0.0, base_loss - saved_60d_eur)
    annualized_cash_eur = saved_60d_eur * (365.0 / 60.0)

    return {
        "base_oee_pct": round(base_oee, 2),
        "sim_oee_pct": round(sim_oee, 2),
        "oee_gain_pp": round(sim_oee - base_oee, 2),
        "base_reject_pct": round(base_reject_pct, 2),
        "sim_reject_pct": round(sim_reject_pct, 2),
        "base_loss_60d": round(base_loss, 2),
        "sim_loss_60d": round(sim_loss_60d, 2),
        "saved_60d_eur": round(saved_60d_eur, 2),
        "annualized_cash_eur": round(annualized_cash_eur, 0),
        "saved_rej_eur": round(saved_rej_eur, 2),
        "saved_dt_eur": round(saved_dt_eur, 2),
    }


# ---------------------------------------------------------------------------
# Base IBCS / Tufte Plotly Chart Builders (Clean, Zero Clutter)
# ---------------------------------------------------------------------------
LINE_PALETTE = {
    "LINE_A": "#64748B",
    "LINE_B": "#B91C1C",
    "LINE_C": "#94A3B8",
    "LINE_D": "#D97706",
}


def build_oee_trend_chart(roll_df: pd.DataFrame, title: str = "7-Day Rolling Weighted OEE (%) by Bottling Line"):
    fig = px.line(
        roll_df,
        x="calendar_date",
        y="rolling_7d_oee_pct",
        color="line_code",
        color_discrete_map=LINE_PALETTE,
        template="plotly_white",
        title=title,
        labels={"calendar_date": "Date", "rolling_7d_oee_pct": "7-Day Rolling OEE (%)", "line_code": "Line"},
    )
    fig.update_layout(margin=dict(l=20, r=20, t=48, b=20), yaxis_range=[35, 100])
    return fig


def build_pareto_chart(
    pareto_df: pd.DataFrame,
    color_map: dict[str, str] | None = None,
    title: str = "Stoppage Pareto by Root Cause (Downtime Minutes)",
):
    fig = px.bar(
        pareto_df,
        x="total_downtime_min",
        y="root_cause",
        color="stoppage_type",
        orientation="h",
        hover_data={"total_cost_eur": ":,.2f", "incident_count": True},
        template="plotly_white",
        color_discrete_map=color_map,
        title=title,
        labels={"total_downtime_min": "Downtime (min)", "root_cause": "", "stoppage_type": "Type"},
    )
    fig.update_layout(margin=dict(l=20, r=20, t=48, b=20))
    return fig


def build_telemetry_scatter(
    tel_df: pd.DataFrame,
    title: str = "15-Min Telemetry: Valve Cycles (k) vs Thermal Drift (°C)",
):
    fig = px.scatter(
        tel_df,
        x="valve_cycles_k",
        y="delta_temp_C",
        color="line_code",
        color_discrete_map=LINE_PALETTE,
        opacity=0.40,
        template="plotly_white",
        title=title,
        labels={"valve_cycles_k": "Valve Cycles (k)", "delta_temp_C": "Thermal Drift ΔT (°C)", "line_code": "Line"},
    )
    fig.update_layout(margin=dict(l=20, r=20, t=48, b=20))
    return fig


def render_exception_sparkbar_table(exc_df: pd.DataFrame, lang: str = "en") -> None:
    if exc_df.empty:
        return
    max_loss = max(1.0, float(exc_df["total_loss_eur"].max()))
    st.dataframe(
        exc_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "shift_code": st.column_config.TextColumn("Shift" if lang == "en" else "Équipe"),
            "line_code": st.column_config.TextColumn("Line" if lang == "en" else "Ligne"),
            "format_code": st.column_config.TextColumn("Format"),
            "batches": st.column_config.NumberColumn("Batches" if lang == "en" else "Lots", format="%d"),
            "weighted_oee_pct": st.column_config.ProgressColumn(
                "Weighted OEE (%)" if lang == "en" else "TRS Pondéré (%)",
                format="%.2f%%",
                min_value=0,
                max_value=100,
            ),
            "reject_rate_pct": st.column_config.NumberColumn(
                "Reject Rate (%)" if lang == "en" else "Taux Rebuts (%)",
                format="%.2f%%",
            ),
            "total_loss_eur": st.column_config.ProgressColumn(
                "Total Loss (€)" if lang == "en" else "Pertes Totales (€)",
                format="€%,.0f",
                min_value=0,
                max_value=max_loss,
            ),
        },
    )
