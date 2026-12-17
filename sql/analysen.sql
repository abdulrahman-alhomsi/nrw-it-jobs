-- Analysen auf der bereinigten Tabelle "jobs_it"
-- Jede Abfrage beginnt mit "-- name: <dateiname>". Das Python-Skript
-- führt sie nacheinander aus und speichert jedes Ergebnis als CSV.

-- name: 01_ueberblick
SELECT
    COUNT(*)                                   AS anzeigen,
    COUNT(DISTINCT arbeitgeber)                AS arbeitgeber,
    ROUND(AVG(homeoffice)   * 100, 1)          AS homeoffice_prozent,
    ROUND(AVG(quereinstieg) * 100, 1)          AS quereinstieg_prozent,
    ROUND(AVG(vollzeit)     * 100, 1)          AS vollzeit_prozent
FROM jobs_it;

-- name: 02_anzeigen_pro_stadt
SELECT stadt, COUNT(*) AS anzeigen
FROM jobs_it
GROUP BY stadt
ORDER BY anzeigen DESC
LIMIT 15;

-- name: 03_berufsfelder
SELECT
    berufsfeld,
    COUNT(*)                                   AS anzeigen,
    ROUND(AVG(homeoffice)   * 100, 1)          AS homeoffice_prozent,
    ROUND(AVG(quereinstieg) * 100, 1)          AS quereinstieg_prozent
FROM jobs_it
GROUP BY berufsfeld
ORDER BY anzeigen DESC;

-- name: 04_top_berufe
SELECT beruf, COUNT(*) AS anzeigen
FROM jobs_it
WHERE beruf IS NOT NULL
GROUP BY beruf
ORDER BY anzeigen DESC
LIMIT 15;

-- name: 05_top_arbeitgeber
SELECT arbeitgeber, COUNT(*) AS anzeigen
FROM jobs_it
WHERE arbeitgeber IS NOT NULL
GROUP BY arbeitgeber
ORDER BY anzeigen DESC
LIMIT 15;

-- name: 06_quereinstieg_berufe
-- Welche Berufe sind am offensten für Quereinsteiger? (mind. 10 Anzeigen)
SELECT
    beruf,
    COUNT(*)                                   AS anzeigen,
    SUM(quereinstieg)                          AS fuer_quereinsteiger,
    ROUND(AVG(quereinstieg) * 100, 1)          AS quereinstieg_prozent
FROM jobs_it
GROUP BY beruf
HAVING COUNT(*) >= 10
ORDER BY quereinstieg_prozent DESC, anzeigen DESC
LIMIT 15;

-- name: 07_homeoffice_pro_stadt
SELECT
    stadt,
    COUNT(*)                                   AS anzeigen,
    ROUND(AVG(homeoffice) * 100, 1)            AS homeoffice_prozent
FROM jobs_it
GROUP BY stadt
HAVING COUNT(*) >= 30
ORDER BY homeoffice_prozent DESC;

-- name: 08_anzeigen_pro_monat
SELECT substr(veroeffentlicht, 1, 7) AS monat, COUNT(*) AS anzeigen
FROM jobs_it
WHERE veroeffentlicht >= date('now', '-12 months')
GROUP BY monat
ORDER BY monat;
