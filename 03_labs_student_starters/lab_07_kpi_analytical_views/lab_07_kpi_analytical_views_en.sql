-- ============================================================================
-- CONCEPT #1 (DEMO): Why Use a SQL VIEW? -> Publish `v_oee_executive`
-- A VIEW stores a governed SQL formula (0 extra disk space!) so every chart
-- and executive gets the exact same OEE calculation.
-- Run this cell as-is, then click Refresh in the left Database Explorer!
-- ============================================================================
CREATE OR REPLACE VIEW v_oee_executive AS
SELECT d.calendar_date, s.shift_code, s.shift_name, l.line_code, l.line_name, l.filler_type,
       l.nominal_cycle_time_sec, fmt.format_code, fmt.packaging_material, f.planned_time_min, f.operating_time_min,
       f.unplanned_downtime_min, f.bottled_units, f.good_units, f.rejected_units,
       f.telemetry_readings, f.avg_pressure_bar, f.avg_pasteurizer_temp_C, f.avg_delta_temp_C,
       f.avg_valve_cycles_k, f.max_valve_cycles_k,
       f.unplanned_downtime_cost_eur, f.reject_material_cost_eur,
       -- Availability = operating_time / planned_time (NULLIF turns 0 into NULL to avoid divide-by-zero)
       ROUND(f.operating_time_min / NULLIF(f.planned_time_min, 0), 4) AS availability_ratio,
       -- Performance = ideal_cycle_time_sec / actual_operating_sec (* 60.0 converts min -> sec; LEAST caps at 1.0 = 100%)
       LEAST(1.0, ROUND((f.bottled_units * l.nominal_cycle_time_sec) / NULLIF(f.operating_time_min * 60.0, 0), 4)) AS performance_ratio,
       -- Quality = good_units / bottled_units (::DOUBLE forces decimal division instead of integer truncation)
       ROUND(f.good_units::DOUBLE / NULLIF(f.bottled_units, 0), 4) AS quality_ratio,
       -- OEE (%) = Availability x Performance x Quality x 100
       ROUND((f.operating_time_min / NULLIF(f.planned_time_min, 0)) *
             LEAST(1.0, (f.bottled_units * l.nominal_cycle_time_sec) / NULLIF(f.operating_time_min * 60.0, 0)) *
             (f.good_units::DOUBLE / NULLIF(f.bottled_units, 0)) * 100.0, 2) AS oee_pct
FROM Fact_Shift_Production f
JOIN Dim_Date   d   ON f.date_key = d.date_key
JOIN Dim_Shift  s   ON f.shift_key = s.shift_key
JOIN Dim_Line   l   ON f.line_key = l.line_key
JOIN Dim_Format fmt ON f.format_key = fmt.format_key;

SELECT calendar_date, shift_code, line_code, format_code, bottled_units, oee_pct
FROM v_oee_executive
LIMIT 5;

-- %%

-- ============================================================================
-- BOARD EXERCISE 1.1 (CLASSROOM POLL): Average-of-Averages Trap!
-- Before running: vote on whether Naive AVG(oee_pct) or True Weighted OEE is higher!
-- Fill in the 2 blanks (___) to compare Naive AVG vs. Ratio-of-Sums Weighted OEE:
-- ============================================================================
SELECT ROUND(___(oee_pct), 2) AS WRONG_naive_avg_oee_pct,
       -- Ratio-of-Sums OEE: SUM(numerators) / SUM(denominators) weights each batch by its actual time & bottle volume
       ROUND(
           (SUM(operating_time_min) / NULLIF(SUM(___), 0)) *                                                      -- Weighted Availability
           LEAST(1.0, SUM(bottled_units * nominal_cycle_time_sec) / NULLIF(SUM(operating_time_min) * 60.0, 0)) * -- Weighted Performance
           (SUM(good_units)::DOUBLE / NULLIF(SUM(bottled_units), 0)) * 100.0, 2                                  -- Weighted Quality x 100
       ) AS TRUE_weighted_oee_pct
FROM v_oee_executive;

-- %%

