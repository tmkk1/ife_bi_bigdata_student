-- %%
-- =========================================================================
-- NOUVELLE NOTION SQL #1A (DÉMO — Exécutez !) : Clés de substitution immuables (SEQUENCE)
-- Comment un vrai Data Warehouse crée-t-il des clés de substitution IMMUABLES ?
--   Pourquoi PAS ROW_NUMBER() OVER (ORDER BY line_id) ?
--     Si 'LINE_A1' arrive le mois prochain, un re-numérotage alphabétique décale LINE_B
--     de 2 -> 3 et corrompt silencieusement toutes les lignes de Faits historiques pointant sur 2 !
--   Standard Kimball — SEQUENCE + CREATE TABLE + ON CONFLICT DO NOTHING :
--     1. CREATE SEQUENCE seq_... START 1 -> générateur d'entiers auto-incrémenté.
--     2. CREATE TABLE ... (key INTEGER PRIMARY KEY DEFAULT nextval('seq_...'), code VARCHAR UNIQUE)
--        reprend 1 pour 1 vos contraintes schema.dbml !
--     3. INSERT INTO ... SELECT ... ON CONFLICT (code) DO NOTHING s'appuie sur la
--        contrainte UNIQUE pour ignorer les codes déjà chargés sans toucher aux clés existantes !
--   Note d'ingénierie : En production, on utilise MERGE (au lieu d'INSERT) pour gérer aussi
--     les mises à jour d'attributs (SCD Type 1/2) — nous gardons INSERT aujourd'hui par clarté.
-- =========================================================================

-- Voyez SEQUENCE conserver LINE_B = 2 même après l'arrivée de 'LINE_A1' !
DROP TABLE IF EXISTS demo_dim_line;
CREATE OR REPLACE TEMP SEQUENCE demo_seq START 1;
CREATE TEMP TABLE demo_dim_line (
    line_key  INTEGER PRIMARY KEY DEFAULT nextval('demo_seq'),
    line_code VARCHAR UNIQUE,
    line_name VARCHAR
);
INSERT INTO demo_dim_line (line_code, line_name)
SELECT line_id, line_name FROM stg_lines ORDER BY line_id;

-- Simulons le Jour 61 : l'usine achète 'LINE_A1' (alphabétiquement AVANT LINE_B !)
INSERT INTO demo_dim_line (line_code, line_name) VALUES ('LINE_A1', 'Nouvelle Ligne Pilote A1');
SELECT * FROM demo_dim_line ORDER BY line_key;
-- Observez : LINE_A1 reçoit la clé 5 ; LINE_B reste 2 POUR TOUJOURS !

-- %%
-- =========================================================================
-- NOUVELLE NOTION SQL #1B (DÉMO — Exécutez !) : Typage (::INTEGER) & clés md5()
--   • ::INTEGER convertit heures * 60 en entier exact (480 min).
--   • Les pipelines ELT modernes (ex. dbt) utilisent aussi des clés de hachage
--     déterministes comme md5(shift_id) en alternative sans état aux SEQUENCE !
-- =========================================================================
SELECT shift_id,
       planned_duration_hours,
       (planned_duration_hours * 60)::INTEGER AS planned_duration_min,
       md5(shift_id)                          AS dbt_style_hash_key
FROM stg_shifts;

-- %%
-- =========================================================================
-- CONSTRUCTION GOLD 1 (DÉMO — Exécutez !) : Matérialiser Dim_Line (4 lignes)
-- Objectif métier : Créer notre première Dimension Conforme fidèle à schema.dbml
--                   avec SEQUENCE + UNIQUE + ON CONFLICT DO NOTHING !
-- Après exécution, cliquez Rafraîchir dans l'explorateur à gauche -> Dim_Line !
-- (Bonus : Relancez cette cellule DEUX fois -> ON CONFLICT (line_code) DO NOTHING crée 0 doublon !)
-- =========================================================================
CREATE SEQUENCE IF NOT EXISTS seq_line_key START 1;

