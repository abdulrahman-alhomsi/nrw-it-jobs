"""
Schritt 4: Interaktives Dashboard erstellen
-------------------------------------------
Erzeugt eine eigenständige HTML-Seite (docs/index.html) mit interaktiven
Diagrammen (Chart.js) und einer durchsuchbaren Tabelle aller Anzeigen.
Der Ordner docs/ kann direkt über GitHub Pages veröffentlicht werden.

Voraussetzung: Schritt 2 wurde ausgeführt (Tabelle "jobs_it" existiert).
Ausführen:     python 04_dashboard_erstellen.py
Ergebnis:      docs/index.html  (im Browser öffnen)
"""

import json
import re
import sqlite3
from datetime import date
from pathlib import Path

DB_PFAD = Path("data/jobs.db")
SQL_PFAD = Path("sql/analysen.sql")
HTML_PFAD = Path("docs/index.html")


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


def als_liste(conn, sql):
    cur = conn.execute(sql)
    spalten = [s[0] for s in cur.description]
    return [dict(zip(spalten, zeile)) for zeile in cur.fetchall()]


def main():
    conn = sqlite3.connect(DB_PFAD)
    if not conn.execute("SELECT name FROM sqlite_master WHERE name='jobs_it'").fetchone():
        print("Tabelle 'jobs_it' fehlt. Bitte zuerst Schritt 2 ausführen.")
        return

    daten = {name: als_liste(conn, sql) for name, sql in abfragen_laden().items()}
    daten["anzeigen"] = als_liste(conn, """
        SELECT titel, beruf, arbeitgeber, stadt, berufsfeld, veroeffentlicht,
               homeoffice, quereinstieg
        FROM jobs_it ORDER BY veroeffentlicht DESC
    """)
    daten["stand"] = date.today().strftime("%d.%m.%Y")
    conn.close()

    html = VORLAGE.replace("__DATEN__", json.dumps(daten, ensure_ascii=False))
    HTML_PFAD.parent.mkdir(exist_ok=True)
    HTML_PFAD.write_text(html, encoding="utf-8")
    print(f"Dashboard gespeichert: {HTML_PFAD}  ({len(daten['anzeigen'])} Anzeigen)")
    print("Zum Ansehen die Datei im Browser öffnen.")