-- ============================================================================
-- SECTION 2 (EXERCISES 2A -> 2B -> 2C): LINE RELIABILITY SUMMARY (MTTR & MTBF)
-- Business Goal: Compute MTTR (avg. repair time), MTBF (avg. operating hours
--   between failures), and unplanned downtime cost (€) per line + Plant Total.
-- Why 3 steps? Operating hours live in Fact_Shift_Production (1,010 rows) while
--   breakdowns live in Fact_Stoppage_Events (289 rows) — joining two Fact tables
--   directly causes a fan-out trap! So we aggregate each Fact to 1 row per line
--   first (2A & 2B), then safely join both CTEs + add a Plant Total row (2C).
--
-- BOARD EXERCISE 2A: Building Block 1 — Total Operating Hours per Line (4 rows)
-- Fill in the 2 blanks (___):
-- ============================================================================
SELECT line_key,
       ROUND(___(operating_time_min) / 60.0, 1) AS op_hrs
FROM Fact_Shift_Production
GROUP BY ___
ORDER BY line_key;

-- %%

-- ============================================================================
-- BOARD EXERCISE 2B: Anti-Fan-Trap Building Block 2 — Unplanned Stops per Line
-- Step 2: Pre-aggregate Fact_Stoppage_Events to 1 row per line_key (4 rows).
-- Filter to 'Unplanned' stoppages only! Fill in the 2 blanks (___):
-- ============================================================================
SELECT line_key,
       COUNT(*)               AS stoppages,
       SUM(downtime_min)      AS down_min,
       ROUND(SUM(downtime_cost_eur), 2) AS cost_eur
FROM Fact_Stoppage_Events
WHERE stoppage_type = '___'
GROUP BY ___
ORDER BY line_key;

-- %%

-- ============================================================================
-- CONCEPT #2 (DEMO): How GROUP BY ROLLUP() + COALESCE Adds a Grand Total Row
-- Watch how ROLLUP(stoppage_type) appends a NULL summary row automatically!
-- Run as-is:
-- ============================================================================
SELECT COALESCE(stoppage_type, '=== ALL STOPPAGES ===') AS stoppage_type,
       COUNT(*) AS incidents,
       SUM(downtime_min) AS total_min
FROM Fact_Stoppage_Events
GROUP BY ROLLUP(stoppage_type)
ORDER BY stoppage_type NULLS LAST;

-- %%

-- ============================================================================
-- BOARD EXERCISE 2C: Combine CTEs (2A + 2B) + ROLLUP + NULLIF -> MTTR & MTBF!
-- Now join both pre-aggregated CTEs safely on line_key and add a Plant Total row.
-- Target: 5 rows (4 lines + '=== PLANT TOTAL ===' with 211 unplanned stoppages).
-- Fill in the 3 blanks (___):
-- ============================================================================
WITH op AS (
    SELECT line_key, SUM(operating_time_min) / 60.0 AS op_hrs
    FROM Fact_Shift_Production
    GROUP BY line_key
),
fail AS (
    SELECT line_key,
           COUNT(*)               AS stoppages,
           SUM(downtime_min)      AS down_min,
           SUM(downtime_cost_eur) AS cost_eur
    FROM Fact_Stoppage_Events
    WHERE stoppage_type = 'Unplanned'
    GROUP BY line_key
)
SELECT COALESCE(l.line_code, '=== PLANT TOTAL ===')                                      AS line_code,  -- Labels the NULL summary row added by ROLLUP
       ROUND(SUM(o.op_hrs), 1)                                                           AS operating_hours,
       SUM(COALESCE(f.stoppages, 0))                                                     AS unplanned_stoppages,
       -- MTTR (Mean Time To Repair) = total unplanned downtime minutes / number of unplanned stops
       ROUND(SUM(COALESCE(f.down_min, 0)) / ___(SUM(COALESCE(f.stoppages, 0)), 0), 2)    AS mttr_min,
       -- MTBF (Mean Time Between Failures) = total operating hours / number of unplanned stops (NULLIF prevents / 0)
       ROUND(SUM(o.op_hrs)                / NULLIF(SUM(COALESCE(f.stoppages, 0)), 0), 2) AS mtbf_hours,
       ROUND(SUM(COALESCE(f.cost_eur, 0)), 2)                                            AS unplanned_cost_eur