CREATE TABLE IF NOT EXISTS Dim_Line (
    line_key                  INTEGER PRIMARY KEY DEFAULT nextval('seq_line_key'),
    line_code                 VARCHAR UNIQUE,
    line_name                 VARCHAR,
    filler_type               VARCHAR,
    nominal_cycle_time_sec    DOUBLE,
    hourly_operating_cost_eur DOUBLE
);

INSERT INTO Dim_Line (line_code, line_name, filler_type, nominal_cycle_time_sec, hourly_operating_cost_eur)
SELECT s.line_id,
       s.line_name,
       s.filler_type,
       s.nominal_cycle_time_sec,
       s.hourly_operating_cost_eur
FROM stg_lines s
ORDER BY s.line_id
ON CONFLICT (line_code) DO NOTHING;

SELECT * FROM Dim_Line ORDER BY line_key;

-- %%
-- =========================================================================
-- CONSTRUCTION GOLD 2A (Complétez les 2 trous ___) : Matérialiser Dim_Shift (3 lignes)
-- Objectif métier : Matérialiser la Dimension Poste (480 min) avec ses
--                   clés SEQUENCE immuables (1, 2, 3) fidèles à schema.dbml !
-- =========================================================================
CREATE SEQUENCE IF NOT EXISTS seq_shift_key START 1;

CREATE TABLE IF NOT EXISTS Dim_Shift (
    shift_key            INTEGER PRIMARY KEY DEFAULT nextval('___'),
    shift_code           VARCHAR UNIQUE,
    shift_name           VARCHAR,
    start_time           VARCHAR,
    end_time             VARCHAR,
    planned_duration_min INTEGER
);

INSERT INTO Dim_Shift (shift_code, shift_name, start_time, end_time, planned_duration_min)
SELECT s.shift_id,
       s.shift_name,
       s.start_time,
       s.end_time,
       (s.___ * 60)::INTEGER
FROM stg_shifts s
ORDER BY s.shift_id
ON CONFLICT (shift_code) DO NOTHING;

SELECT * FROM Dim_Shift ORDER BY shift_key;

-- %%
-- =========================================================================
-- CONSTRUCTION GOLD 2B (Complétez les 2 trous ___) : Matérialiser Dim_Format (3 lignes)
-- Objectif métier : Matérialiser la Dimension Format Bouteille avec ses
--                   clés SEQUENCE immuables (1, 2, 3) fidèles à schema.dbml !
-- =========================================================================
CREATE SEQUENCE IF NOT EXISTS seq_format_key START 1;

CREATE TABLE IF NOT EXISTS Dim_Format (
    format_key           INTEGER PRIMARY KEY DEFAULT nextval('___'),
    format_code          VARCHAR UNIQUE,
    format_name          VARCHAR,
    packaging_material   VARCHAR,
    target_hourly_output INTEGER,
    unit_reject_cost_eur DOUBLE
);

INSERT INTO Dim_Format (format_code, format_name, packaging_material, target_hourly_output, unit_reject_cost_eur)
SELECT f.format_code,
       f.format_name,
       f.packaging_material,
       f.target_hourly_output,
       f.unit_reject_cost_eur
FROM ___ f
ORDER BY f.format_code
ON CONFLICT (format_code) DO NOTHING;

SELECT * FROM Dim_Format ORDER BY format_key;

