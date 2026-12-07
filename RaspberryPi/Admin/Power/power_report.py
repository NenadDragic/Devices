#!/usr/bin/env python3
# Version:      1.0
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


def table(rows, first_seen, now):
    out = ['<table><tr><th>Kategori</th><th>Vare</th><th>Pris</th><th>Førpris</th>'
           '<th>Spar</th><th>Lager</th><th>Set første gang</th></tr>']
    for p in rows:
        fs = first_seen.get(p["id"], "")
        new = bool(fs) and now - datetime.fromisoformat(fs) <= timedelta(hours=NEW_HOURS)
        name = html.escape(display_name(p))
        link = f'<a href="{html.escape(p["url"])}">{name}</a>' if p.get("url") else name
        row_cls = ' class="new"' if new else ""
        out.append(
            f'<tr{row_cls}>'
            f'<td>{html.escape(p["kategori"])}</td><td>{link}{" <b>NY</b>" if new else ""}</td>'
            f'<td class="n">{kr_text(p["pris"])}</td><td class="n">{kr_text(p["førpris"])}</td>'
            f'<td class="n">{html.escape(p["besparelse_pct"])}</td><td class="n">{html.escape(p["på_lager"])}</td>'
            f'<td class="n">{fs.replace("T", " ") if fs else "–"}</td></tr>')
    out.append("</table>")
    return "\n".join(out)


def write_outputs(first_seen, status, now):
    os.makedirs(HTML_DIR, exist_ok=True)
    sections, files = [], []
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
        warn = "" if status.get(key, True) else ' <span class="warn">(seneste hentning fejlede – viser forrige liste)</span>'
        sections.append(
            f'<h2>{html.escape(title)}</h2>'
            f'<p>{len(rows)} varer, {len(nye)} nye de sidste {NEW_HOURS} timer. '
            f'Hentet {cur.get("hentet", "–").replace("T", " ")}.{warn} '
            f'<a href="power_{key}_aktuel.csv">CSV</a></p>'
            + (f'<h3>Nye de sidste {NEW_HOURS} timer</h3>' + table(nye, first_seen, now) if nye else "<p>Ingen nye varer.</p>")
            + '<details><summary>Alle varer</summary>' + table(rows, first_seen, now) + '</details>')

    page = f"""<!DOCTYPE html>
<html lang="da">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Power – outlet og restsalg</title>
<style>
 body {{ font-family: system-ui, sans-serif; max-width: 1100px; margin: 2em auto; padding: 0 1em; color: #1a202c; }}
 table {{ border-collapse: collapse; width: 100%; font-size: .9em; margin-bottom: 1em; }}
 td, th {{ border-bottom: 1px solid #e2e8f0; padding: .25em .5em; text-align: left; }}
 td.n {{ text-align: right; white-space: nowrap; }}
 tr.new td {{ background: #f0fff4; }}
 b {{ color: #2f855a; font-size: .8em; }}
 .warn {{ color: #c53030; }}
 summary {{ cursor: pointer; font-weight: bold; margin: .5em 0; }}
 .small {{ color: #718096; font-size: .85em; }}
</style>
</head>
<body>
<h1>Power – outlet og restsalg</h1>
{''.join(sections)}
<p class="small">Opdateret {now:%Y-%m-%d %H:%M}. Hentes hver anden time fra power.dk.</p>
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