FROM op o
JOIN Dim_Line l ON o.line_key = l.line_key
___ JOIN fail f ON o.line_key = f.line_key
GROUP BY ___(l.line_code)
ORDER BY l.line_code NULLS LAST; -- Keeps the Plant Total (NULL before COALESCE) pinned at the bottom

-- %%

-- ============================================================================
-- CONCEPT #3 (DEMO): SQL Window Functions — OVER (...) Without Collapsing Rows!
-- Compare a normal aggregate vs. SUM(...) OVER () (grand total on every row).
-- Run as-is:
-- ============================================================================
SELECT stoppage_type,
       COUNT(*) AS stops,                                 -- Stops inside THIS group (Unplanned vs Preventive)
       SUM(COUNT(*)) OVER () AS total_plant_stops,        -- Window OVER () sums all group counts -> grand total on every row
       ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS share_pct -- Group count / grand total x 100
FROM Fact_Stoppage_Events
GROUP BY stoppage_type;

-- %%

-- ============================================================================
-- BOARD EXERCISE 3.1A: Daily Weighted OEE per Line (Step 1 for Rolling 7d)
-- First, compute 1 volume-weighted OEE row per (calendar_date, line_code).
-- Target: 240 rows (60 days x 4 lines). Fill in the 2 blanks (___):
-- ============================================================================
SELECT calendar_date, line_code,
       ROUND((SUM(operating_time_min) / NULLIF(SUM(planned_time_min), 0)) *
             LEAST(1.0, SUM(bottled_units * nominal_cycle_time_sec) / NULLIF(SUM(operating_time_min) * 60.0, 0)) *
             (SUM(good_units)::DOUBLE / ___(SUM(bottled_units), 0)) * 100.0, 2) AS daily_oee_pct
FROM v_oee_executive
GROUP BY ___, ___
ORDER BY line_code, calendar_date
LIMIT 10;

-- %%

-- ============================================================================
-- BOARD EXERCISE 3.1B: Publish Official View `v_oee_rolling_7d` (Window Frame!)
-- Wrap Exercise 3.1A in a CTE and add a 7-day trailing average per line_code.
-- Fill in the 3 blanks (___):
-- ============================================================================
CREATE OR REPLACE VIEW v_oee_rolling_7d AS
WITH daily AS (
    -- Step 1: Collapse shifts & bottle formats into 1 volume-weighted OEE row per (day, line)
    SELECT calendar_date, line_code,
           ROUND((SUM(operating_time_min) / NULLIF(SUM(planned_time_min), 0)) *                                  -- Daily Availability
                 LEAST(1.0, SUM(bottled_units * nominal_cycle_time_sec) / NULLIF(SUM(operating_time_min) * 60.0, 0)) * -- Daily Performance
                 (SUM(good_units)::DOUBLE / NULLIF(SUM(bottled_units), 0)) * 100.0, 2) AS daily_oee_pct          -- Daily Quality x 100
    FROM v_oee_executive
    GROUP BY calendar_date, line_code
)
SELECT *,
       -- Step 2: Trailing 7-day moving average (current day + 6 prior days), computed separately per line
       ROUND(AVG(daily_oee_pct) OVER (
           PARTITION BY ___                           -- Restart the moving window for each bottling line
           ORDER BY ___                               -- Sort chronologically inside each line
           ROWS BETWEEN ___ PRECEDING AND CURRENT ROW -- Window frame: N preceding rows + current row = 7 days total
       ), 2) AS rolling_7d_oee_pct
FROM daily;

SELECT * FROM v_oee_rolling_7d ORDER BY line_code, calendar_date LIMIT 10;

-- %%