-- %%
-- =========================================================================
-- NOUVELLE NOTION SQL #2 (DÉMO — Exécutez !) : Calendrier & Exception Clé Intelligente
-- Dim_Date est LA grande exception Kimball où une clé entière signifiante (20261001)
-- surpasse SEQUENCE : les dates ne changent jamais, se trient naturellement et restent lisibles !
--   1. generate_series(début, fin, INTERVAL '1 DAY') crée une liste de dates ;
--      unnest(...) transforme cette liste en 1 ligne par jour !
--   2. strftime(cal_date, '%Y%m%d')::INTEGER formate 2026-10-01 -> 20261001 !
--   3. CASE WHEN ... THEN ... ELSE ... END est le SI/SINON du SQL
--      (dans DuckDB, dayofweek() renvoie 0 = dimanche et 6 = samedi).
-- =========================================================================
WITH sample_5_days AS (
    SELECT unnest(generate_series(DATE '2026-10-01', DATE '2026-10-05', INTERVAL '1 DAY'))::DATE AS cal_date
)
SELECT strftime(cal_date, '%Y%m%d')::INTEGER AS date_key,
       cal_date                              AS calendar_date,
       dayname(cal_date)                     AS day_of_week,
       dayofweek(cal_date)                   AS dow_num,
       CASE WHEN dayofweek(cal_date) IN (0, 6) THEN TRUE ELSE FALSE END AS is_weekend
FROM sample_5_days;

-- %%
-- =========================================================================
-- CONSTRUCTION GOLD 3 (2 trous ___) : Matérialiser Dim_Date sur 60 jours
-- Objectif métier : Bâtir un calendrier conforme continu partagé par nos
--                   3 tables de Faits Gold, avec clé entière AAAAMMJJ !
-- =========================================================================
CREATE OR REPLACE TABLE Dim_Date AS
WITH bounds AS (
    SELECT MIN(operational_shift_date)::DATE AS min_d,
           MAX(operational_shift_date)::DATE AS max_d
    FROM stg_telemetry
),
dates AS (
    SELECT unnest(generate_series(min_d, max_d, INTERVAL '1 DAY'))::DATE AS cal_date
    FROM bounds
)
SELECT strftime(cal_date, '___')::INTEGER AS date_key,
       cal_date                           AS calendar_date,
       dayname(cal_date)                  AS day_of_week,
       dayofmonth(cal_date)               AS day_of_month,
       monthname(cal_date)                AS month_name,
       quarter(cal_date)                  AS quarter,
       year(cal_date)                     AS year,
       CASE WHEN dayofweek(cal_date) IN (0, 6) THEN ___ ELSE FALSE END AS is_weekend
FROM dates;

SELECT COUNT(*) AS total_days,
       SUM(CASE WHEN is_weekend THEN 1 ELSE 0 END) AS weekend_days,
       MIN(date_key) AS first_key,
       MAX(date_key) AS last_key
FROM Dim_Date;

-- %%
-- =========================================================================
-- NOUVELLE NOTION SQL #3 (DÉMO — Exécutez !) : Jointure sur Plage Horaire
-- Pour enrichir chaque panne de Fact_Stoppage_Events avec l'état machine juste
-- avant l'arrêt, on joint sur la ligne ET sur une fenêtre de 2 heures :
--     ON c.line_code = t.line_id
--    AND t.timestamp BETWEEN (c.event_date - INTERVAL '2 HOURS') AND c.event_date
--
-- Aperçu : Voir les relevés PLC 15 min dans les 2 heures AVANT le ticket
--          STOP-20260021 ! Observez que valve_cycles_k dépasse déjà 150k !
-- =========================================================================
SELECT c.log_id, c.event_date AS breakdown_time,
       t.timestamp AS plc_reading_time,
       t.valve_cycles_k, t.delta_temp_C, t.filler_pressure_bar
FROM stg_stoppages c
LEFT JOIN stg_telemetry t
    ON c.line_code = t.line_id
   AND t.timestamp BETWEEN (c.event_date - INTERVAL '2 HOURS') AND c.event_date
WHERE c.log_id = 'STOP-20260021'
ORDER BY t.timestamp;