VORLAGE = r"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>IT-Stellenmarkt NRW – Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
  :root { --blau:#2563eb; --text:#0f172a; --grau:#64748b; --linie:#e2e8f0; --bg:#f8fafc; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; color:var(--text); background:var(--bg); }
  header { background:#fff; border-bottom:1px solid var(--linie); padding:28px 24px 20px; }
  .wrap { max-width:1180px; margin:0 auto; }
  h1 { margin:0 0 6px; font-size:26px; }
  .sub { color:var(--grau); font-size:14px; }
  main { padding:24px; }
  .kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:14px; margin-bottom:20px; }
  .kpi { background:#fff; border:1px solid var(--linie); border-radius:12px; padding:16px; }
  .kpi .wert { font-size:28px; font-weight:700; }
  .kpi .label { color:var(--grau); font-size:13px; margin-top:2px; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(460px,1fr)); gap:16px; }
  .karte { background:#fff; border:1px solid var(--linie); border-radius:12px; padding:18px; }
  .karte h2 { font-size:15px; margin:0 0 4px; }
  .karte p { color:var(--grau); font-size:13px; margin:0 0 12px; }
  .chart { position:relative; height:340px; }
  .erkenntnis { background:#eff6ff; border:1px solid #bfdbfe; border-radius:12px; padding:16px 18px; margin:20px 0; font-size:14px; line-height:1.55; }
  .filter { display:flex; flex-wrap:wrap; gap:10px; margin-bottom:12px; }
  #suche, .filter select { padding:8px 10px; border:1px solid var(--linie); border-radius:8px; font-size:14px; }
  #suche { flex:1; min-width:220px; }
  table { width:100%; border-collapse:collapse; font-size:13px; }
  th { text-align:left; color:var(--grau); font-weight:600; border-bottom:1px solid var(--linie); padding:8px; position:sticky; top:0; background:#fff; }
  td { border-bottom:1px solid var(--linie); padding:8px; vertical-align:top; }
  .tabelle { max-height:480px; overflow:auto; }
  .tag { display:inline-block; font-size:11px; padding:2px 7px; border-radius:99px; background:#dcfce7; color:#166534; margin-right:4px; }
  .tag.ho { background:#e0e7ff; color:#3730a3; }
  footer { color:var(--grau); font-size:12px; padding:24px; text-align:center; }
  @media (max-width:600px){ .grid{ grid-template-columns:1fr; } }
</style>
</head>
<body>
<header><div class="wrap">
  <h1>IT-Stellenmarkt NRW</h1>
  <div class="sub">Analyse von Stellenanzeigen der Bundesagentur für Arbeit · Stand: <span id="stand"></span> · Projekt von Abdul Rahman Alhomsi</div>
</div></header>

<main class="wrap">
  <section class="kpis" id="kpis"></section>

  <div class="erkenntnis" id="erkenntnis"></div>

  <section class="grid">
    <div class="karte"><h2>Anzeigen nach Stadt</h2><p>Top 15 Städte in NRW</p><div class="chart"><canvas id="c_stadt"></canvas></div></div>
    <div class="karte"><h2>Anzeigen nach Berufsfeld</h2><p>mit Homeoffice- und Quereinsteiger-Anteil</p><div class="chart"><canvas id="c_feld"></canvas></div></div>
    <div class="karte"><h2>Meistgesuchte Berufe</h2><p>Top 15 nach Anzahl der Anzeigen</p><div class="chart"><canvas id="c_beruf"></canvas></div></div>
    <div class="karte"><h2>Chancen für Quereinsteiger</h2><p>Anteil der Anzeigen, die Quereinstieg ausdrücklich erlauben (Berufe mit ≥ 10 Anzeigen)</p><div class="chart"><canvas id="c_quer"></canvas></div></div>
    <div class="karte"><h2>Homeoffice nach Stadt</h2><p>Städte mit mindestens 30 Anzeigen</p><div class="chart"><canvas id="c_ho"></canvas></div></div>
    <div class="karte"><h2>Arbeitgeber mit den meisten Anzeigen</h2><p>Top 15 (Rechtsformen vereinheitlicht)</p><div class="chart"><canvas id="c_ag"></canvas></div></div>
  </section>

  <section class="karte" style="margin-top:16px">
    <h2>Alle Anzeigen durchsuchen</h2>
    <p><span id="treffer"></span></p>
    <div class="filter">
      <input id="suche" placeholder="Suche nach Titel, Beruf oder Arbeitgeber …">
      <select id="f_stadt"><option value="">Alle Städte</option></select>
      <select id="f_feld"><option value="">Alle Berufsfelder</option></select>
      <label style="font-size:14px;display:flex;align-items:center;gap:6px"><input type="checkbox" id="f_quer"> nur Quereinstieg</label>
      <label style="font-size:14px;display:flex;align-items:center;gap:6px"><input type="checkbox" id="f_ho"> nur Homeoffice</label>
    </div>
    <div class="tabelle"><table>
      <thead><tr><th>Titel</th><th>Arbeitgeber</th><th>Stadt</th><th>Berufsfeld</th><th>Datum</th><th></th></tr></thead>
      <tbody id="tbody"></tbody>
    </table></div>
  </section>
</main>

<footer>Datenquelle: Jobsuche-API der Bundesagentur für Arbeit · Umsetzung: Python, SQLite, SQL, Chart.js · github.com/abdulrahman-alhomsi</footer>

<script>
const D = __DATEN__;
const BLAU = "#2563eb", HELL = "#93c5fd", GRUEN = "#16a34a";
const fmt = n => Number(n).toLocaleString("de-DE");

document.getElementById("stand").textContent = D.stand;

const u = D["01_ueberblick"][0];
const felder = D["03_berufsfelder"];
const topQuer = D["06_quereinstieg_berufe"][0];
document.getElementById("kpis").innerHTML = [
  [fmt(u.anzeigen), "relevante IT-Anzeigen"],
  [fmt(u.arbeitgeber), "verschiedene Arbeitgeber"],
  [u.homeoffice_prozent.toLocaleString("de-DE") + " %", "mit Homeoffice-Option"],
  [u.quereinstieg_prozent.toLocaleString("de-DE") + " %", "offen für Quereinsteiger"],
].map(([w,l]) => `<div class="kpi"><div class="wert">${w}</div><div class="label">${l}</div></div>`).join("");

const st = D["02_anzeigen_pro_stadt"];
document.getElementById("erkenntnis").innerHTML =
  `<b>Wichtigste Erkenntnisse:</b> ${st[0].stadt} (${fmt(st[0].anzeigen)}) und ${st[1].stadt} (${fmt(st[1].anzeigen)}) haben die meisten IT-Stellen in NRW. ` +
  `Das größte Berufsfeld ist <b>${felder[0].berufsfeld}</b> mit ${fmt(felder[0].anzeigen)} Anzeigen. ` +
  `Am offensten für Quereinsteiger ist <b>${topQuer.beruf}</b>: ${topQuer.quereinstieg_prozent.toLocaleString("de-DE")} % der Anzeigen erlauben einen Quereinstieg.`;

function balken(id, daten, x, y, opt = {}) {
  new Chart(document.getElementById(id), {
    type: "bar",
    data: { labels: daten.map(d => d[x]), datasets: [{ data: daten.map(d => d[y]), backgroundColor: opt.farbe || BLAU, borderRadius: 4 }] },
    options: {
      indexAxis: "y", maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: { callbacks: { label: c => fmt(c.raw) + (opt.prozent ? " %" : " Anzeigen") } } },
      scales: { x: { grid: { color: "#f1f5f9" }, ticks: { callback: v => v + (opt.prozent ? " %" : "") } }, y: { grid: { display: false }, ticks: { autoSkip: false, font: { size: 11 } } } }
    }
  });
}

balken("c_stadt", st, "stadt", "anzeigen");
balken("c_beruf", D["04_top_berufe"], "beruf", "anzeigen");
balken("c_quer", D["06_quereinstieg_berufe"], "beruf", "quereinstieg_prozent", { prozent: true, farbe: GRUEN });
balken("c_ho", D["07_homeoffice_pro_stadt"], "stadt", "homeoffice_prozent", { prozent: true, farbe: HELL });
balken("c_ag", D["05_top_arbeitgeber"], "arbeitgeber", "anzeigen");

new Chart(document.getElementById("c_feld"), {
  type: "bar",
  data: {
    labels: felder.map(f => f.berufsfeld),
    datasets: [
      { label: "Anzeigen", data: felder.map(f => f.anzeigen), backgroundColor: BLAU, borderRadius: 4, yAxisID: "y" },
      { label: "Homeoffice %", data: felder.map(f => f.homeoffice_prozent), backgroundColor: HELL, borderRadius: 4, yAxisID: "y1" },
      { label: "Quereinstieg %", data: felder.map(f => f.quereinstieg_prozent), backgroundColor: GRUEN, borderRadius: 4, yAxisID: "y1" },
    ]
  },
  options: {
    maintainAspectRatio: false,
    plugins: { legend: { position: "bottom" } },
    scales: {
      y: { position: "left", title: { display: true, text: "Anzeigen" }, grid: { color: "#f1f5f9" } },
      y1: { position: "right", title: { display: true, text: "%" }, grid: { display: false } },
      x: { grid: { display: false } }
    }
  }
});

// --- Tabelle mit Filtern ---
const A = D.anzeigen;
const fuellen = (id, werte) => document.getElementById(id).insertAdjacentHTML("beforeend",
  [...new Set(werte)].filter(Boolean).sort().map(w => `<option>${w}</option>`).join(""));
fuellen("f_stadt", A.map(a => a.stadt));
fuellen("f_feld", A.map(a => a.berufsfeld));

const esc = s => (s ?? "").toString().replace(/[&<>"]/g, c => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;" }[c]));
function zeichnen() {
  const q = document.getElementById("suche").value.toLowerCase();
  const s = document.getElementById("f_stadt").value, f = document.getElementById("f_feld").value;
  const nq = document.getElementById("f_quer").checked, nh = document.getElementById("f_ho").checked;
  const r = A.filter(a =>
    (!q || `${a.titel} ${a.beruf} ${a.arbeitgeber}`.toLowerCase().includes(q)) &&
    (!s || a.stadt === s) && (!f || a.berufsfeld === f) && (!nq || a.quereinstieg) && (!nh || a.homeoffice));
  document.getElementById("treffer").textContent = `${fmt(r.length)} von ${fmt(A.length)} Anzeigen`;
  document.getElementById("tbody").innerHTML = r.slice(0, 300).map(a => `<tr>
    <td><b>${esc(a.titel)}</b><br><span style="color:#64748b">${esc(a.beruf)}</span></td>
    <td>${esc(a.arbeitgeber)}</td><td>${esc(a.stadt)}</td><td>${esc(a.berufsfeld)}</td>
    <td>${a.veroeffentlicht ? a.veroeffentlicht.split("-").reverse().join(".") : ""}</td>
    <td>${a.quereinstieg ? '<span class="tag">Quereinstieg</span>' : ""}${a.homeoffice ? '<span class="tag ho">Homeoffice</span>' : ""}</td>
  </tr>`).join("");
}
["suche","f_stadt","f_feld","f_quer","f_ho"].forEach(id => document.getElementById(id).addEventListener("input", zeichnen));
zeichnen();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