-- ============================================================================
-- BOARD EXERCISE 3.2A: Root-Cause Downtime Ranking (Step 1 for Pareto)
-- Aggregate Fact_Stoppage_Events by root_cause and stoppage_type, sorted worst first.
-- Fill in the 2 blanks (___):
-- ============================================================================
SELECT root_cause,
       stoppage_type,
       COUNT(*)                         AS incident_count,
       SUM(downtime_min)                AS total_downtime_min,
       ROUND(SUM(downtime_cost_eur), 2) AS total_cost_eur
FROM Fact_Stoppage_Events
GROUP BY ___, ___
ORDER BY total_downtime_min DESC;

-- %%

-- ============================================================================
-- BOARD EXERCISE 3.2B: Publish Official View `v_stoppage_pareto` (OVER () Share!)
-- Add pareto_pct = each cause's share of total plant downtime using OVER ().
-- Target: pareto_pct sums to 100.0%. Fill in the 2 blanks (___):
-- ============================================================================
CREATE OR REPLACE VIEW v_stoppage_pareto AS
SELECT root_cause,
       stoppage_type,
       COUNT(*)                         AS incident_count,
       SUM(downtime_min)                AS total_downtime_min,
       ROUND(SUM(downtime_cost_eur), 2) AS total_cost_eur,
       -- Pareto % = (this cause's downtime / grand total downtime across all causes) x 100
       -- Inner SUM(...) aggregates per cause; outer SUM(...) OVER () sums across all causes without collapsing rows
       ROUND(SUM(downtime_min) * 100.0 / SUM(SUM(___)) OVER (), 2) AS pareto_pct
FROM Fact_Stoppage_Events
GROUP BY root_cause, stoppage_type
ORDER BY ___ DESC;

SELECT * FROM v_stoppage_pareto;

-- %%

-- ============================================================================
-- BOARD EXERCISE 3.3: Track A (COO) — Publish `v_night_shift_format_misallocation`
-- Slice v_oee_executive by Shift x Line x Bottle Format to pinpoint the worst OEE, reject rate, and EUR loss!
-- Target: S3 LINE_B GLASS_075 = 44.08% OEE! Fill in the 2 blanks (___):
-- ============================================================================
CREATE OR REPLACE VIEW v_night_shift_format_misallocation AS
SELECT shift_code, shift_name, line_code, filler_type, format_code, packaging_material,
       COUNT(*)             AS production_batches,
       SUM(bottled_units)   AS total_bottled,
       SUM(rejected_units)  AS total_rejected,
       -- Reject Rate (%) = total rejected bottles / total bottled units x 100 (::DOUBLE avoids integer division)
       ROUND(SUM(rejected_units)::DOUBLE / NULLIF(SUM(bottled_units), 0) * 100.0, 2) AS reject_rate_pct,
       -- Weighted OEE (%) at Shift x Line x Format grain = Availability x Performance x Quality x 100
       ROUND(SUM(operating_time_min) / NULLIF(SUM(planned_time_min), 0) *
             LEAST(1.0, SUM(bottled_units * nominal_cycle_time_sec) / NULLIF(SUM(operating_time_min) * 60.0, 0)) *
             (SUM(good_units)::DOUBLE / NULLIF(SUM(bottled_units), 0)) * 100.0, 2) AS weighted_oee_pct,
       -- Combined financial impact = unplanned downtime cost + scrapped bottle material cost
       ROUND(SUM(unplanned_downtime_cost_eur + ___), 2) AS total_loss_eur
FROM v_oee_executive
GROUP BY 1, 2, 3, 4, 5, 6 -- Shorthand for grouping by the first 6 SELECT columns (shift, line, format attributes)
ORDER BY shift_code, ___ ASC;

SELECT shift_code, line_code, format_code, reject_rate_pct, weighted_oee_pct, total_loss_eur
FROM v_night_shift_format_misallocation
ORDER BY weighted_oee_pct ASC
LIMIT 5;

-- %%

-- ============================================================================
-- BOARD EXERCISE 3.4: Track B (Maintenance) — Publish `v_valve_wear_stoppage_correlation`
-- Compare Unplanned stoppages above vs. below 150k valve cycles to test the wear cliff!
-- Target: >150k wear zone accounts for 94.31% of unplanned stoppages!
-- Fill in the 2 blanks (___):
-- ============================================================================
CREATE OR REPLACE VIEW v_valve_wear_stoppage_correlation AS
SELECT is_valve_wear_zone,
       -- Convert boolean TRUE/FALSE into a readable chart label for BI dashboards
       CASE WHEN is_valve_wear_zone THEN 'High Valve Wear (>150k cycles)' ELSE 'Normal Valve Wear (<=150k cycles)' END AS wear_zone,
       COUNT(*)                                              AS unplanned_stoppages,
       -- Share (%) = stops in this wear zone / total unplanned stops across both zones x 100
       ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) ___ (), 2)     AS stoppage_share_pct,
       ROUND(AVG(pre_stop_max_valve_cycles_k), 1)            AS avg_pre_stop_valve_cycles_k,
       ROUND(AVG(pre_stop_max_delta_temp_C), 2)              AS avg_delta_temp_C,
       ROUND(AVG(pre_stop_max_pressure_bar), 2)              AS avg_pressure_bar,
       SUM(downtime_min)                                     AS total_downtime_min,
       ROUND(SUM(downtime_cost_eur), 2)                      AS downtime_cost_eur