-- %%
-- =========================================================================
-- CONSTRUCTION GOLD 4 (4 trous ___) : Matérialiser Fact_Stoppage_Events
-- Objectif métier : Créer notre table de Faits événementielle (289 tickets) :
--   • Remplacer les codes texte par les clés entières Dim_Line, Dim_Date, Dim_Shift !
--   • Enrichir chaque ticket avec les pics PLC des 2h précédentes (usure, ΔT, pression) !
--   • Marquer is_valve_wear_zone = TRUE lorsque pre_stop_max_valve_cycles_k > 150 !
-- =========================================================================
CREATE OR REPLACE SEQUENCE seq_log_key START 1;
CREATE OR REPLACE TABLE Fact_Stoppage_Events AS
WITH pre_stop AS (
    SELECT c.log_id,
           MAX(t.valve_cycles_k)                AS pre_stop_max_valve_cycles_k,
           ROUND(MAX(t.delta_temp_C), 2)        AS pre_stop_max_delta_temp_C,
           ROUND(MAX(t.filler_pressure_bar), 2) AS pre_stop_max_pressure_bar
    FROM stg_stoppages c
    LEFT JOIN stg_telemetry t
        ON c.line_code = t.line_id
       AND t.timestamp BETWEEN (c.event_date - INTERVAL '2 HOURS') AND c.event_date
    GROUP BY c.log_id
)
SELECT nextval('seq_log_key')::INTEGER AS log_key,
       c.log_id,
       d.date_key,
       s.shift_key,
       l.line_key,
       c.event_date AS event_timestamp,
       c.stoppage_type,
       c.root_cause,
       c.technician_team,
       c.downtime_min,
       ROUND((c.downtime_min / 60.0) * l.hourly_operating_cost_eur, 2) AS downtime_cost_eur,
       COALESCE(ps.pre_stop_max_valve_cycles_k, 0)   AS pre_stop_max_valve_cycles_k,
       COALESCE(ps.pre_stop_max_delta_temp_C, 0.0)   AS pre_stop_max_delta_temp_C,
       COALESCE(ps.pre_stop_max_pressure_bar, 0.0)   AS pre_stop_max_pressure_bar,
       CASE WHEN COALESCE(ps.pre_stop_max_valve_cycles_k, 0) > ___ THEN TRUE ELSE FALSE END AS is_valve_wear_zone
FROM stg_stoppages c
JOIN Dim_Line  l  ON c.line_code = l.___
JOIN Dim_Date  d  ON c.operational_shift_date::DATE = d.___
JOIN Dim_Shift s  ON c.shift_code = s.___
LEFT JOIN pre_stop ps ON c.log_id = ps.log_id
ORDER BY c.event_date, c.log_id;

SELECT COUNT(*) AS total_events,
       SUM(CASE WHEN is_valve_wear_zone AND stoppage_type = 'Unplanned' THEN 1 ELSE 0 END) AS high_wear_unplanned
FROM Fact_Stoppage_Events;

-- %%
-- =========================================================================
-- NOUVELLE NOTION SQL #4 (DÉMO — Exécutez !) : Fenêtre PARTITION BY + NULLIF + LEAST/GREATEST
-- Problème : Parfois UN poste de 8h (480 min) produit DEUX formats (ex. PET_05 puis
--            GLASS_075). Donner 480 min aux deux lignes doublerait la capacité !
-- Solution : SUM(format_slots) OVER (PARTITION BY cal_date, shift_code, line_id)
--            additionne les créneaux de CE poste SANS fusionner les lignes de formats !
--            • NULLIF(denom, 0) empêche toute division par zéro.
--            • LEAST(a, b) / GREATEST(a, b) bornent proprement les durées >= 0.
--
-- Aperçu : Voyez 2 formats d'un MÊME poste partager exactement 480,0 min via time_share !
-- =========================================================================
WITH format_agg AS (
    SELECT operational_shift_date::DATE AS cal_date, shift_code, line_id, bottle_format,
           COUNT(*) AS format_slots
    FROM stg_telemetry
    GROUP BY 1, 2, 3, 4
),
with_share AS (
    SELECT *,
           SUM(format_slots) OVER (PARTITION BY cal_date, shift_code, line_id) AS shift_total_slots,
           format_slots::DOUBLE / NULLIF(SUM(format_slots) OVER (PARTITION BY cal_date, shift_code, line_id), 0) AS time_share
    FROM format_agg
)
SELECT cal_date, shift_code, line_id, bottle_format,
       format_slots, shift_total_slots,
       ROUND(time_share, 4)         AS time_share,
       ROUND(480.0 * time_share, 2) AS prorated_planned_min
