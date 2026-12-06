-- %%
-- =========================================================================
-- MISSION 0A (START HERE — Your Very First SQL Query! SELECT ... FROM ...)
-- Business Goal: Before computing any KPIs, inspect our 4 bottling lines
--                and their hourly operating costs.
-- =========================================================================
SELECT line_id, line_name, filler_type, hourly_operating_cost_eur
FROM stg_lines;

-- %%
-- =========================================================================
-- MISSION 0B (WHERE + LIMIT — Filter Rows & Preview Top 5)
-- Business Goal: Preview 5 raw breakdown tickets on LINE_B.
-- =========================================================================
SELECT log_id, operational_shift_date, shift_code, line_code, root_cause, downtime_min
FROM stg_stoppages
WHERE line_code = 'LINE_B'
LIMIT 5;

-- %%
-- =========================================================================
-- MISSION 1 (DEMO — Your First Aggregation with GROUP BY)
-- Business Goal: How much total downtime comes from Unplanned breakdowns
--                versus scheduled Preventive maintenance?
-- =========================================================================
SELECT stoppage_type,
       COUNT(*)          AS incident_count,
       SUM(downtime_min) AS total_downtime_min
FROM stg_stoppages
GROUP BY stoppage_type
ORDER BY total_downtime_min DESC;

-- %%
-- =========================================================================
-- MISSION 2 (WHERE + ORDER BY + LIMIT): Top 5 Longest Unplanned Breakdowns
-- Business Goal: Maintenance wants to review the 5 single worst unplanned
--                breakdowns first to understand our maximum repair delays.
-- Task: Fill in the 3 blanks (___) and run!
-- =========================================================================
SELECT log_id, line_code, root_cause, downtime_min
FROM stg_stoppages
WHERE stoppage_type = '___'
ORDER BY ___ DESC, log_id
LIMIT ___;

-- %%
-- =========================================================================
-- MISSION 3 (GROUP BY + SUM + AVG): Test Claim #1 — Is LINE_A Really the Worst?
-- Business Goal: Management blames LINE_A for most downtime. Rank every
--                bottling line by total unplanned downtime minutes (total_min)
--                and average repair duration (mttr_min) to test their claim!
-- =========================================================================
SELECT line_code,
       COUNT(*)                    AS stoppages,
       SUM(___)                    AS total_min,
       ROUND(AVG(downtime_min), 2) AS mttr_min
FROM stg_stoppages
WHERE stoppage_type = 'Unplanned'
GROUP BY ___
ORDER BY ___ DESC;

-- %%
-- =========================================================================
-- MISSION 4A (GROUP BY + HAVING): Isolate Chronic Failure Root Causes
-- Business Goal: Maintenance has a tight engineering budget—find ONLY the
--                root causes that triggered MORE THAN 20 unplanned breakdowns.
-- Reminder: WHERE filters raw rows BEFORE grouping; HAVING filters groups AFTER!
-- =========================================================================
SELECT root_cause,
       ___ AS incident_count,
       ___ AS total_min
FROM stg_stoppages
WHERE ___
GROUP BY ___
HAVING ___
ORDER BY total_min DESC;

-- %%
-- =========================================================================
-- MISSION 4B (GROUP BY + AVG): Test Claim #2 — Are Night Shifts (S3) Really Fine?
-- Business Goal: Management also claimed "our night shifts seem fine."
--                Rank our 3 work shifts (S1, S2, S3) by total unplanned downtime
--                and average repair duration (mttr_min) to check the real numbers!
-- =========================================================================
SELECT ___,
       COUNT(*)                    AS stoppages,
       SUM(downtime_min)           AS total_min,
       ROUND(AVG(downtime_min), 2) AS mttr_min
FROM stg_stoppages
WHERE stoppage_type = '___'
GROUP BY ___
ORDER BY total_min DESC;

-- %%
-- =========================================================================
-- JOIN TYPES PRIMER — Step 1 (Read & Run Demo before Missions 5–6!)
--   1. INNER JOIN      -> Keep ONLY rows that match in BOTH tables (A ∩ B).
--   2. LEFT JOIN       -> Keep ALL rows from the LEFT table; fill NULLs if
--                         no match exists on the right (use COALESCE(..., 0)!).
--   3. RIGHT JOIN      -> Mirror of LEFT JOIN (rarely used — put main table on LEFT!).
--   4. FULL OUTER JOIN -> Keep ALL rows from BOTH tables (useful for DQ audits).
--
-- Mini-Demo (Smoking Gun!): Did EVERY bottling line get Preventive maintenance?
--   Step 1: Filter Preventive logs cleanly with WHERE into view stg_preventive_stops.
-- =========================================================================
CREATE OR REPLACE VIEW stg_preventive_stops AS
SELECT log_id, line_code, root_cause, downtime_min
FROM stg_stoppages
WHERE stoppage_type = 'Preventive';

