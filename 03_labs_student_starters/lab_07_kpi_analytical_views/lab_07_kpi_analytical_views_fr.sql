-- ============================================================================
-- CONCEPT #1 (DÉMO) : Pourquoi une VUE SQL ? -> Publier `v_oee_executive`
-- Une VIEW stocke une formule gouvernée (0 espace disque supplémentaire !) afin
-- que chaque graphique et directeur obtienne exactement le même OEE.
-- Exécutez telle quelle, puis cliquez sur Refresh dans l'explorateur à gauche !
-- ============================================================================
CREATE OR REPLACE VIEW v_oee_executive AS
SELECT d.calendar_date, s.shift_code, s.shift_name, l.line_code, l.line_name, l.filler_type,
       l.nominal_cycle_time_sec, fmt.format_code, fmt.packaging_material, f.planned_time_min, f.operating_time_min,
       f.unplanned_downtime_min, f.bottled_units, f.good_units, f.rejected_units,
       f.telemetry_readings, f.avg_pressure_bar, f.avg_pasteurizer_temp_C, f.avg_delta_temp_C,
       f.avg_valve_cycles_k, f.max_valve_cycles_k,
       f.unplanned_downtime_cost_eur, f.reject_material_cost_eur,
       -- Disponibilité = temps_actif / temps_planifié (NULLIF transforme 0 en NULL pour éviter la division par zéro)
       ROUND(f.operating_time_min / NULLIF(f.planned_time_min, 0), 4) AS availability_ratio,
       -- Performance = temps_cycle_théorique_sec / temps_actif_sec (* 60.0 convertit min -> sec ; LEAST plafonne à 1.0 = 100 %)
       LEAST(1.0, ROUND((f.bottled_units * l.nominal_cycle_time_sec) / NULLIF(f.operating_time_min * 60.0, 0), 4)) AS performance_ratio,
       -- Qualité = bonnes_unités / unités_produites (::DOUBLE force une division décimale au lieu d'une division entière)
       ROUND(f.good_units::DOUBLE / NULLIF(f.bottled_units, 0), 4) AS quality_ratio,
       -- OEE (%) = Disponibilité x Performance x Qualité x 100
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
-- EXERCICE AU TABLEAU 1.1 (SONDAGE) : Piège de la moyenne des moyennes !
-- Avant d'exécuter : votez — l'OEE naïf AVG(oee_pct) ou pondéré est-il plus élevé ?
-- Complétez les 2 blancs (___) pour comparer AVG naïf vs. OEE pondéré :
-- ============================================================================
SELECT ROUND(___(oee_pct), 2) AS WRONG_naive_avg_oee_pct,
       -- Ratio de sommes : SUM(numérateurs) / SUM(dénominateurs) pondère chaque lot par sa durée et son volume réels
       ROUND(
           (SUM(operating_time_min) / NULLIF(SUM(___), 0)) *                                                      -- Disponibilité pondérée
           LEAST(1.0, SUM(bottled_units * nominal_cycle_time_sec) / NULLIF(SUM(operating_time_min) * 60.0, 0)) * -- Performance pondérée
           (SUM(good_units)::DOUBLE / NULLIF(SUM(bottled_units), 0)) * 100.0, 2                                  -- Qualité pondérée x 100
       ) AS TRUE_weighted_oee_pct
FROM v_oee_executive;

-- %%

-- ============================================================================
-- SECTION 2 (EXERCICES 2A -> 2B -> 2C) : SYNTHÈSE FIABILITÉ (MTTR & MTBF)
-- Objectif métier : Calculer le MTTR (temps moyen de réparation), le MTBF
--   (heures de marche entre deux pannes) et le coût d'arrêt imprévu (€) par
--   ligne + une ligne Total Usine.
-- Pourquoi 3 étapes ? Les heures de marche sont dans Fact_Shift_Production
--   (1 010 lignes) et les pannes dans Fact_Stoppage_Events (289 lignes) :
--   joindre deux tables de Faits directement multiplie les chiffres (fan-out) !
--   On pré-agrège donc chaque table à 1 ligne par ligne (2A & 2B), puis on les
--   joint proprement avec un Total Usine en 2C.
--
-- EXERCICE AU TABLEAU 2A : Brique 1 — Heures de marche totales par ligne (4 lignes)
-- Complétez les 2 blancs (___) :
-- ============================================================================
SELECT line_key,
       ROUND(___(operating_time_min) / 60.0, 1) AS op_hrs
FROM Fact_Shift_Production
GROUP BY ___
ORDER BY line_key;

-- %%

-- ============================================================================
-- EXERCICE AU TABLEAU 2B : Anti-Fan-Trap Étape 2 — Pannes imprévues par ligne
-- Étape 2 : Pré-agréger Fact_Stoppage_Events à 1 ligne par line_key (4 lignes).
-- Filtrez uniquement sur 'Unplanned' ! Complétez les 2 blancs (___) :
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
-- CONCEPT #2 (DÉMO) : Comment GROUP BY ROLLUP() + COALESCE ajoute le Total Usine
-- Observez comment ROLLUP(stoppage_type) ajoute automatiquement une ligne NULL !
-- ============================================================================
SELECT COALESCE(stoppage_type, '=== ALL STOPPAGES ===') AS stoppage_type,
       COUNT(*) AS incidents,
       SUM(downtime_min) AS total_min
FROM Fact_Stoppage_Events
GROUP BY ROLLUP(stoppage_type)
ORDER BY stoppage_type NULLS LAST;

-- %%

-- ============================================================================
-- EXERCICE AU TABLEAU 2C : Joindre les CTEs (2A + 2B) + ROLLUP + NULLIF -> MTTR/MTBF
-- Cible : 5 lignes (4 lignes + '=== PLANT TOTAL ===' avec 211 arrêts imprévus).
-- Complétez les 3 blancs (___) :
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
SELECT COALESCE(l.line_code, '=== PLANT TOTAL ===')                                      AS line_code,  -- Nomme la ligne NULL ajoutée par ROLLUP
       ROUND(SUM(o.op_hrs), 1)                                                           AS operating_hours,
       SUM(COALESCE(f.stoppages, 0))                                                     AS unplanned_stoppages,
       -- MTTR (Mean Time To Repair) = cumul des minutes d'arrêt imprévu / nombre de pannes imprévues
       ROUND(SUM(COALESCE(f.down_min, 0)) / ___(SUM(COALESCE(f.stoppages, 0)), 0), 2)    AS mttr_min,
       -- MTBF (Mean Time Between Failures) = heures de marche totales / nombre de pannes imprévues (NULLIF évite / 0)
       ROUND(SUM(o.op_hrs)                / NULLIF(SUM(COALESCE(f.stoppages, 0)), 0), 2) AS mtbf_hours,
       ROUND(SUM(COALESCE(f.cost_eur, 0)), 2)                                            AS unplanned_cost_eur
FROM op o
JOIN Dim_Line l ON o.line_key = l.line_key
___ JOIN fail f ON o.line_key = f.line_key
GROUP BY ___(l.line_code)
ORDER BY l.line_code NULLS LAST; -- Place la ligne Total Usine (NULL avant COALESCE) tout en bas

-- %%

-- ============================================================================
-- CONCEPT #3 (DÉMO) : Fonctions de fenêtre — OVER (...) sans écraser les lignes !
-- Observez SUM(COUNT(*)) OVER () qui répète le total usine sur chaque ligne :
-- ============================================================================
SELECT stoppage_type,
       COUNT(*) AS stops,                                 -- Nombre d'arrêts dans CE groupe (Unplanned vs Preventive)
       SUM(COUNT(*)) OVER () AS total_plant_stops,        -- Fenêtre OVER () : additionne tous les groupes -> total usine sur chaque ligne
       ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS share_pct -- Part du groupe / total usine x 100
FROM Fact_Stoppage_Events
GROUP BY stoppage_type;

-- %%

-- ============================================================================
-- EXERCICE AU TABLEAU 3.1A : OEE journalier pondéré par ligne (base du 7 jours)
-- Cible : 240 lignes (60 jours x 4 lignes). Complétez les 2 blancs (___) :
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
-- EXERCICE AU TABLEAU 3.1B : Publier la vue officielle `v_oee_rolling_7d`
-- Ajoutez une moyenne glissante sur 7 jours par line_code.
-- Complétez les 3 blancs (___) :
-- ============================================================================
CREATE OR REPLACE VIEW v_oee_rolling_7d AS
WITH daily AS (
    -- Étape 1 : Agréger équipes et formats en 1 ligne d'OEE pondéré par (jour, ligne)
    SELECT calendar_date, line_code,
           ROUND((SUM(operating_time_min) / NULLIF(SUM(planned_time_min), 0)) *                                  -- Disponibilité journalière
                 LEAST(1.0, SUM(bottled_units * nominal_cycle_time_sec) / NULLIF(SUM(operating_time_min) * 60.0, 0)) * -- Performance journalière
                 (SUM(good_units)::DOUBLE / NULLIF(SUM(bottled_units), 0)) * 100.0, 2) AS daily_oee_pct          -- Qualité journalière x 100
    FROM v_oee_executive
    GROUP BY calendar_date, line_code
)
SELECT *,
       -- Étape 2 : Moyenne mobile sur 7 jours glissants (jour courant + 6 jours précédents), calculée par ligne
       ROUND(AVG(daily_oee_pct) OVER (
           PARTITION BY ___                           -- Redémarrer la fenêtre indépendamment pour chaque ligne
           ORDER BY ___                               -- Trier chronologiquement dans chaque ligne
           ROWS BETWEEN ___ PRECEDING AND CURRENT ROW -- Cadre de fenêtre : N lignes précédentes + ligne courante = 7 jours
       ), 2) AS rolling_7d_oee_pct
FROM daily;

SELECT * FROM v_oee_rolling_7d ORDER BY line_code, calendar_date LIMIT 10;

-- %%

-- ============================================================================
-- EXERCICE AU TABLEAU 3.2A : Classement des causes d'arrêt (base du Pareto)
-- Agrégez Fact_Stoppage_Events par root_cause et stoppage_type.
-- Complétez les 2 blancs (___) :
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
-- EXERCICE AU TABLEAU 3.2B : Publier la vue officielle `v_stoppage_pareto`
-- Ajoutez pareto_pct = part de chaque cause dans le total d'arrêt via OVER ().
-- Cible : somme pareto_pct = 100.0%. Complétez les 2 blancs (___) :
-- ============================================================================
CREATE OR REPLACE VIEW v_stoppage_pareto AS
SELECT root_cause,
       stoppage_type,
       COUNT(*)                         AS incident_count,
       SUM(downtime_min)                AS total_downtime_min,
       ROUND(SUM(downtime_cost_eur), 2) AS total_cost_eur,
       -- Part Pareto (%) = (arrêt de cette cause / arrêt total de toutes les causes) x 100
       -- Le SUM(...) interne agrège par cause ; le SUM(...) OVER () externe additionne toutes les causes sans écraser les lignes
       ROUND(SUM(downtime_min) * 100.0 / SUM(SUM(___)) OVER (), 2) AS pareto_pct
FROM Fact_Stoppage_Events
GROUP BY root_cause, stoppage_type
ORDER BY ___ DESC;

SELECT * FROM v_stoppage_pareto;

-- %%

-- ============================================================================
-- EXERCICE AU TABLEAU 3.3 : Track A (COO) — `v_night_shift_format_misallocation`
-- Découpez v_oee_executive par Équipe x Ligne x Format pour cibler le pire OEE, taux de rejet et coût en € !
-- Cible : S3 LINE_B GLASS_075 = 44.08% OEE ! Complétez les 2 blancs (___) :
-- ============================================================================
CREATE OR REPLACE VIEW v_night_shift_format_misallocation AS
SELECT shift_code, shift_name, line_code, filler_type, format_code, packaging_material,
       COUNT(*)             AS production_batches,
       SUM(bottled_units)   AS total_bottled,
       SUM(rejected_units)  AS total_rejected,
       -- Taux de rejet (%) = total rejets / total embouteillé x 100 (::DOUBLE évite la division entière)
       ROUND(SUM(rejected_units)::DOUBLE / NULLIF(SUM(bottled_units), 0) * 100.0, 2) AS reject_rate_pct,
       -- OEE pondéré (%) par trio Équipe x Ligne x Format = Disponibilité x Performance x Qualité x 100
       ROUND(SUM(operating_time_min) / NULLIF(SUM(planned_time_min), 0) *
             LEAST(1.0, SUM(bottled_units * nominal_cycle_time_sec) / NULLIF(SUM(operating_time_min) * 60.0, 0)) *
             (SUM(good_units)::DOUBLE / NULLIF(SUM(bottled_units), 0)) * 100.0, 2) AS weighted_oee_pct,
       -- Perte financière totale = coût des arrêts imprévus + coût matière des bouteilles rejetées
       ROUND(SUM(unplanned_downtime_cost_eur + ___), 2) AS total_loss_eur
FROM v_oee_executive
GROUP BY 1, 2, 3, 4, 5, 6 -- Raccourci pour regrouper sur les 6 premières colonnes du SELECT (équipe, ligne, format)
ORDER BY shift_code, ___ ASC;

SELECT shift_code, line_code, format_code, reject_rate_pct, weighted_oee_pct, total_loss_eur
FROM v_night_shift_format_misallocation
ORDER BY weighted_oee_pct ASC
LIMIT 5;

-- %%

-- ============================================================================
-- EXERCICE AU TABLEAU 3.4 : Track B (Maintenance) — `v_valve_wear_stoppage_correlation`
-- Comparez les pannes imprévues au-dessus vs. en dessous de 150k cycles pour tester le seuil d'usure !
-- Cible : zone >150k cycles = 94.31% des arrêts imprévus ! Complétez les 2 blancs (___) :
-- ============================================================================
CREATE OR REPLACE VIEW v_valve_wear_stoppage_correlation AS
SELECT is_valve_wear_zone,
       -- Transforme le booléen TRUE/FALSE en libellé lisible pour les graphiques BI
       CASE WHEN is_valve_wear_zone THEN 'High Valve Wear (>150k cycles)' ELSE 'Normal Valve Wear (<=150k cycles)' END AS wear_zone,
       COUNT(*)                                              AS unplanned_stoppages,
       -- Part (%) = pannes dans cette zone d'usure / total des pannes imprévues des 2 zones x 100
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
-- AFFAIRE CLASSÉE (DÉMO) : Télémétrie pondérée en Gold (Zéro retour vers Silver !)
-- Grâce à `telemetry_readings`, nous calculons les moyennes pondérées exactes
-- directement depuis notre vue Gold `v_oee_executive` !
-- ============================================================================
SELECT line_code,
       SUM(telemetry_readings) AS total_readings,
       -- Moyenne pondérée exacte = SUM(moyenne_lot x nb_relevés) / SUM(nb_relevés) (sans biais d'une moyenne simple !)
       ROUND(SUM(avg_pressure_bar * telemetry_readings) / NULLIF(SUM(telemetry_readings), 0), 2)       AS weighted_pressure_bar,
       ROUND(SUM(avg_pasteurizer_temp_C * telemetry_readings) / NULLIF(SUM(telemetry_readings), 0), 2) AS weighted_pasteurizer_temp_C,
       ROUND(SUM(avg_delta_temp_C * telemetry_readings) / NULLIF(SUM(telemetry_readings), 0), 2)       AS weighted_delta_temp_C,
       MAX(max_valve_cycles_k) AS peak_valve_cycles_k
FROM v_oee_executive
GROUP BY line_code
ORDER BY line_code;

-- %%

-- ============================================================================
-- EXERCICE AU TABLEAU 4 (BONUS OLAP) : Écarts entre équipes consécutives avec LAG()
-- Comparez good_units de chaque équipe avec l'équipe PRÉCÉDENTE sur la même ligne.
-- Complétez les 2 blancs (___) :
-- ============================================================================
WITH line_shift AS (
    SELECT f.date_key, f.shift_key, f.line_key, l.line_code, s.shift_code, SUM(f.good_units) AS good_units
    FROM Fact_Shift_Production f
    JOIN Dim_Line  l ON f.line_key = l.line_key
    JOIN Dim_Shift s ON f.shift_key = s.shift_key
    GROUP BY 1, 2, 3, 4, 5
)
SELECT date_key, line_code, shift_code, good_units,
       -- Lit 1 poste en arrière sur la même ligne (trié par date puis par équipe)
       ___(good_units, 1) OVER (PARTITION BY ___ ORDER BY date_key, shift_key) AS prev_shift_good_units,
       -- Écart d'une équipe à l'autre : positif = production en hausse ; négatif = production en baisse
       good_units - LAG(good_units, 1) OVER (PARTITION BY line_key ORDER BY date_key, shift_key) AS delta_units
FROM line_shift
ORDER BY line_code, date_key, shift_key
LIMIT 8;
