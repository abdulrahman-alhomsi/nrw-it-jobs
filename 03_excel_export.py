"""
Schritt 3: Excel-Bericht erstellen
----------------------------------
Exportiert alle Analysen aus sql/analysen.sql und die bereinigten Anzeigen
in eine Excel-Datei: ein Tabellenblatt pro Analyse, formatiert und filterbar.

Voraussetzung: Schritt 2 wurde ausgeführt (Tabelle "jobs_it" existiert).
Ausführen:     python 03_excel_export.py
Ergebnis:      ergebnisse/NRW_IT_Stellenmarkt.xlsx
"""

import re
import sqlite3
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

DB_PFAD = Path("data/jobs.db")
SQL_PFAD = Path("sql/analysen.sql")
EXCEL_PFAD = Path("ergebnisse/NRW_IT_Stellenmarkt.xlsx")

# Lesbare Namen für die Tabellenblätter (max. 31 Zeichen in Excel)
BLATTNAMEN = {
    "01_ueberblick": "Überblick",
    "02_anzeigen_pro_stadt": "Städte",
    "03_berufsfelder": "Berufsfelder",
    "04_top_berufe": "Top-Berufe",
    "05_top_arbeitgeber": "Top-Arbeitgeber",
    "06_quereinstieg_berufe": "Quereinstieg",
    "07_homeoffice_pro_stadt": "Homeoffice nach Stadt",
    "08_anzeigen_pro_monat": "Anzeigen pro Monat",
}

KOPF_FARBE = PatternFill("solid", fgColor="2563EB")
KOPF_SCHRIFT = Font(bold=True, color="FFFFFF")


def abfragen_laden():
    abfragen, name = {}, None
    for zeile in SQL_PFAD.read_text(encoding="utf-8").splitlines():
        treffer = re.match(r"--\s*name:\s*(\S+)", zeile)
        if treffer:
            name = treffer.group(1)
            abfragen[name] = ""
        elif name:
            abfragen[name] += zeile + "\n"
    return abfragen


def blatt_formatieren(blatt):
    # Kopfzeile blau und fett
    for zelle in blatt[1]:
        zelle.fill = KOPF_FARBE
        zelle.font = KOPF_SCHRIFT
        zelle.alignment = Alignment(vertical="center")

    # Spaltenbreite an den Inhalt anpassen (max. 60 Zeichen)
    for spalte in blatt.columns:
        breite = max(len(str(z.value)) if z.value is not None else 0 for z in spalte)
        blatt.column_dimensions[get_column_letter(spalte[0].column)].width = min(breite + 3, 60)

    blatt.freeze_panes = "A2"                  # Kopfzeile bleibt beim Scrollen sichtbar
    blatt.auto_filter.ref = blatt.dimensions   # Filter-Pfeile in der Kopfzeile


def main():
    conn = sqlite3.connect(DB_PFAD)
    if not conn.execute("SELECT name FROM sqlite_master WHERE name='jobs_it'").fetchone():
        print("Tabelle 'jobs_it' fehlt. Bitte zuerst Schritt 2 ausführen.")
        return

    EXCEL_PFAD.parent.mkdir(exist_ok=True)
    with pd.ExcelWriter(EXCEL_PFAD, engine="openpyxl") as writer:
        for name, sql in abfragen_laden().items():
            df = pd.read_sql_query(sql, conn)
            blatt = BLATTNAMEN.get(name, name)[:31]
            df.to_excel(writer, sheet_name=blatt, index=False)
            print(f"Blatt '{blatt}': {len(df)} Zeilen")

        # Alle bereinigten Anzeigen als letztes Blatt
        alle = pd.read_sql_query(
            """SELECT titel, beruf, arbeitgeber, stadt, berufsfeld, veroeffentlicht,
                      vollzeit, homeoffice, quereinstieg, refnr
               FROM jobs_it ORDER BY veroeffentlicht DESC""",
            conn,
        )
        for spalte in ["vollzeit", "homeoffice", "quereinstieg"]:
            alle[spalte] = alle[spalte].map({1: "ja", 0: "nein"})
        alle.to_excel(writer, sheet_name="Alle Anzeigen", index=False)
        print(f"Blatt 'Alle Anzeigen': {len(alle)} Zeilen")

        for blatt in writer.book.worksheets:
            blatt_formatieren(blatt)

    conn.close()
    print(f"\nExcel-Datei gespeichert: {EXCEL_PFAD}")


if __name__ == "__main__":
    main()