FROM Fact_Stoppage_Events
WHERE stoppage_type = '___'
GROUP BY is_valve_wear_zone
ORDER BY is_valve_wear_zone DESC;

SELECT * FROM v_valve_wear_stoppage_correlation;

-- %%

-- ============================================================================
-- CASE CLOSED (DEMO): Gold Weighted Process Telemetry (Zero Silver Back-Reach!)
-- Notice how `telemetry_readings` lets us compute exact weighted sensor averages
-- straight from our Gold view `v_oee_executive`! Run as-is:
-- ============================================================================
SELECT line_code,
       SUM(telemetry_readings) AS total_readings,
       -- Exact weighted mean = SUM(batch_avg x batch_readings) / SUM(batch_readings) (avoids unweighted AVG bias!)
       ROUND(SUM(avg_pressure_bar * telemetry_readings) / NULLIF(SUM(telemetry_readings), 0), 2)       AS weighted_pressure_bar,
       ROUND(SUM(avg_pasteurizer_temp_C * telemetry_readings) / NULLIF(SUM(telemetry_readings), 0), 2) AS weighted_pasteurizer_temp_C,
       ROUND(SUM(avg_delta_temp_C * telemetry_readings) / NULLIF(SUM(telemetry_readings), 0), 2)       AS weighted_delta_temp_C,
       MAX(max_valve_cycles_k) AS peak_valve_cycles_k
FROM v_oee_executive
GROUP BY line_code
ORDER BY line_code;

-- %%

-- ============================================================================
-- BOARD EXERCISE 4 (BONUS OLAP): Shift Handover Momentum with LAG()
-- Compare each shift's good_units to the IMMEDIATELY PREVIOUS shift on the same line.
-- Fill in the 2 blanks (___):
-- ============================================================================
WITH line_shift AS (
    SELECT f.date_key, f.shift_key, f.line_key, l.line_code, s.shift_code, SUM(f.good_units) AS good_units
    FROM Fact_Shift_Production f
    JOIN Dim_Line  l ON f.line_key = l.line_key
    JOIN Dim_Shift s ON f.shift_key = s.shift_key
    GROUP BY 1, 2, 3, 4, 5
)
SELECT date_key, line_code, shift_code, good_units,
       -- Look 1 shift backward within the same bottling line (ordered chronologically by date, then shift)
       ___(good_units, 1) OVER (PARTITION BY ___ ORDER BY date_key, shift_key) AS prev_shift_good_units,
       -- Shift-to-shift change: positive = output increased vs. previous shift; negative = output dropped
       good_units - LAG(good_units, 1) OVER (PARTITION BY line_key ORDER BY date_key, shift_key) AS delta_units
FROM line_shift
ORDER BY line_code, date_key, shift_key
LIMIT 8;
