#!/usr/bin/env python3
# Version:      1.1
# Date:         2026-12-15
# Test Run:     2026-12-15 rpi-debs-gps
# Developper:   Nenad(a)dragic(.)com
"""
gmcmap_upload.py - sender Geiger-målingerne fra GPS-Pi'en til GQ's kort
www.gmcmap.com (log2.asp) hvert 5. minut (v1.1; gmcmap gemmer højst én måling
pr. 5 minutter - hyppigere afsendelser bliver accepteret, men ikke gemt). Kører som systemd-service
(gmcmap-upload.service).

Scriptet rører IKKE tælleren. geiger_monitor.py (cron hvert minut) er den
eneste, der læser serielporten, og skriver hver måling i
~/Geiger/csv/Geiger_<dato>.csv. Dette script læser den nyeste række derfra:
  - CPM   = seneste måling
  - ACPM  = gennemsnit af de gyldige målinger i den seneste time (højst 60)
  - uSV   = seneste måling i µSv/t (samme omregning som på dragic.com)
To programmer på samme serielport ville blande svarene sammen.

Der sendes kun, når der er en NY måling, som ikke er ældre end MAX_AGE_MIN
minutter. Holder tælleren eller geiger_monitor.py op, sendes der intet
(gmcmap.com viser så selv, at tælleren er offline) - gamle tal sendes aldrig.

Konto-id'er (AID, GID) står i en fil uden for git (repoet er offentligt):
    cp gmcmap.conf.example ~/.config/geiger/gmcmap.conf
    chmod 600 ~/.config/geiger/gmcmap.conf      # og udfyld GMCMAP_AID og GMCMAP_GID

Brug:
    gmcmap_upload.py              # kør for evigt (servicen)
    gmcmap_upload.py --once -v    # send én gang og stop (test)
    gmcmap_upload.py --dry-run -v # vis URL'en (AID/GID skjult) uden at sende

Kun Pythons standardbibliotek bruges.
"""

import argparse
import csv
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

CONFIG = os.path.expanduser("~/.config/geiger/gmcmap.conf")
GEIGER_CONFIG = os.path.expanduser("~/.config/geiger/geiger.conf")
DEFAULTS = {
    "GMCMAP_URL": "http://www.gmcmap.com/log2.asp",
    "GMCMAP_INTERVAL": "300",      # sekunder mellem afsendelser (gmcmap gemmer højst 1 pr. 5 min)
    "GMCMAP_MAX_AGE_MIN": "5",     # ældre målinger sendes ikke
    "GMCMAP_AVG_MINUTES": "60",    # ACPM = gennemsnit over så mange minutter
}
TIMEOUT = 15


def log(msg):
    # Uden tidsstempel: journald sætter selv tid på (journalctl -u gmcmap-upload).
    print(msg, flush=True)


def read_conf(path):
    """KEY=VALUE-linjer (som geiger.conf). Manglende fil giver {}."""
    conf = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                conf[k.strip()] = v.strip().strip("'\"")
    except FileNotFoundError:
        pass
    return conf


def settings():
    cfg = dict(DEFAULTS)
    geiger = read_conf(GEIGER_CONFIG)
    cfg["DATA_DIR"] = os.path.expanduser(geiger.get("GEIGER_DATA_DIR", "~/Geiger"))
    if not os.path.exists(CONFIG):
        sys.exit(f"FEJL: {CONFIG} mangler (se gmcmap.conf.example)")
    cfg.update(read_conf(CONFIG))
    for k in ("GMCMAP_AID", "GMCMAP_GID"):
        v = cfg.get(k, "")
        if not v or v.startswith("DIT_") or not v.isdigit():
            sys.exit(f"FEJL: {k} er ikke udfyldt (kun cifre) i {CONFIG}")
    return cfg


