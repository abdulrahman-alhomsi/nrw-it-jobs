"""
Schritt 1: Stellenanzeigen sammeln
----------------------------------
Holt IT-Stellenanzeigen in NRW über die öffentliche Jobsuche-API
der Bundesagentur für Arbeit (Version v6) und speichert sie in einer
SQLite-Datenbank.

Ausführen:  python 01_daten_sammeln.py
Ergebnis:   data/jobs.db  (Tabelle "jobs")
"""

import hashlib
import json
import sqlite3
import time
from pathlib import Path

import requests

# --- Einstellungen ---------------------------------------------------------

API_URL = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v6/jobs"
HEADERS = {
    "X-API-Key": "jobboerse-jobsuche",          # öffentlicher Schlüssel der Arbeitsagentur
    "User-Agent": "nrw-it-jobs (Portfolio-Projekt)",
}

# Suchbegriffe: die vier Berufsfelder, die mich interessieren
SUCHBEGRIFFE = {
    "Data & BI": ["Data Analyst", "Business Intelligence", "Datenanalyst"],
    "IT-Support": ["IT-Support", "Systemadministrator", "IT-Administrator"],
    "Content & Marketing": ["Online Marketing", "Content Manager", "Social Media Manager"],
    "Informationsmanagement": ["Informationsmanagement", "Wissensmanagement", "Dokumentation"],
}

# Größte Städte in NRW, jeweils mit 25 km Umkreis
STAEDTE = [
    "Düsseldorf", "Köln", "Dortmund", "Essen", "Duisburg", "Bochum",
    "Münster", "Bonn", "Mönchengladbach", "Aachen", "Bielefeld", "Wuppertal",
]

UMKREIS_KM = 25
SEITEN_PRO_SUCHE = 2      # je Seite bis zu 100 Anzeigen
PAUSE_SEKUNDEN = 0.5      # freundlich zur API sein

DB_PFAD = Path("data/jobs.db")


# --- Hilfsfunktionen -------------------------------------------------------

def erstes(d, *schluessel):
    """Gibt den Wert des ersten vorhandenen Schlüssels zurück (die API benennt Felder je nach Version anders)."""
    for s in schluessel:
        wert = d.get(s)
        if wert not in (None, "", [], {}):
            return wert
    return None


def anzeige_auslesen(a):
    """Wandelt eine Anzeige aus der API in eine flache Zeile für die Datenbank um."""
    lokationen = a.get("stellenlokationen") or []
    adresse = (lokationen[0].get("adresse") or {}) if lokationen else (a.get("arbeitsort") or {})

    titel = erstes(a, "stellenangebotsTitel", "titel")
    arbeitgeber = erstes(a, "firma", "arbeitgeber", "arbeitgeberName", "unternehmen")
    if isinstance(arbeitgeber, dict):
        arbeitgeber = erstes(arbeitgeber, "name", "firmenname")

    veroeffentlicht = erstes(a, "veroeffentlichungszeitraum", "aktuelleVeroeffentlichungsdatum")
    if isinstance(veroeffentlicht, dict):
        veroeffentlicht = veroeffentlicht.get("von")

    eintritt = erstes(a, "eintrittszeitraum", "eintrittsdatum")
    if isinstance(eintritt, dict):
        eintritt = eintritt.get("von")

    refnr = erstes(a, "referenznummer", "refnr", "refNr", "id")
    if not refnr:
        # Ersatz-ID, falls die API keine Referenznummer liefert
        schluessel = f"{titel}|{arbeitgeber}|{adresse.get('plz')}|{veroeffentlicht}"
        refnr = "h-" + hashlib.sha1(schluessel.encode("utf-8")).hexdigest()[:16]

    return {
        "refnr": refnr,
        "titel": titel,
        "arbeitgeber": arbeitgeber,
        "ort": adresse.get("ort"),
        "plz": adresse.get("plz"),
        "region": adresse.get("region"),
        "veroeffentlicht": veroeffentlicht,
        "eintritt": eintritt,
        "vollzeit": int(bool(a.get("arbeitszeitVollzeit"))),
        "homeoffice": int(bool(a.get("homeofficemoeglich"))),
        "quereinstieg": int(bool(a.get("quereinstiegGeeignet"))),
        "rohdaten": json.dumps(a, ensure_ascii=False),   # komplette Anzeige, falls später gebraucht
    }


# --- Datenbank -------------------------------------------------------------

SPALTEN = [
    "refnr", "titel", "arbeitgeber", "ort", "plz", "region", "veroeffentlicht",
    "eintritt", "vollzeit", "homeoffice", "quereinstieg", "rohdaten",
    "berufsfeld", "suchbegriff", "suchstadt",
]


