"""
Schritt 2: Daten bereinigen und analysieren
-------------------------------------------
1. Bereinigung: Die Suche nach Begriffen wie "Dokumentation" liefert auch
   Pflege-, Elektro- oder Sozialberufe. Diese werden herausgefiltert.
   Ergebnis ist die Tabelle "jobs_it" mit nur relevanten Anzeigen.
2. Analyse: Führt die SQL-Abfragen aus sql/analysen.sql aus und speichert
   jedes Ergebnis als CSV in ergebnisse/.
3. Diagramme: Erstellt PNG-Grafiken in ergebnisse/.

Ausführen:  python 02_bereinigen_und_analysieren.py
"""

import json
import re
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Diagramme nur als Datei speichern, kein Fenster öffnen
import matplotlib.pyplot as plt
import pandas as pd

DB_PFAD = Path("data/jobs.db")
SQL_PFAD = Path("sql/analysen.sql")
AUSGABE = Path("ergebnisse")

# --- 1. Bereinigung ----------------------------------------------------------

# Anzeige ist relevant, wenn Titel oder Beruf eines dieser Muster enthält ...
RELEVANT = re.compile(
    r"informati|\bIT\b|IT-|EDV|daten|data|analyst|business intelligence|power ?bi|"
    r"systemadmin|systemintegr|systembetreu|administrator|support|helpdesk|service ?desk|"
    r"netzwerk|software|entwickler|developer|cloud|datenbank|\bsql\b|marketing|content|"
    r"social[- ]media|seo\b|digital|redakteur|redaktion|e-commerce|wissensmanag|"
    r"informationsmanag|informationsdienst|dokumentar|knowledge|webdesign|web-|cyber|"
    r"devops|anwendungsbetreu|\bsap\b|\bcrm\b|\berp\b",
    re.IGNORECASE,
)
# ... und der Beruf nicht aus einem fremden Bereich stammt.
FREMD = re.compile(
    r"elektronik|elektriker|mechatron|maschinen|anlagenf|anlagenmech|pflege|erzieh|"
    r"sozial|bauleit|lager|kraftfahr|techniker/in - elektro|"
    r"ingenieur/in - (elektro|bau|maschinen|automat)",
    re.IGNORECASE,
)


def ist_relevant(titel, beruf):
    text = f"{titel or ''} | {beruf or ''}"
    return int(bool(RELEVANT.search(text)) and not FREMD.search(beruf or ""))


def stadt_bereinigen(ort):
    # "Münster, Westfalen" -> "Münster", "Essen, Ruhr" -> "Essen"
    return ort.split(",")[0].strip() if ort else None


RECHTSFORM = re.compile(
    r"\s+(GmbH\s*&\s*Co\.?\s*KG(aA)?|GmbH|AG|SE|KG|e\.\s?V\.|GbR|WPG|mbH)\b.*$",
    re.IGNORECASE,
)


def firma_bereinigen(name):
    # "Finanz Informatik GmbH & Co. KG" und "Finanz Informatik" -> "Finanz Informatik"
    # "FERCHAU GmbH Niederlassung Dortmund"                     -> "FERCHAU"
    if not name:
        return None
    name = re.sub(r"\s+Niederlassung.*$", "", name.strip(), flags=re.IGNORECASE)
    return RECHTSFORM.sub("", name).strip()


def hauptberuf(rohdaten):
    # Eigene Funktion statt json_extract(), weil manche SQLite-Versionen
    # (z. B. in älteren Anaconda-Installationen) kein JSON unterstützen.
    try:
        return json.loads(rohdaten).get("hauptberuf")
    except (TypeError, ValueError):
        return None


