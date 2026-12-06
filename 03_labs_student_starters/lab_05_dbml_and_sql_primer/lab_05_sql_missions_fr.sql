-- %%
-- =========================================================================
-- MISSION 0A (COMMENCEZ ICI — Votre toute première requête SQL ! SELECT ... FROM ...)
-- Objectif métier : Avant de calculer des KPIs, lire le catalogue de nos 4 lignes
--                   d'embouteillage et leur coût horaire d'exploitation.
-- =========================================================================
SELECT line_id, line_name, filler_type, hourly_operating_cost_eur
FROM stg_lines;

-- %%
-- =========================================================================
-- MISSION 0B (WHERE + LIMIT — Filtrer les lignes et limiter à 5 résultats)
-- Objectif métier : Afficher 5 arrêts bruts sur LINE_B.
-- =========================================================================
SELECT log_id, operational_shift_date, shift_code, line_code, root_cause, downtime_min
FROM stg_stoppages
WHERE line_code = 'LINE_B'
LIMIT 5;

-- %%
-- =========================================================================
-- MISSION 1 (DÉMO — Votre première agrégation avec GROUP BY)
-- Objectif métier : Quel volume d'arrêt provient des pannes imprévues (Unplanned)
--                   par rapport à la maintenance préventive (Preventive) ?
-- =========================================================================
SELECT stoppage_type,
       COUNT(*)          AS incident_count,
       SUM(downtime_min) AS total_downtime_min
FROM stg_stoppages
GROUP BY stoppage_type
ORDER BY total_downtime_min DESC;

-- %%
-- =========================================================================
-- MISSION 2 (WHERE + ORDER BY + LIMIT) : Les 5 plus longues pannes imprévues
-- Objectif métier : La maintenance veut analyser en priorité les 5 plus longs
--                   arrêts imprévus pour comprendre nos pires délais de réparation.
-- Consigne : Complétez les 3 trous (___) et exécutez !
-- =========================================================================
SELECT log_id, line_code, root_cause, downtime_min
FROM stg_stoppages
WHERE stoppage_type = '___'
ORDER BY ___ DESC, log_id
LIMIT ___;

-- %%
-- =========================================================================
-- MISSION 3 (GROUP BY + SUM + AVG) : Hypothèse n° 1 — LINE_A est-elle la pire ?
-- Objectif métier : La direction soupçonne LINE_A. Classez chaque ligne par
--                   cumul d'arrêts imprévus (total_min) et temps moyen de
--                   réparation (mttr_min) pour vérifier son hypothèse !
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
-- MISSION 4A (GROUP BY + HAVING) : Isoler les pannes chroniques (> 20 arrêts)
-- Objectif métier : Avec un budget maintenance limité, isolez UNIQUEMENT les
--                   causes ayant provoqué PLUS DE 20 arrêts imprévus.
-- Rappel : WHERE filtre les lignes AVANT regroupement ; HAVING filtre les groupes APRÈS !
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
-- MISSION 4B (GROUP BY + AVG) : Hypothèse n° 2 — Les postes de nuit (S3) vont-ils bien ?
-- Objectif métier : La direction pensait aussi que « les postes de nuit tournent bien ».
--                   Classez nos 3 postes (S1, S2, S3) par cumul d'arrêts imprévus
--                   et durée moyenne de réparation (mttr_min) pour vérifier !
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
-- RAPPEL DES TYPES DE JOIN — Étape 1 (Lisez & exécutez avant les Missions 5–6 !)
--   1. INNER JOIN      -> Garde UNIQUEMENT les correspondances des 2 côtés (A ∩ B).
--   2. LEFT JOIN       -> Garde TOUTES les lignes de GAUCHE ; met NULL à droite
--                         s'il n'y a pas de match (utilisez COALESCE(..., 0) !).
--   3. RIGHT JOIN      -> Symétrique du LEFT JOIN (rare : mettez la table principale à gauche !).
--   4. FULL OUTER JOIN -> Garde TOUTES les lignes des 2 tables (utile en audit DQ).
--
-- Mini-Démo (Indice décisif !) : Toutes les lignes ont-elles reçu de la maintenance préventive ?
--   Étape 1 : Filtrer proprement 'Preventive' avec WHERE dans la vue stg_preventive_stops.
-- =========================================================================
CREATE OR REPLACE VIEW stg_preventive_stops AS
SELECT log_id, line_code, root_cause, downtime_min
FROM stg_stoppages
WHERE stoppage_type = 'Preventive';

SELECT * FROM stg_preventive_stops LIMIT 5;

-- %%
-- =========================================================================
-- RAPPEL DES TYPES DE JOIN — Étape 2A (INNER JOIN — LINE_B disparaît !)
-- Observez : 3 lignes seulement apparaissent — LINE_B DISPARAÎT SILENCIEUSEMENT
--            car elle n'a aucune ligne de maintenance préventive correspondante !
-- =========================================================================
SELECT l.line_id, l.line_name, COUNT(p.log_id) AS preventive_overhauls
FROM stg_lines l
INNER JOIN stg_preventive_stops p
    ON l.line_id = p.line_code
