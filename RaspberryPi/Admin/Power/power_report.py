#!/usr/bin/env python3
# Version:      1.1
# Date:         2026-12-07
# Test Run:
# Developper:   Nenad(a)dragic(.)com
"""
power_report.py - kører Power-scraperne (Outlet.py og Restsalg.py), bygger en
HTML-side med de aktuelle varer og hvad der er nyt, og uploader den med FTP.

Køres fra cron hver anden time:

  0 */2 * * * /usr/bin/python3 /home/admina/git/Devices/RaspberryPi/Admin/Power/power_report.py >> /var/log/power/power.log 2>&1

Scraperne bruges som moduler (deres egne funktioner til hentning, CSV og
sete varer), så Outlet.py og Restsalg.py kan stadig køres i hånden.

Data (i ~/Power, samme mappe som scraperne bruger):
  power_<kilde>_varer.csv     historik (skrives af scraperens save_to_csv)
  power_<kilde>_set.json      ID'er set før (scraperens egen fil)
  power_<kilde>_aktuel.json   seneste vellykkede hentning
  power_first_seen.json       hvornår hver vare første gang blev set
  html/index.html             siden, der uploades
  html/power_<kilde>_aktuel.csv  aktuelle varer som CSV (uploades også)

FTP-adgang: ~/.config/ftp-upload/power.conf (FTP_HOST, FTP_USER, FTP_PASS,
valgfri FTP_REMOTEPATH), mode 600. Se ftp-upload.conf.example.

Test uden upload:   python3 power_report.py --no-upload -v
Kun ny side:        python3 power_report.py --no-fetch --no-upload
"""

import argparse
import contextlib
import csv
import fcntl
import ftplib
import html
import importlib.util
import io
import json
import os
import shlex
import sys
from datetime import datetime, timedelta

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.expanduser("~/Power")
HTML_DIR = os.path.join(DATA_DIR, "html")
FIRST_SEEN = os.path.join(DATA_DIR, "power_first_seen.json")
FTP_CONFIG = os.environ.get("FTP_CONFIG", os.path.expanduser("~/.config/ftp-upload/power.conf"))
NEW_HOURS = 24  # varer set første gang inden for så mange timer markeres som nye

SOURCES = [
    # (nøgle, modulfil, overskrift)
    ("outlet", "Outlet.py", "Outlet – POWER Lyngby og Vesterport"),
    ("restsalg", "Restsalg.py", "Restsalg – PC, tablet og gaming"),
]
FIELDS = ["dato", "id", "navn", "mærke", "kategori", "pris", "førpris",
          "besparelse_kr", "besparelse_pct", "på_lager", "url"]