SELECT * FROM stg_preventive_stops LIMIT 5;

-- %%
-- =========================================================================
-- JOIN TYPES PRIMER — Step 2A (INNER JOIN — Watch LINE_B Disappear!)
-- Notice: ONLY 3 lines appear — LINE_B SILENTLY DISAPPEARS because it had
--         zero Preventive maintenance rows to match!
-- =========================================================================
SELECT l.line_id, l.line_name, COUNT(p.log_id) AS preventive_overhauls
FROM stg_lines l
INNER JOIN stg_preventive_stops p
    ON l.line_id = p.line_code
GROUP BY l.line_id, l.line_name
ORDER BY l.line_id;

-- %%
-- =========================================================================
-- JOIN TYPES PRIMER — Step 2B (LEFT JOIN — Exposes LINE_B = 0 Overhauls!)
-- Notice: ALL 4 lines survive — exposing LINE_B = 0 preventive overhauls!
-- =========================================================================
SELECT l.line_id, l.line_name, COUNT(p.log_id) AS preventive_overhauls
FROM stg_lines l
LEFT JOIN stg_preventive_stops p
    ON l.line_id = p.line_code
GROUP BY l.line_id, l.line_name
ORDER BY l.line_id;

-- %%
-- =========================================================================
-- MISSION 5 (INNER JOIN): Translate Breakdown Minutes into Euros (€)
-- Business Goal: The COO makes investment decisions in Euros, not minutes!
--                Enrich stg_stoppages (s) with each line's name, filler type,
--                and hourly_operating_cost_eur from stg_lines (l).
-- =========================================================================
SELECT s.line_code,
       l.line_name,
       l.filler_type,
       COUNT(*)                                       AS stoppages,
       SUM(s.downtime_min)                            AS total_min,
       ROUND(SUM((s.downtime_min / 60.0) * l.___), 2) AS downtime_cost_eur
FROM stg_stoppages s
INNER JOIN ___ l
    ON s.line_code = l.___
WHERE s.stoppage_type = 'Unplanned'
GROUP BY s.line_code, l.line_name, l.filler_type
ORDER BY downtime_cost_eur DESC;

-- %%
-- =========================================================================
-- MISSION 6A — Block 1 (CTE Building Block: all_line_shifts -> 720 Rows!)
-- Business Goal: The Plant Director asks:
--   "Over 60 days, what % of our scheduled shifts ran COMPLETELY breakdown-free?"
--
-- Block 1 lists every scheduled (date, shift, line) that ran -> 720 total line-shifts.
-- In Mission 6B, we wrap Block 1 and Block 2 inside a CTE (WITH name AS (...))!
-- =========================================================================
SELECT DISTINCT operational_shift_date, shift_code, line_id
FROM stg_telemetry
ORDER BY 1, 2, 3;

-- %%
-- =========================================================================
-- MISSION 6A — Block 2 (CTE Building Block: shift_stops -> 210 Rows!)
-- Block 2 sums unplanned downtime per (date, shift, line) -> only 210 shifts
-- had a breakdown (meaning 510 shifts ran completely clean!).
-- =========================================================================
SELECT operational_shift_date, shift_code, line_code,
       SUM(downtime_min) AS unplanned_min
FROM stg_stoppages
WHERE stoppage_type = 'Unplanned'
GROUP BY operational_shift_date, shift_code, line_code
ORDER BY 1, 2, 3;

-- %%
-- =========================================================================
-- MISSION 6B (CTE + LEFT JOIN + COALESCE + % Clean Shifts!)
-- Business Goal: Combine Block 1 (720 scheduled shifts) and Block 2 (210 shifts
--                with stoppages) using a WITH (CTE) + LEFT JOIN so clean shifts
--                are NOT erased, and compute pct_clean_shifts!
-- Tip: You can still highlight either inner SELECT inside WITH and press Cmd/Ctrl+Shift+Enter!
-- =========================================================================
WITH all_line_shifts AS (
    SELECT DISTINCT operational_shift_date, shift_code, line_id
    FROM stg_telemetry
),
shift_stops AS (
    SELECT operational_shift_date, shift_code, line_code,
           SUM(downtime_min) AS unplanned_min
    FROM stg_stoppages
    WHERE stoppage_type = 'Unplanned'
    GROUP BY operational_shift_date, shift_code, line_code
)
SELECT COUNT(*)                                                          AS total_line_shifts,
       COUNT(st.unplanned_min)                                           AS shifts_with_stoppage,
       COUNT(*) - COUNT(st.unplanned_min)                                AS clean_shifts,
       ROUND((COUNT(*) - COUNT(st.unplanned_min)) * 100.0 / COUNT(*), 2) AS pct_clean_shifts,
       SUM(___(st.unplanned_min, 0))                                     AS total_unplanned_min