FROM with_share
WHERE time_share < 1.0
ORDER BY cal_date, shift_code, line_id
LIMIT 8;

-- %%
-- =========================================================================
-- CONSTRUCTION GOLD 5 (5 trous ___) : Matérialiser Fact_Shift_Production
-- Objectif métier : Créer notre table de Faits agrégée (Date x Poste x Ligne x Format,
--                   1 010 lignes) avec capacité proratisée à 480,0 min ET telemetry_readings
--                   pour des moyennes pondérées exactes en Gold !
-- =========================================================================
CREATE OR REPLACE SEQUENCE seq_fact_id START 1;
CREATE OR REPLACE TABLE Fact_Shift_Production AS
WITH format_agg AS (
    SELECT operational_shift_date::DATE AS cal_date, shift_code, line_id, bottle_format,
           COUNT(*) AS format_slots,
           SUM(bottled_units) AS bottled_units,
           SUM(rejected_units) AS rejected_units,
           ROUND(AVG(filler_pressure_bar), 2) AS avg_pressure_bar,
           ROUND(AVG(pasteurizer_temp_C), 2) AS avg_pasteurizer_temp_C,
           ROUND(AVG(delta_temp_C), 2) AS avg_delta_temp_C,
           ROUND(AVG(valve_cycles_k), 1) AS avg_valve_cycles_k,
           MAX(valve_cycles_k) AS max_valve_cycles_k
    FROM stg_telemetry
    GROUP BY 1, 2, 3, 4
),
prorated AS (
    SELECT *, format_slots::DOUBLE / NULLIF(SUM(format_slots) OVER (PARTITION BY cal_date, shift_code, line_id), 0) AS time_share
    FROM format_agg
),
stop_shift AS (
    SELECT operational_shift_date::DATE AS cal_date, shift_code, line_code,
           SUM(CASE WHEN stoppage_type = 'Unplanned' THEN downtime_min ELSE 0 END) AS unplanned_min,
           SUM(CASE WHEN stoppage_type != 'Unplanned' THEN downtime_min ELSE 0 END) AS planned_maint_min
    FROM stg_stoppages
    GROUP BY 1, 2, 3
)
SELECT nextval('seq_fact_id')::INTEGER AS fact_id,
       d.date_key, s.shift_key, l.line_key, fmt.format_key,
       ROUND(480.0 * pr.time_share, 2) AS planned_time_min,
       ROUND(LEAST(480.0 * pr.time_share, COALESCE(ss.unplanned_min, 0.0) * pr.time_share), 2) AS unplanned_downtime_min,
       ROUND(GREATEST(0.0, (480.0 - COALESCE(ss.unplanned_min, 0.0) - COALESCE(ss.planned_maint_min, 0.0)) * pr.time_share), 2) AS operating_time_min,
       pr.bottled_units,
       (pr.bottled_units - pr.___) AS good_units,
       pr.rejected_units,
       pr.format_slots AS telemetry_readings,
       pr.avg_pressure_bar, pr.avg_pasteurizer_temp_C, pr.avg_delta_temp_C,
       pr.avg_valve_cycles_k, pr.max_valve_cycles_k,
       ROUND((COALESCE(ss.unplanned_min, 0.0) * pr.time_share / 60.0) * l.hourly_operating_cost_eur, 2) AS unplanned_downtime_cost_eur,
       ROUND(pr.rejected_units * fmt.unit_reject_cost_eur, 2) AS reject_material_cost_eur
FROM prorated pr
JOIN Dim_Date   d   ON pr.cal_date = d.___
JOIN Dim_Shift  s   ON pr.shift_code = s.___
JOIN Dim_Line   l   ON pr.line_id = l.___
JOIN Dim_Format fmt ON pr.bottle_format = fmt.___
LEFT JOIN stop_shift ss
       ON pr.cal_date = ss.cal_date
      AND pr.shift_code = ss.shift_code
      AND pr.line_id = ss.line_code
