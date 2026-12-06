-- ============================================================================
-- 💡 INDICE 1.1: Naive AVG vs. True Weighted OEE
-- Blancs: AVG(oee_pct)  |  SUM(planned_time_min)
-- ============================================================================
SELECT ROUND(AVG(oee_pct), 2) AS WRONG_naive_avg_oee_pct,
       ROUND(
           (SUM(operating_time_min) / NULLIF(SUM(planned_time_min), 0)) *
           LEAST(1.0, SUM(bottled_units * nominal_cycle_time_sec) / NULLIF(SUM(operating_time_min) * 60.0, 0)) *
           (SUM(good_units)::DOUBLE / NULLIF(SUM(bottled_units), 0)) * 100.0, 2
       ) AS TRUE_weighted_oee_pct
FROM v_oee_executive;

-- %%

-- ============================================================================
-- 💡 INDICE 2A, 2B & 2C: Multi-Fact CTEs + ROLLUP + NULLIF
-- Blancs 2A: SUM, line_key | 2B: 'Unplanned', line_key | 2C: NULLIF, LEFT, ROLLUP
-- ============================================================================
WITH op AS (
    SELECT line_key, SUM(operating_time_min) / 60.0 AS op_hrs
    FROM Fact_Shift_Production
    GROUP BY line_key
),
fail AS (
    SELECT line_key, COUNT(*) AS stoppages, SUM(downtime_min) AS down_min, SUM(downtime_cost_eur) AS cost_eur
    FROM Fact_Stoppage_Events
    WHERE stoppage_type = 'Unplanned'
    GROUP BY line_key
)
SELECT COALESCE(l.line_code, '=== PLANT TOTAL ===')                                      AS line_code,
       ROUND(SUM(o.op_hrs), 1)                                                           AS operating_hours,
       SUM(COALESCE(f.stoppages, 0))                                                     AS unplanned_stoppages,
       ROUND(SUM(COALESCE(f.down_min, 0)) / NULLIF(SUM(COALESCE(f.stoppages, 0)), 0), 2) AS mttr_min,
       ROUND(SUM(o.op_hrs)                / NULLIF(SUM(COALESCE(f.stoppages, 0)), 0), 2) AS mtbf_hours,
       ROUND(SUM(COALESCE(f.cost_eur, 0)), 2)                                            AS unplanned_cost_eur
FROM op o
JOIN Dim_Line l ON o.line_key = l.line_key
LEFT JOIN fail f ON o.line_key = f.line_key
GROUP BY ROLLUP(l.line_code)
ORDER BY l.line_code NULLS LAST;

-- %%

-- ============================================================================
-- 💡 INDICE 3.1 & 3.2: v_oee_rolling_7d & v_stoppage_pareto
-- Blancs 3.1B: line_code, calendar_date, 6 | 3.2B: downtime_min, total_downtime_min
-- ============================================================================
CREATE OR REPLACE VIEW v_oee_rolling_7d AS
WITH daily AS (
    SELECT calendar_date, line_code,
           ROUND((SUM(operating_time_min) / NULLIF(SUM(planned_time_min), 0)) *
                 LEAST(1.0, SUM(bottled_units * nominal_cycle_time_sec) / NULLIF(SUM(operating_time_min) * 60.0, 0)) *
                 (SUM(good_units)::DOUBLE / NULLIF(SUM(bottled_units), 0)) * 100.0, 2) AS daily_oee_pct
    FROM v_oee_executive
    GROUP BY calendar_date, line_code
)
SELECT *,
       ROUND(AVG(daily_oee_pct) OVER (
           PARTITION BY line_code
           ORDER BY calendar_date
           ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
       ), 2) AS rolling_7d_oee_pct
FROM daily;

CREATE OR REPLACE VIEW v_stoppage_pareto AS
SELECT root_cause, stoppage_type,
       COUNT(*)                         AS incident_count,
       SUM(downtime_min)                AS total_downtime_min,
       ROUND(SUM(downtime_cost_eur), 2) AS total_cost_eur,
       ROUND(SUM(downtime_min) * 100.0 / SUM(SUM(downtime_min)) OVER (), 2) AS pareto_pct
FROM Fact_Stoppage_Events
GROUP BY root_cause, stoppage_type
ORDER BY total_downtime_min DESC;

-- %%

-- ============================================================================
-- 💡 INDICE 3.3 & 3.4: Executive Insights 0A & 0B + Bonus LAG()
-- Blancs 3.3: reject_material_cost_eur, weighted_oee_pct | 3.4: OVER, Unplanned | 4: LAG, line_key
-- ============================================================================
CREATE OR REPLACE VIEW v_night_shift_format_misallocation AS
SELECT shift_code, shift_name, line_code, filler_type, format_code, packaging_material,
       COUNT(*)             AS production_batches,
       SUM(bottled_units)   AS total_bottled,
       SUM(rejected_units)  AS total_rejected,
       ROUND(SUM(rejected_units)::DOUBLE / NULLIF(SUM(bottled_units), 0) * 100.0, 2) AS reject_rate_pct,
       ROUND(SUM(operating_time_min) / NULLIF(SUM(planned_time_min), 0) *
             LEAST(1.0, SUM(bottled_units * nominal_cycle_time_sec) / NULLIF(SUM(operating_time_min) * 60.0, 0)) *
             (SUM(good_units)::DOUBLE / NULLIF(SUM(bottled_units), 0)) * 100.0, 2) AS weighted_oee_pct,
       ROUND(SUM(unplanned_downtime_cost_eur + reject_material_cost_eur), 2) AS total_loss_eur
FROM v_oee_executive
GROUP BY 1, 2, 3, 4, 5, 6
ORDER BY shift_code, weighted_oee_pct ASC;

CREATE OR REPLACE VIEW v_valve_wear_stoppage_correlation AS
SELECT is_valve_wear_zone,
       CASE WHEN is_valve_wear_zone THEN 'High Valve Wear (>150k cycles)' ELSE 'Normal Valve Wear (<=150k cycles)' END AS wear_zone,
       COUNT(*)                                              AS unplanned_stoppages,
       ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2)    AS stoppage_share_pct,
       ROUND(AVG(pre_stop_max_valve_cycles_k), 1)            AS avg_pre_stop_valve_cycles_k,
       ROUND(AVG(pre_stop_max_delta_temp_C), 2)              AS avg_delta_temp_C,
       ROUND(AVG(pre_stop_max_pressure_bar), 2)              AS avg_pressure_bar,
       SUM(downtime_min)                                     AS total_downtime_min,
       ROUND(SUM(downtime_cost_eur), 2)                      AS downtime_cost_eur
FROM Fact_Stoppage_Events
WHERE stoppage_type = 'Unplanned'
GROUP BY is_valve_wear_zone
ORDER BY is_valve_wear_zone DESC;