FROM all_line_shifts ls
___ JOIN shift_stops st
    ON ls.operational_shift_date = st.operational_shift_date
   AND ls.shift_code = st.shift_code
   AND ls.line_id = st.line_code;

-- %%
-- =========================================================================
-- MISSION 6C (CTE + CROSS JOIN): Pareto % Share of Unplanned Downtime
-- Business Goal: The Head of Maintenance wants the exact % share of each
--                unplanned root cause so she can justify CapEx on the top 2!
-- How to do % of total cleanly with CTEs (no Window Functions needed yet!):
--   • CTE 1 (cause_totals): total minutes per root_cause (4 rows).
--   • CTE 2 (grand_total):  one single row with plant_total_min (22,260 min).
--   • CROSS JOIN attaches that 1 grand-total number to every row so you can divide!
--     (In Lab 06, you will also learn the Window Function OVER () shortcut!)
-- =========================================================================
WITH cause_totals AS (
    SELECT root_cause,
           COUNT(*)          AS incident_count,
           SUM(downtime_min) AS total_min
    FROM stg_stoppages
    WHERE stoppage_type = '___'
    GROUP BY root_cause
),
grand_total AS (
    SELECT SUM(___) AS plant_total_min
    FROM cause_totals
)
SELECT c.root_cause,
       c.incident_count,
       c.total_min,
       ROUND(c.total_min * 100.0 / g.___, 2) AS downtime_share_pct
FROM cause_totals c
CROSS JOIN grand_total g
ORDER BY c.total_min DESC;

-- %%
-- =========================================================================
-- LIVE CLASSROOM POLL (DEMO — STOP & VOTE BEFORE RUNNING!):
-- Business Danger: What happens if someone skips Dimensional Modeling and
--                  naively JOINs 15-min stg_telemetry (23,000 rows) directly
--                  to stg_stoppages? (Remember: true unplanned downtime = 22,260 min!)
-- =========================================================================
SELECT COUNT(*)                                 AS joined_rows,
       SUM(st.downtime_min)                     AS FAKE_inflated_downtime_min,
       ROUND(SUM(st.downtime_min) / 22260.0, 1) AS inflation_multiplier
FROM stg_telemetry t
JOIN stg_stoppages st
  ON t.operational_shift_date = st.operational_shift_date
 AND t.shift_code = st.shift_code
 AND t.line_id = st.line_code
WHERE st.stoppage_type = 'Unplanned';

-- %%
-- =========================================================================
-- OPTIONAL SPEED SPRINT #1 (LEFT JOIN): Which Packaging Material Has Most Rejects?
-- Business Goal: Starting FROM our 3 bottle formats (stg_formats), compute
--                total bottled units, rejected units, and reject_rate_pct!
-- Reading-Order Habit: Put your main business catalog FIRST in FROM, then
--                      pull its production activity via LEFT JOIN.
-- =========================================================================
SELECT f.format_code,
       f.packaging_material,
       SUM(t.bottled_units)                                           AS total_bottled,
       SUM(t.rejected_units)                                          AS total_rejected,
       ROUND(SUM(t.rejected_units) * 100.0 / SUM(t.bottled_units), 2) AS reject_rate_pct
FROM ___ f
LEFT JOIN stg_telemetry t
    ON f.___ = t.bottle_format
GROUP BY f.format_code, f.packaging_material
ORDER BY reject_rate_pct DESC;

-- %%
-- =========================================================================
-- OPTIONAL SPEED SPRINT #2 (GROUP BY): Which Technician Team Carries the Load?
-- Business Goal: Compare total unplanned breakdowns and repair minutes handled
--                by each maintenance team.
-- =========================================================================
SELECT technician_team,
       COUNT(*)          AS stoppages,
       SUM(downtime_min) AS total_min
FROM stg_stoppages
WHERE stoppage_type = '___'
GROUP BY ___
ORDER BY total_min DESC;