def log(msg):
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}", flush=True)


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def load_module(filename):
    path = os.path.join(SRC_DIR, filename)
    spec = importlib.util.spec_from_file_location(filename[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fetch_source(key, filename, first_seen, now, verbose):
    """Hent én kilde. Returnér (ok, antal, nye) og gem aktuel liste."""
    mod = load_module(filename)
    had_history = os.path.exists(mod.SEEN_FILE)
    seen = mod.load_seen_ids()
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        products = mod.fetch_all_products()
    errors = [ln.strip() for ln in out.getvalue().splitlines() if "FEJL" in ln]
    if verbose:
        sys.stdout.write(out.getvalue())
    if errors or not products:
        log(f"{key}: hentning fejlede, beholder forrige liste ({'; '.join(errors) or 'ingen varer'})")
        return False, 0, 0

    nye = [p for p in products if p["id"] and p["id"] not in seen]
    mod.save_to_csv(products)
    mod.save_seen_ids(seen | {p["id"] for p in products if p["id"]})
    stamp = now.isoformat(timespec="minutes")
    for p in products:
        if p["id"] and p["id"] not in first_seen:
            # Kun ægte nye varer får et tidspunkt. Varer, scraperen har set
            # før (eller alt ved allerførste kørsel), vises ikke som nye.
            is_new = had_history and p["id"] not in seen
            first_seen[p["id"]] = stamp if is_new else ""
    save_json(os.path.join(DATA_DIR, f"power_{key}_aktuel.json"),
              {"hentet": stamp, "varer": products})
    log(f"{key}: {len(products)} varer, {len(nye)} nye")
    return True, len(products), len(nye)


def kr(value):
    """'1234 kr' -> 1234.0 (til sortering)."""
    try:
        return float(str(value).replace("kr", "").strip() or 0)
    except ValueError:
        return 0.0


def pct(value):
    try:
        return int(str(value).replace("%", "").strip() or 0)
    except ValueError:
        return 0


def kr_text(value):
    """'3374.0 kr' -> '3.374 kr' (visning)."""
    v = kr(value)
    return f"{v:,.0f} kr".replace(",", ".") if v else ""


def display_name(p):
    """Mærke + navn, uden at gentage mærket, hvis navnet allerede starter med det."""
    brand, name = p.get("mærke", "").strip(), p.get("navn", "").strip()
    return name if not brand or name.lower().startswith(brand.lower()) else f"{brand} {name}"


# Samme udseende som GPS Monitor og FR24 Dashboard på dragic.com
SITE_CSS = """
    *, *::before, *::after { margin: 0; padding: 0; box-sizing: border-box; }
    body {
      background-color: #f7f5f1;
      font-family: 'Cormorant Garamond', Georgia, serif;
      color: #1a1a1a; min-height: 100vh;
      display: flex; flex-direction: column; align-items: center;
      padding: 4rem 2rem 6rem;
    }
    main { max-width: 960px; width: 100%; animation: fadein 1.4s ease both; }
    @keyframes fadein {
      from { opacity: 0; transform: translateY(14px); }
      to   { opacity: 1; transform: translateY(0); }
    }
    .site-name {
      display: block; font-size: 0.75rem; font-weight: 300; letter-spacing: 0.3em;
      text-transform: uppercase; color: #999; margin-bottom: 3.5rem; text-align: center;
      text-decoration: none; transition: color 0.2s;
    }
    .site-name:hover { color: #666; }
    h1 { font-size: 2.6rem; font-weight: 300; letter-spacing: 0.03em; margin-bottom: 0.4rem; line-height: 1.2; }
    .tagline { font-size: 1.05rem; font-style: italic; font-weight: 300; color: #777; margin-bottom: 2.8rem; }
    .divider { width: 40px; height: 1px; background: #ccc; margin: 0 0 2.8rem 0; }
    .meta {
      font-size: 0.75rem; font-weight: 300; letter-spacing: 0.15em;
      text-transform: uppercase; color: #aaa; margin-bottom: 2rem;
      display: flex; align-items: center; gap: 1rem; flex-wrap: wrap;
    }
    .live-dot {
      display: inline-block; width: 6px; height: 6px; border-radius: 50%;
      background: #6aab6a; margin-right: 0.3rem; vertical-align: middle;
      position: relative; top: -1px; animation: pulse 2s ease-in-out infinite;
    }
    .live-dot.alarm { background: #b94a48; }
    @keyframes pulse {
      0%, 100% { opacity: 1; transform: scale(1); }
      50%      { opacity: 0.4; transform: scale(0.7); }
    }
    .section-label {
      font-size: 0.7rem; font-weight: 300; letter-spacing: 0.25em;
      text-transform: uppercase; color: #999; margin: 2.5rem 0 1rem 0;
      border-bottom: 1px solid #e8e4de; padding-bottom: 0.6rem;
    }
    .cards {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
      gap: 1px; background: #e8e4de; border: 1px solid #e8e4de; margin-bottom: 0.1rem;
    }
    .card { background: #f7f5f1; padding: 1.2rem 1rem; transition: background 0.15s; }
    .card:hover { background: #f0ede8; }
    .card .label {
      font-size: 0.65rem; font-weight: 300; letter-spacing: 0.22em;
      text-transform: uppercase; color: #aaa; margin-bottom: 0.4rem;
    }
    .card .value { font-size: 1.7rem; font-weight: 300; color: #1a1a1a; line-height: 1.1; }
    .card .value.muted { color: #888; font-size: 1.1rem; }
    .card .value.warn  { color: #c07a2a; }
    .card .value.alarm { color: #b94a48; }
    .info-block { border-top: 1px solid #e8e4de; margin-bottom: 2.2rem; }
    .info-row {
      display: flex; gap: 1.5rem; padding: 0.7rem 0;
      border-bottom: 1px solid #e8e4de; align-items: baseline;
    }
    .info-label {
      font-size: 0.68rem; font-weight: 300; letter-spacing: 0.25em;
      text-transform: uppercase; color: #aaa; min-width: 110px; flex-shrink: 0;
    }
    .info-text { font-size: 0.92rem; font-weight: 300; color: #555; font-style: italic; line-height: 1.55; }
    table { width: 100%; border-collapse: collapse; }
    thead tr { border-bottom: 1px solid #ccc; }
    thead th {
      font-size: 0.7rem; font-weight: 300; letter-spacing: 0.25em;
      text-transform: uppercase; color: #999; padding: 0 0.5rem 0.9rem; text-align: left;
    }
    thead th:first-child { padding-left: 0; }
    thead th.right { text-align: right; }
    tbody tr { border-bottom: 1px solid #e8e4de; transition: background 0.15s; }
    tbody tr:hover { background: #f0ede8; }
    tbody tr.alarm { background: #fdf0f0; }
    tbody tr.alarm:hover { background: #f9e4e4; }
    tbody tr.warn { background: #fbf4ea; }
    tbody td {
      font-size: 1.0rem; font-weight: 300; line-height: 1.5;
      padding: 0.75rem 0.5rem; color: #333; vertical-align: top;
    }
    tbody td:first-child { padding-left: 0; }
    tbody td.right { text-align: right; white-space: nowrap; }
    tbody td.dim { color: #999; font-size: 0.85rem; }
    tbody td.empty { text-align: center; color: #bbb; padding: 2rem; font-style: italic; }
    .status-ok    { color: #888; }
    .status-warn  { font-weight: 400; color: #c07a2a; }
    .status-alarm { font-weight: 400; color: #b94a48; }
    .legend-ok   { color: #888; margin-right: 1.2rem; }
    .legend-warn { color: #c07a2a; margin-right: 1.2rem; }
    .legend-alarm { color: #b94a48; }
    .nocase { text-transform: none; letter-spacing: 0.05em; }
    .chart { border-bottom: 1px solid #e8e4de; padding-bottom: 0.6rem; }
    .chart-note { font-size: 0.75rem; font-weight: 300; letter-spacing: 0.15em; text-transform: uppercase; color: #aaa; margin-top: 0.6rem; }
    tbody tr.new { background: #f1f5ee; }
    tbody tr.new:hover { background: #e8efe3; }
    .badge-new {
      font-size: 0.65rem; font-weight: 400; letter-spacing: 0.2em;
      text-transform: uppercase; color: #6aab6a; margin-left: 0.5rem;
    }
    tbody td a { color: #333; text-decoration: none; border-bottom: 1px solid #e0dbd3; transition: color 0.2s, border-color 0.2s; }
    tbody td a:hover { color: #000; border-color: #999; }
    details > summary { list-style: none; cursor: pointer; }
    details > summary::-webkit-details-marker { display: none; }
    details > summary .section-label::after { content: " +"; }
    details[open] > summary .section-label::after { content: " −"; }
    .csv-link {
      font-size: 0.72rem; font-weight: 300; letter-spacing: 0.18em;
      text-transform: uppercase; color: #1a1a1a; text-decoration: none;
      border-bottom: 1px solid #bbb; padding-bottom: 1px;
    }
    .csv-link:hover { color: #555; border-color: #555; }
    footer {
      margin-top: 5rem; font-size: 0.7rem; font-weight: 300;
      letter-spacing: 0.18em; color: #bbb; text-align: center;
    }
"""
FONT_LINK = ('<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:'
             'ital,wght@0,300;0,400;1,300&display=swap" rel="stylesheet">')


def table(rows, first_seen, now):
    out = ['<table><thead><tr><th>Kategori</th><th>Vare</th><th class="right">Pris</th>'
           '<th class="right">Førpris</th><th class="right">Spar</th><th class="right">Lager</th>'
           '<th class="right">Set første gang</th></tr></thead><tbody>']
    for p in rows:
        fs = first_seen.get(p["id"], "")
        new = bool(fs) and now - datetime.fromisoformat(fs) <= timedelta(hours=NEW_HOURS)
        name = html.escape(display_name(p))
        link = f'<a href="{html.escape(p["url"])}">{name}</a>' if p.get("url") else name
        badge = '<span class="badge-new">Ny</span>' if new else ""
        row_cls = ' class="new"' if new else ""
        out.append(
            f'<tr{row_cls}><td class="dim">{html.escape(p["kategori"])}</td><td>{link}{badge}</td>'
            f'<td class="right">{kr_text(p["pris"])}</td><td class="right dim">{kr_text(p["førpris"])}</td>'
            f'<td class="right">{html.escape(p["besparelse_pct"])}</td><td class="right dim">{html.escape(p["på_lager"])}</td>'
            f'<td class="right dim">{fs.replace("T", " ") if fs else "–"}</td></tr>')
    if not rows:
        out.append('<tr><td colspan="7" class="empty">Ingen varer</td></tr>')
    out.append("</tbody></table>")
    return "\n".join(out)


def write_outputs(first_seen, status, now):
    os.makedirs(HTML_DIR, exist_ok=True)
    sections, files = [], []
    all_ok = all(status.values()) if status else True
    for key, _, title in SOURCES:
        cur = load_json(os.path.join(DATA_DIR, f"power_{key}_aktuel.json"), {})
        rows = cur.get("varer", [])
        rows.sort(key=lambda p: (p["kategori"], -pct(p["besparelse_pct"]), kr(p["pris"])))
        csv_path = os.path.join(HTML_DIR, f"power_{key}_aktuel.csv")
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS, delimiter=";", extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        files.append(csv_path)
        nye = [p for p in rows if first_seen.get(p["id"]) and
               now - datetime.fromisoformat(first_seen[p["id"]]) <= timedelta(hours=NEW_HOURS)]
        failed = not status.get(key, True)
        hentet = cur.get("hentet", "–").replace("T", " ")
        best = max((pct(p["besparelse_pct"]) for p in rows), default=0)
        sections.append(f"""
    <div class="section-label">{html.escape(title)}</div>
    <div class="cards">
      <div class="card"><div class="label">Varer</div><div class="value">{len(rows)}</div></div>
      <div class="card"><div class="label">Nye {NEW_HOURS} t</div><div class="value">{len(nye)}</div></div>
      <div class="card"><div class="label">Største rabat</div><div class="value muted">{f"{best}%" if best else "–"}</div></div>
      <div class="card"><div class="label">Hentet</div><div class="value {'warn' if failed else 'muted'}">{hentet[-5:] if hentet != "–" else "–"}</div></div>
    </div>
    <p class="meta" style="margin-top:1rem">
      {'<span class="status-alarm">Seneste hentning fejlede – viser forrige liste</span>' if failed else ''}
      <a href="power_{key}_aktuel.csv" class="csv-link">CSV →</a>
    </p>
    {('<div class="section-label">Nye de sidste ' + str(NEW_HOURS) + ' timer</div>' + table(nye, first_seen, now)) if nye else ''}
    <details>
      <summary><div class="section-label">Alle varer ({len(rows)})</div></summary>
      {table(rows, first_seen, now)}
    </details>""")

    page = f"""<!DOCTYPE html>
<html lang="da">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Power Outlet — Dragic.com</title>
  {FONT_LINK}
  <style>{SITE_CSS}</style>
</head>
<body>
  <main>
    <a href="https://www.dragic.com" class="site-name">Dragic.com</a>
    <h1>Power Outlet</h1>
    <p class="tagline">Outlet og restsalg fra power.dk — opdateres hver anden time</p>
    <div class="divider"></div>

    <div class="info-block">
      <div class="info-row">
        <span class="info-label">Outlet</span>
        <span class="info-text">Mobiltelefoner, bærbare og stationære pc'er i POWER Lyngby og POWER Vesterport.</span>
      </div>
      <div class="info-row">
        <span class="info-label">Restsalg</span>
        <span class="info-text">Kampagnen "PC, tablet og gaming": bærbare, stationære, erhvervs-pc'er og RePOWER.</span>
      </div>
      <div class="info-row">
        <span class="info-label">Ny</span>
        <span class="info-text">Varer set første gang inden for de sidste {NEW_HOURS} timer er markeret med grønt.</span>
      </div>
    </div>

    <p class="meta">
      <span><span class="live-dot{'' if all_ok else ' alarm'}"></span><span class="{'status-ok' if all_ok else 'status-alarm'}">{'OK' if all_ok else 'Fejl ved hentning'}</span></span>
      <span>Opdateret: {now:%Y-%m-%d %H:%M}</span>
    </p>
{''.join(sections)}
  </main>
  <footer>© {now:%Y} Nenad Ahlstrøm Dragic</footer>
</body>
</html>
"""
    page_path = os.path.join(HTML_DIR, "index.html")
    tmp = page_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(page)
    os.replace(tmp, page_path)
    return [page_path] + files


def read_conf(path):
    values = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, raw = line.split("=", 1)
            parts = shlex.split(raw, comments=True)
            values[key.strip()] = parts[0] if parts else ""
    return values


def upload(files):
    if not os.access(FTP_CONFIG, os.R_OK):
        log(f"FEJL: mangler FTP-konfiguration {FTP_CONFIG}")
        return False
    if oct(os.stat(FTP_CONFIG).st_mode & 0o777) != "0o600":
        log(f"ADVARSEL: {FTP_CONFIG} bør have rettigheder 600")
    cfg = read_conf(FTP_CONFIG)
    for k in ("FTP_HOST", "FTP_USER", "FTP_PASS"):
        if not cfg.get(k) or cfg.get(k) == "hemmelig-adgangskode":
            log(f"FEJL: {k} mangler eller er ikke udfyldt i {FTP_CONFIG}")
            return False
    try:
        with ftplib.FTP(cfg["FTP_HOST"], timeout=30) as ftp:
            ftp.login(cfg["FTP_USER"], cfg["FTP_PASS"])
            ftp.cwd(cfg.get("FTP_REMOTEPATH") or "/")
            for local in files:
                with open(local, "rb") as f:
                    ftp.storbinary(f"STOR {os.path.basename(local)}", f)
        log(f"Upload OK: {', '.join(os.path.basename(p) for p in files)}")
        return True
    except ftplib.all_errors as e:
        log(f"FEJL ved upload: {e}")
        return False


def main():
    ap = argparse.ArgumentParser(description="Power-scrapere, HTML-side og upload.")
    ap.add_argument("--no-fetch", action="store_true", help="byg kun siden ud fra seneste data")
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("-v", "--verbose", action="store_true", help="vis scrapernes eget output")
    args = ap.parse_args()

    os.makedirs(DATA_DIR, exist_ok=True)
    lock = open(os.path.join(DATA_DIR, ".lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log("En anden kørsel er i gang, springer over")
        return 0

    now = datetime.now().replace(second=0, microsecond=0)
    first_seen = load_json(FIRST_SEEN, {})
    status = {}
    if not args.no_fetch:
        for key, filename, _ in SOURCES:
            try:
                status[key] = fetch_source(key, filename, first_seen, now, args.verbose)[0]
            except Exception as e:  # noqa: BLE001 - én kilde må ikke stoppe den anden
                log(f"{key}: FEJL {type(e).__name__}: {e}")
                status[key] = False
        save_json(FIRST_SEEN, first_seen)

    files = write_outputs(first_seen, status, now)
    if not args.no_upload:
        upload(files)
    return 0 if all(status.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
