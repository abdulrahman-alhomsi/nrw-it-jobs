"""
Schritt 5: Daten für Power BI exportieren
-----------------------------------------
Exportiert die bereinigten Anzeigen (Tabelle "jobs_it") als CSV-Datei,
die Power BI direkt einlesen kann:
- Ja/Nein-Spalten als 1/0 (damit Power BI Anteile berechnen kann)
- Datum im Format JJJJ-MM-TT
- Zusätzliche Spalten "Bundesland" und "Land" für die Kartendarstellung

Voraussetzung: Schritt 2 wurde ausgeführt.
Ausführen:     python 05_powerbi_export.py
Ergebnis:      ergebnisse/powerbi_daten.csv
"""

import sqlite3
from pathlib import Path

import pandas as pd

DB_PFAD = Path("data/jobs.db")
CSV_PFAD = Path("ergebnisse/powerbi_daten.csv")


def main():
    conn = sqlite3.connect(DB_PFAD)
    df = pd.read_sql_query(
        """SELECT refnr        AS Referenznummer,
                  titel        AS Titel,
                  beruf        AS Beruf,
                  arbeitgeber  AS Arbeitgeber,
                  stadt        AS Stadt,
                  berufsfeld   AS Berufsfeld,
                  substr(veroeffentlicht, 1, 10) AS Veroeffentlicht,
                  homeoffice   AS Homeoffice,
                  quereinstieg AS Quereinstieg,
                  vollzeit     AS Vollzeit
           FROM jobs_it""",
        conn,
    )
    conn.close()

    df.insert(df.columns.get_loc("Stadt") + 1, "Bundesland", "Nordrhein-Westfalen")
    df.insert(df.columns.get_loc("Bundesland") + 1, "Land", "Deutschland")

    CSV_PFAD.parent.mkdir(exist_ok=True)
    df.to_csv(CSV_PFAD, index=False, encoding="utf-8-sig")
    print(f"{len(df)} Anzeigen exportiert: {CSV_PFAD}")


if __name__ == "__main__":
    main()