def bereinigen(conn):
    conn.create_function("HAUPTBERUF", 1, hauptberuf)
    conn.create_function("IST_RELEVANT", 2, ist_relevant)
    conn.create_function("STADT", 1, stadt_bereinigen)
    conn.create_function("FIRMA", 1, firma_bereinigen)

    conn.execute("DROP TABLE IF EXISTS jobs_it")
    conn.execute("""
        CREATE TABLE jobs_it AS
        SELECT
            refnr,
            titel,
            HAUPTBERUF(rohdaten)  AS beruf,
            FIRMA(arbeitgeber)                      AS arbeitgeber,
            STADT(ort)                              AS stadt,
            veroeffentlicht,
            vollzeit,
            homeoffice,
            quereinstieg,
            berufsfeld
        FROM jobs
        WHERE IST_RELEVANT(titel, HAUPTBERUF(rohdaten)) = 1
          AND region = 'NORDRHEIN_WESTFALEN'
    """)
    conn.commit()

    gesamt = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    relevant = conn.execute("SELECT COUNT(*) FROM jobs_it").fetchone()[0]
    print("=== Bereinigung ===")
    print(f"Anzeigen gesamt:          {gesamt}")
    print(f"Davon relevant (IT/Data): {relevant}")
    print(f"Aussortiert:              {gesamt - relevant}\n")


# --- 2. Analyse --------------------------------------------------------------

def abfragen_laden():
    """Liest sql/analysen.sql und teilt die Datei an den '-- name:'-Zeilen."""
    abfragen = {}
    name = None
    for zeile in SQL_PFAD.read_text(encoding="utf-8").splitlines():
        treffer = re.match(r"--\s*name:\s*(\S+)", zeile)
        if treffer:
            name = treffer.group(1)
            abfragen[name] = ""
        elif name:
            abfragen[name] += zeile + "\n"
    return abfragen


def analysieren(conn):
    ergebnisse = {}
    for name, sql in abfragen_laden().items():
        df = pd.read_sql_query(sql, conn)
        df.to_csv(AUSGABE / f"{name}.csv", index=False, encoding="utf-8-sig")
        ergebnisse[name] = df
        print(f"=== {name} ===")
        print(df.to_string(index=False))
        print()
    return ergebnisse


# --- 3. Diagramme ------------------------------------------------------------

FARBE = "#2563eb"


def balken(df, x, y, titel, datei, prozent=False):
    df = df.sort_values(y)
    fig, ax = plt.subplots(figsize=(9, 0.45 * len(df) + 1.5))
    ax.barh(df[x], df[y], color=FARBE)
    for i, wert in enumerate(df[y]):
        ax.text(wert, i, f" {float(wert):g}{' %' if prozent else ''}", va="center", fontsize=9)
    ax.set_title(titel, fontsize=13, loc="left", fontweight="bold")
    for seite in ("top", "right"):          # funktioniert auch mit älteren matplotlib-Versionen
        ax.spines[seite].set_visible(False)
    ax.set_xlabel("Anteil in %" if prozent else "Anzahl Anzeigen")
    fig.tight_layout()
    fig.savefig(AUSGABE / datei, dpi=150)
    plt.close(fig)


def diagramme(e):
    try:
        alle_diagramme(e)
    except Exception as fehler:
        print(f"! Fehler beim Erstellen der Diagramme: {type(fehler).__name__}: {fehler}")
        print(f"  matplotlib-Version: {matplotlib.__version__}")
        raise


def alle_diagramme(e):
    balken(e["02_anzeigen_pro_stadt"], "stadt", "anzeigen",
           "IT-Stellenanzeigen nach Stadt (NRW)", "01_staedte.png")
    balken(e["03_berufsfelder"], "berufsfeld", "anzeigen",
           "Anzeigen nach Berufsfeld", "02_berufsfelder.png")
    balken(e["04_top_berufe"], "beruf", "anzeigen",
           "Die 15 meistgesuchten Berufe", "03_top_berufe.png")
    balken(e["05_top_arbeitgeber"], "arbeitgeber", "anzeigen",
           "Arbeitgeber mit den meisten Anzeigen", "04_top_arbeitgeber.png")
    balken(e["03_berufsfelder"], "berufsfeld", "homeoffice_prozent",
           "Homeoffice-Anteil nach Berufsfeld", "05_homeoffice.png", prozent=True)
    balken(e["06_quereinstieg_berufe"], "beruf", "quereinstieg_prozent",
           "Berufe mit dem höchsten Quereinsteiger-Anteil", "06_quereinstieg.png", prozent=True)
    print(f"Diagramme gespeichert in: {AUSGABE}/")


# --- Hauptprogramm -----------------------------------------------------------

def main():
    AUSGABE.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PFAD)
    bereinigen(conn)
    ergebnisse = analysieren(conn)
    diagramme(ergebnisse)
    conn.close()


if __name__ == "__main__":
    main()