def readings(data_dir, now, minutes):
    """Målinger (ts, cpm, usv) fra de sidste `minutes` minutter, ældste først."""
    since = now - timedelta(minutes=minutes)
    rows = []
    for day in {since.date(), now.date()}:
        path = os.path.join(data_dir, "csv", f"Geiger_{day:%Y-%m-%d}.csv")
        try:
            with open(path, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    try:
                        ts = datetime.strptime(r["Timestamp"], "%Y-%m-%d %H:%M:%S")
                        cpm = int(r["CPM"])
                    except (KeyError, ValueError, TypeError):
                        continue        # række uden gyldig måling (fx "ingen data")
                    if since <= ts <= now:
                        usv = float(r["uSv_h"]) if r.get("uSv_h") else None
                        rows.append((ts, cpm, usv))
        except FileNotFoundError:
            continue
    rows.sort()
    return rows


def build_url(cfg, cpm, acpm, usv):
    q = {"AID": cfg["GMCMAP_AID"], "GID": cfg["GMCMAP_GID"], "CPM": cpm, "ACPM": acpm}
    if usv is not None:
        q["uSV"] = f"{usv:.3f}"
    return cfg["GMCMAP_URL"] + "?" + urllib.parse.urlencode(q)


def masked(url):
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
    for k in ("AID", "GID"):
        q[k] = "***"
    return url.split("?")[0] + "?" + urllib.parse.urlencode(q, safe="*")


def send_once(cfg, last_sent, dry_run, verbose):
    """Sender den nyeste måling, hvis den er ny. Returnerer dens tidsstempel."""
    now = datetime.now()
    rows = readings(cfg["DATA_DIR"], now, int(cfg["GMCMAP_AVG_MINUTES"]))
    if not rows:
        if verbose:
            log("ingen gyldige målinger i den seneste time - intet sendt")
        return last_sent
    ts, cpm, usv = rows[-1]
    if ts == last_sent:
        return last_sent                                  # allerede sendt
    if now - ts > timedelta(minutes=int(cfg["GMCMAP_MAX_AGE_MIN"])):
        if verbose:
            log(f"seneste måling er fra {ts:%H:%M} (for gammel) - intet sendt")
        return last_sent
    acpm = round(sum(r[1] for r in rows) / len(rows), 1)
    url = build_url(cfg, cpm, acpm, usv)
    if dry_run:
        log(f"DRY RUN: {masked(url)}")
        return ts
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as r:
            answer = r.read(200).decode(errors="ignore").strip()
    except (urllib.error.URLError, OSError) as e:
        log(f"FEJL: kunne ikke sende måling fra {ts:%H:%M:%S}: {e}")
        return last_sent                                  # prøv igen næste gang
    # gmcmap svarer "OK.ERR0." ved succes; andre ERR-koder betyder fejl (fx forkert AID/GID).
    ok = "ERR0" in answer
    if verbose or not ok:
        log(f"{'sendt' if ok else 'AFVIST'}: {ts:%H:%M:%S} CPM={cpm} ACPM={acpm}"
            f" uSV={usv} ({len(rows)} målinger i snit) svar: {answer[:80]}")
    return ts


def main():
    ap = argparse.ArgumentParser(description="Send Geiger-målinger til gmcmap.com")
    ap.add_argument("--once", action="store_true", help="send én gang og stop")
    ap.add_argument("--dry-run", action="store_true", help="vis URL (AID/GID skjult), send intet")
    ap.add_argument("-v", "--verbose", action="store_true", help="log hver afsendelse")
    a = ap.parse_args()
    cfg = settings()
    interval = int(cfg["GMCMAP_INTERVAL"])

    if a.once or a.dry_run:
        send_once(cfg, None, a.dry_run, True)
        return 0

    log(f"start: sender til {cfg['GMCMAP_URL']} hvert {interval}. sekund fra {cfg['DATA_DIR']}/csv")
    last = None
    while True:
        if interval % 60 == 0:
            # Vågn 20 sekunder efter et helt minut, der går op i intervallet (fx 10:05:20, 10:10:20):
            # geiger_monitor.py (cron hh:mm:00) har så skrevet sin række.
            wait = (20 - time.time() % interval) % interval
            time.sleep(wait if wait > 1 else wait + interval)
        else:
            time.sleep(interval)
        try:
            last = send_once(cfg, last, False, a.verbose)
        except Exception as e:                            # servicen må ikke dø af én fejl
            log(f"FEJL: {type(e).__name__}: {e}")


if __name__ == "__main__":
    sys.exit(main())