GROUP BY l.line_id, l.line_name
ORDER BY l.line_id;

-- %%
-- =========================================================================
-- RAPPEL DES TYPES DE JOIN — Étape 2B (LEFT JOIN — Révèle LINE_B = 0 révision !)
-- Observez : Les 4 lignes survivent — révélant LINE_B = 0 révision préventive !
-- =========================================================================
SELECT l.line_id, l.line_name, COUNT(p.log_id) AS preventive_overhauls
FROM stg_lines l
LEFT JOIN stg_preventive_stops p
    ON l.line_id = p.line_code
GROUP BY l.line_id, l.line_name
ORDER BY l.line_id;

-- %%
-- =========================================================================
-- MISSION 5 (INNER JOIN) : Convertir les minutes d'arrêt en Euros (€)
-- Objectif métier : Le directeur d'usine arbitre en Euros, pas en minutes !
--                   Enrichissez stg_stoppages (s) avec le nom, la technologie et
--                   hourly_operating_cost_eur depuis stg_lines (l).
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
-- MISSION 6A — Bloc 1 (Brique CTE : all_line_shifts -> 720 lignes !)
-- Objectif métier : Le directeur d'usine demande :
--   « Sur 60 jours, quel % de nos postes planifiés ont tourné SANS AUCUNE PANNE ? »
--
-- Le Bloc 1 liste tous les (date, poste, ligne) planifiés -> 720 lignes-postes.
-- En Mission 6B, nous réunissons le Bloc 1 et le Bloc 2 dans une CTE (WITH nom AS (...)) !
-- =========================================================================
SELECT DISTINCT operational_shift_date, shift_code, line_id
FROM stg_telemetry
ORDER BY 1, 2, 3;

-- %%
-- =========================================================================
-- MISSION 6A — Bloc 2 (Brique CTE : shift_stops -> 210 lignes !)
-- Le Bloc 2 cumule les arrêts imprévus par (date, poste, ligne) -> 210 postes
-- seulement ont subi une panne (donc 510 postes ont tourné sans panne !).
-- =========================================================================
SELECT operational_shift_date, shift_code, line_code,
       SUM(downtime_min) AS unplanned_min
FROM stg_stoppages
WHERE stoppage_type = 'Unplanned'
GROUP BY operational_shift_date, shift_code, line_code
ORDER BY 1, 2, 3;

-- %%
-- =========================================================================
-- MISSION 6B (CTE + LEFT JOIN + COALESCE + % de Postes Sans Panne !)
-- Objectif métier : Relier le Bloc 1 (720 postes) et le Bloc 2 (210 postes en
--                   panne) via WITH (CTE) + LEFT JOIN sans effacer les 510 postes
--                   sains, et calculer pct_clean_shifts !
-- Astuce : Vous pouvez toujours surligner un SELECT interne dans WITH + Cmd/Ctrl+Shift+Entrée !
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
-- MISSION 6C (CTE + CROSS JOIN) : Part Pareto (%) des arrêts imprévus
-- Objectif métier : La responsable maintenance veut la part exacte en % de
--                   chaque cause d'arrêt imprévu pour justifier son budget !
-- Calculer un % du total proprement avec des CTE (sans fonction fenêtre !) :
--   • CTE 1 (cause_totals) : cumul par root_cause (4 lignes).
--   • CTE 2 (grand_total)  : 1 seule ligne avec plant_total_min (22 260 min).
--   • CROSS JOIN accole ce total unique à chaque ligne pour diviser !
--     (Au Lab 06, vous découvrirez aussi le raccourci OVER () des fonctions fenêtres !)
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
-- SONDAGE EN SALLE (DÉMO — STOP & VOTEZ AVANT D'EXÉCUTER !) :
-- Danger métier : Que se passe-t-il si l'on saute la modélisation Kimball et
--                 qu'on fait un JOIN naïf entre la télémétrie 15 min (23 000 lignes)
--                 et stg_stoppages ? (Rappel : vrai total imprévu = 22 260 min !)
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
-- SPRINT BONUS #1 (LEFT JOIN) : Quel matériau d'emballage a le pire taux de rejet ?
-- Objectif métier : En partant de nos 3 formats (stg_formats), calculer le
--                   volume embouteillé, les rejets et le taux reject_rate_pct !
-- Réflexe de lecture : Placez votre référentiel métier EN PREMIER dans FROM,
--                      puis rattachez son activité de production via LEFT JOIN.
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
-- SPRINT BONUS #2 (GROUP BY) : Quelle équipe technique absorbe la charge ?
-- Objectif métier : Comparer le nombre d'arrêts imprévus et le temps total
--                   d'intervention pris en charge par chaque équipe.
-- =========================================================================
SELECT technician_team,
       COUNT(*)          AS stoppages,
       SUM(downtime_min) AS total_min
FROM stg_stoppages
WHERE stoppage_type = '___'
GROUP BY ___
ORDER BY total_min DESC;
