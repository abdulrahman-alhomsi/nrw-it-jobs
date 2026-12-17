# IT-Stellenmarkt NRW – Datenanalyse

Welche IT-Berufe werden in Nordrhein-Westfalen gesucht, in welchen Städten, und wo haben Quereinsteiger die besten Chancen?

Dieses Projekt sammelt Stellenanzeigen über die öffentliche **Jobsuche-API der Bundesagentur für Arbeit**, bereinigt sie, analysiert sie mit **SQL** und stellt die Ergebnisse als **Excel-Bericht**, **interaktives Web-Dashboard** und **Power-BI-Bericht** dar.

🔗 **Live-Dashboard:** https://abdulrahman-alhomsi.github.io/nrw-it-jobs/

![Anzeigen nach Stadt](ergebnisse/01_staedte.png)

---

## Wichtigste Ergebnisse (Stand: 17.12.2026)

| Kennzahl | Wert |
|---|---|
| Gesammelte Anzeigen (Rohdaten) | 4.170 |
| Davon relevante IT-Anzeigen nach Bereinigung | **1.757** |
| Verschiedene Arbeitgeber | 802 |
| Anzeigen mit Homeoffice-Option | 26,9 % |
| Anzeigen offen für Quereinsteiger | 5,0 % |

- **Köln (300)** und **Düsseldorf (224)** bieten die meisten IT-Stellen, gefolgt von Münster (176).
- **IT-Support und Systemadministration** sind mit Abstand das größte Berufsfeld (1.299 Anzeigen).
- **Data & BI** hat den höchsten Homeoffice-Anteil (31 %).
- **Bester Einstieg für Quereinsteiger:** IT-Kundenbetreuer/in (33 % der Anzeigen), Marketingfachkraft (18 %), First-Level-Support (14 %).

![Quereinstieg](ergebnisse/06_quereinstieg.png)

---

## Vorgehen

| Schritt | Skript | Beschreibung |
|---|---|---|
| 1 | `01_daten_sammeln.py` | Abfrage der Jobsuche-API für 12 Suchbegriffe in 12 NRW-Städten (25 km Umkreis), Speicherung in SQLite, Deduplizierung über die Referenznummer |
| 2 | `02_bereinigen_und_analysieren.py` | Bereinigung, 8 SQL-Analysen (`sql/analysen.sql`), CSV-Export und Diagramme |
| 3 | `03_excel_export.py` | Formatierter Excel-Bericht mit einem Tabellenblatt pro Analyse und Filtern |
| 4 | `04_dashboard_erstellen.py` | Interaktives HTML-Dashboard mit durchsuchbarer Anzeigentabelle (`docs/index.html`) |
| 5 | `05_powerbi_export.py` + `NRW_IT_Stellenmarkt.pbix` | Export für Power BI und Bericht mit DAX-Measures, KPI-Karten und verknüpften Diagrammen |

## Power-BI-Bericht

![Power-BI-Dashboard](ergebnisse/07_powerbi_dashboard.png)

Der Bericht `NRW_IT_Stellenmarkt.pbix` (Power BI Desktop) enthält:

- **Power Query:** Import der CSV-Datei, Datentypen für Datum und Kennzeichen (0/1)
- **DAX-Measures:**
  - `Anzeigen = COUNTROWS(powerbi_daten)`
  - `Arbeitgeber Anzahl = DISTINCTCOUNT(powerbi_daten[Arbeitgeber])`
  - `Homeoffice % = DIVIDE(SUM(powerbi_daten[Homeoffice]), [Anzeigen])`
  - `Quereinstieg % = DIVIDE(SUM(powerbi_daten[Quereinstieg]), [Anzeigen])`
- **Visualisierungen:** KPI-Karten, Anzeigen nach Stadt, Anzeigen nach Berufsfeld, Top-Arbeitgeber, alle Diagramme gegenseitig gefiltert (Cross-Filtering)

## Herausforderungen und Lösungen

- **API-Versionswechsel:** Der dokumentierte Endpunkt `v4` antwortete mit `403`. Lösung: Umstellung auf `v6` und flexible Feldzuordnung, da sich auch die Feldnamen geändert hatten (`stellenangebote` → `ergebnisliste`, `titel` → `stellenangebotsTitel`).
- **Irrelevante Treffer:** Suchbegriffe wie „Dokumentation“ lieferten auch Pflege-, Elektro- und Sozialberufe. **58 % der Rohdaten** wurden über einen regelbasierten Filter (reguläre Ausdrücke auf Titel und Hauptberuf) aussortiert.
- **Uneinheitliche Firmennamen:** „Finanz Informatik GmbH & Co. KG“ und „Finanz Informatik“ wurden durch Entfernen der Rechtsform zusammengeführt.
- **Kompatibilität:** Ältere SQLite-Versionen unterstützen kein `json_extract()`. Lösung: eigene SQL-Funktion in Python (`conn.create_function`).

## Technologien

Python · SQLite · SQL · pandas · matplotlib · openpyxl · Chart.js · Power BI (Power Query, DAX) · REST-API · Git

## Selbst ausführen

```bash
pip install -r requirements.txt
python 01_daten_sammeln.py
python 02_bereinigen_und_analysieren.py
python 03_excel_export.py
python 04_dashboard_erstellen.py
python 05_powerbi_export.py   # danach NRW_IT_Stellenmarkt.pbix in Power BI Desktop öffnen
```

## Projektstruktur

```
nrw-it-jobs/
├── 01_daten_sammeln.py
├── 02_bereinigen_und_analysieren.py
├── 03_excel_export.py
├── 04_dashboard_erstellen.py
├── 05_powerbi_export.py
├── NRW_IT_Stellenmarkt.pbix  # Power-BI-Bericht
├── sql/analysen.sql          # alle SQL-Abfragen
├── ergebnisse/               # Diagramme, CSV-Dateien, Excel-Bericht
├── docs/index.html           # Dashboard (GitHub Pages)
└── data/jobs.db              # Rohdaten (nicht im Repository)
```

---

**Datenquelle:** Jobsuche-API der Bundesagentur für Arbeit · **Autor:** Abdul Rahman Alhomsi, B.Sc. Informationsmanagement