ORDER BY pr.cal_date, pr.shift_code, pr.line_id, pr.bottle_format;

SELECT COUNT(*) AS fact_rows,
       SUM(bottled_units) AS total_bottles,
       ROUND(SUM(planned_time_min), 1) AS total_planned_min
FROM Fact_Shift_Production;

-- %%
-- =========================================================================
-- CONSTRUCTION GOLD 6 (4 trous ___) : Matérialiser Fact_Telemetry_15min (Atomique)
-- Principe Kimball : Le confort analytique prime sur la non-redondance !
-- Garder À LA FOIS Fact_Telemetry_15min (23k relevés 15 min) ET Fact_Shift_Production
-- (1 010 lignes poste-format) en Gold garantit que la BI ne lit JAMAIS Silver !
-- =========================================================================
CREATE OR REPLACE SEQUENCE seq_telemetry_key START 1;
CREATE OR REPLACE TABLE Fact_Telemetry_15min AS
SELECT nextval('seq_telemetry_key')::INTEGER AS telemetry_key,
       d.date_key, s.shift_key, l.line_key, fmt.format_key,
       t.timestamp AS event_timestamp,
       t.ambient_temp_C, t.pasteurizer_temp_C, t.delta_temp_C,
       t.conveyor_speed_bpm, t.filler_pressure_bar, t.valve_cycles_k,
       t.bottled_units, t.rejected_units, t.is_imputed_flag
FROM stg_telemetry t
JOIN Dim_Date   d   ON t.operational_shift_date::DATE = d.___
JOIN Dim_Shift  s   ON t.shift_code = s.___
JOIN Dim_Line   l   ON t.line_id = l.___
JOIN Dim_Format fmt ON t.bottle_format = fmt.___
ORDER BY t.timestamp, t.line_id;

SELECT COUNT(*) AS atomic_rows,
       SUM(CASE WHEN is_imputed_flag THEN 1 ELSE 0 END) AS imputed_temps,
       MAX(valve_cycles_k) AS max_valve_k
FROM Fact_Telemetry_15min;

-- %%
-- =========================================================================
-- AUDIT GOLD A (DÉMO — Exécutez !) : Intégrité Référentielle (0 clé orpheline !)
-- Contrôler l'absence de clés étrangères orphelines dans Fact_Shift_Production (cible : 0 !).
-- =========================================================================
SELECT COUNT(*) AS orphan_fk_rows
FROM Fact_Shift_Production f
LEFT JOIN Dim_Date   d   ON f.date_key = d.date_key
LEFT JOIN Dim_Shift  s   ON f.shift_key = s.shift_key
LEFT JOIN Dim_Line   l   ON f.line_key = l.line_key
LEFT JOIN Dim_Format fmt ON f.format_key = fmt.format_key
WHERE d.date_key IS NULL OR s.shift_key IS NULL OR l.line_key IS NULL OR fmt.format_key IS NULL;

-- %%
-- =========================================================================
-- AUDIT GOLD B (DÉMO — Exécutez !) : Invariant de Capacité 480,0 Min / Poste
-- Vérifier que chaque (date, poste, ligne) somme exactement à 480,0 min
-- (écart maximal à 480,0 DOIT être < 0,05 min !).
-- =========================================================================
SELECT COUNT(*) AS total_line_shifts,
       ROUND(MIN(shift_planned_min), 2) AS min_shift_min,
       ROUND(MAX(shift_planned_min), 2) AS max_shift_min,
       ROUND(MAX(ABS(shift_planned_min - 480.0)), 4) AS max_error_from_480
FROM (
    SELECT date_key, shift_key, line_key, SUM(planned_time_min) AS shift_planned_min
    FROM Fact_Shift_Production
    GROUP BY 1, 2, 3
);