def datenbank_anlegen(conn):
    # Alte Tabelle (aus der ersten Version des Skripts) entfernen, falls Spalten fehlen
    vorhandene = [z[1] for z in conn.execute("PRAGMA table_info(jobs)")]
    if vorhandene and vorhandene != SPALTEN:
        conn.execute("DROP TABLE jobs")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            refnr           TEXT PRIMARY KEY,   -- eindeutige Nummer der Anzeige
            titel           TEXT,
            arbeitgeber     TEXT,
            ort             TEXT,
            plz             TEXT,
            region          TEXT,
            veroeffentlicht TEXT,
            eintritt        TEXT,
            vollzeit        INTEGER,            -- 1 = ja, 0 = nein
            homeoffice      INTEGER,
            quereinstieg    INTEGER,
            rohdaten        TEXT,               -- komplette Anzeige als JSON
            berufsfeld      TEXT,               -- welches meiner 4 Felder
            suchbegriff     TEXT,
            suchstadt       TEXT
        )
    """)
    conn.commit()


def anzeige_speichern(conn, a, berufsfeld, suchbegriff, stadt):
    zeile = anzeige_auslesen(a)
    zeile.update(berufsfeld=berufsfeld, suchbegriff=suchbegriff, suchstadt=stadt)
    platzhalter = ",".join("?" for _ in SPALTEN)
    conn.execute(
        f"INSERT OR IGNORE INTO jobs ({','.join(SPALTEN)}) VALUES ({platzhalter})",
        [zeile[s] for s in SPALTEN],
    )


# --- API -------------------------------------------------------------------

def anzeigen_aus_antwort(daten):
    return daten.get("ergebnisliste") or daten.get("stellenangebote") or []


def anzeigen_holen(was, wo, seite):
    params = {
        "was": was,
        "wo": wo,
        "umkreis": UMKREIS_KM,
        "angebotsart": 1,   # 1 = Arbeit (keine Ausbildung/Praktika)
        "page": seite,
        "size": 100,
    }
    antwort = requests.get(API_URL, params=params, headers=HEADERS, timeout=30)
    antwort.raise_for_status()
    return anzeigen_aus_antwort(antwort.json())


def verbindung_testen():
    """Eine einzige Testanfrage, bevor die große Suche startet."""
    print("Teste Verbindung zur API ...")
    antwort = requests.get(
        API_URL,
        params={"was": "Data Analyst", "wo": "Düsseldorf", "umkreis": UMKREIS_KM,
                "angebotsart": 1, "size": 100, "page": 1},
        headers=HEADERS, timeout=30,
    )
    print(f"Status: {antwort.status_code}")
    if antwort.status_code != 200:
        print(antwort.text[:500])
        return False

    anzeigen = anzeigen_aus_antwort(antwort.json())
    if not anzeigen:
        print("Keine Anzeigen in der Antwort:")
        print(str(antwort.json())[:800])
        return False

    beispiel = anzeige_auslesen(anzeigen[0])
    print(f"OK - {len(anzeigen)} Anzeigen. Beispiel:")
    for feld in ["refnr", "titel", "arbeitgeber", "ort", "veroeffentlicht", "homeoffice"]:
        print(f"   {feld:16}: {beispiel[feld]}")
    print(f"   Felder der API  : {sorted(anzeigen[0].keys())}\n")
    return True


# --- Hauptprogramm ---------------------------------------------------------

def main():
    if not verbindung_testen():
        print("\nAbbruch: Bitte diese Ausgabe an Claude schicken.")
        return

    DB_PFAD.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PFAD)
    datenbank_anlegen(conn)

    anzahl_vorher = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]

    for berufsfeld, begriffe in SUCHBEGRIFFE.items():
        for begriff in begriffe:
            for stadt in STAEDTE:
                for seite in range(1, SEITEN_PRO_SUCHE + 1):
                    try:
                        anzeigen = anzeigen_holen(begriff, stadt, seite)
                    except requests.RequestException as fehler:
                        print(f"  ! Fehler bei {begriff} / {stadt}: {fehler}")
                        break

                    for a in anzeigen:
                        anzeige_speichern(conn, a, berufsfeld, begriff, stadt)
                    conn.commit()

                    print(f"{berufsfeld:24} | {begriff:22} | {stadt:16} | Seite {seite}: {len(anzeigen)} Anzeigen")
                    time.sleep(PAUSE_SEKUNDEN)

                    if len(anzeigen) < 100:
                        break  # keine weiteren Seiten

    anzahl_nachher = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    conn.close()

    print("\nFertig!")
    print(f"Neue Anzeigen: {anzahl_nachher - anzahl_vorher}")
    print(f"Anzeigen insgesamt in {DB_PFAD}: {anzahl_nachher}")


if __name__ == "__main__":
    main()
