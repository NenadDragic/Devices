#!/usr/bin/env python3
# Version:      1.3
# Date:         2026-12-07
# Test Run:
# Developper:   Nenad(a)dragic(.)com
"""
geiger_monitor.py - læser en GQ GMC-800 Geiger-tæller over USB, logger
målingen, skriver en HTML-statusside og uploader den til dragic.com.

Køres fra cron hvert minut (én måling pr. kørsel):

  * * * * * /usr/bin/python3 /home/admina/git/Devices/RaspberryPi/GPS/Geiger/geiger_monitor.py >> /var/log/geiger/geiger.log 2>&1

Normalt uploades siden én gang i timen (UPLOAD_NORMAL_MINUTES), under alarm
hvert minut (UPLOAD_ALARM_MINUTES). Alarm, hvis EN af disse er opfyldt:
  1. dosis over ALARM_USV µSv/t                 (ALARM_CONSECUTIVE målinger i træk)
  2. CPM over ALARM_FACTOR x 24-timers snit       (ALARM_CONSECUTIVE målinger i træk)
  3. ingen gyldig måling i NODATA_MINUTES minutter
Alarmen ophører efter CLEAR_READINGS normale målinger i træk. Der sendes mail
ved start og slut på en alarm (kræver msmtp).

Indstillinger:  ~/.config/geiger/geiger.conf            (se geiger.conf.example)
FTP-adgang:     ~/.config/ftp-upload/geiger.conf        (se ftp-upload.conf.example)
Data:           GEIGER_DATA_DIR (standard ~/Geiger): csv/, html/, state.json

Test uden tæller, upload og mail:
  python3 geiger_monitor.py --fake-cpm 18 --no-upload --no-mail -v
"""

import argparse
import csv
import fcntl
import ftplib
import html
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta

# Standardværdier; overskrives af geiger.conf
DEFAULTS = {
    "GEIGER_DEVICE": "/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0",
    "GEIGER_BAUD": "115200",
    "CPM_TO_USV": "0.0065",
    "GEIGER_DATA_DIR": os.path.expanduser("~/Geiger"),
    "ALARM_USV": "0.30",
    "ALARM_FACTOR": "2",
    "ALARM_CONSECUTIVE": "2",
    "MIN_AVG_READINGS": "60",
    "CLEAR_READINGS": "10",
    "NODATA_MINUTES": "5",
    "UPLOAD_NORMAL_MINUTES": "60",
    "UPLOAD_ALARM_MINUTES": "1",
    "FTP_CONFIG": os.path.expanduser("~/.config/ftp-upload/geiger.conf"),
    "FTP_REMOTEPATH": "/",
    "MAIL_TO": "",
    "MAIL_SUBJECT_PREFIX": "[Geiger GPS]",
    "STATION_NAME": "GPS, Nordsjælland",
}
DEFAULT_CONFIG = os.path.expanduser("~/.config/geiger/geiger.conf")
HTML_NAME = "index.html"  # så siden vises på https://dragic.com/Geiger/
TABLE_ROWS = 60


def log(msg):
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}", flush=True)


def read_conf(path):
    """Læs NAVN='værdi'-linjer (samme format som shell-config)."""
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


def load_settings(path):
    cfg = dict(DEFAULTS)
    if os.path.exists(path):
        if oct(os.stat(path).st_mode & 0o777) != "0o600":
            log(f"ADVARSEL: {path} bør have rettigheder 600")
        cfg.update(read_conf(path))
    else:
        log(f"ADVARSEL: {path} findes ikke, bruger standardværdier")
    return cfg


# --- Tæller -----------------------------------------------------------------

def read_cpm(device, baud, tries=3):
    """Send <GETCPM>> og returnér CPM (int) eller None."""
    import serial  # python3-serial
    for attempt in range(1, tries + 1):
        try:
            with serial.Serial(device, baud, timeout=2) as s:
                time.sleep(0.3)
                s.reset_input_buffer()
                s.write(b"<GETCPM>>")
                data = s.read(4)
            if len(data) == 4:
                cpm = int.from_bytes(data, "big")
                if 0 <= cpm < 1_000_000:
                    return cpm
                log(f"Ugyldig CPM {cpm} (forsøg {attempt})")
            else:
                log(f"Kort svar fra tælleren: {data!r} (forsøg {attempt})")
        except Exception as e:  # noqa: BLE001 - alt skal logges, ikke crashe
            log(f"FEJL ved læsning af {device}: {e} (forsøg {attempt})")
        time.sleep(1)
    return None


# --- Data --------------------------------------------------------------------

def csv_path(data_dir, day):
    return os.path.join(data_dir, "csv", f"Geiger_{day:%Y-%m-%d}.csv")


def append_csv(data_dir, ts, cpm, usv, status):
    path = csv_path(data_dir, ts)
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["Timestamp", "CPM", "uSv_h", "Status"])
        w.writerow([f"{ts:%Y-%m-%d %H:%M:%S}",
                    "" if cpm is None else cpm,
                    "" if usv is None else f"{usv:.3f}",
                    status])
    return path


def load_readings(data_dir, now, hours=24):
    """Gyldige målinger (ts, cpm, usv, status) fra de sidste `hours` timer."""
    since = now - timedelta(hours=hours)
    rows = []
    for day in (now - timedelta(days=1), now):
        path = csv_path(data_dir, day)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try:
                    ts = datetime.strptime(r["Timestamp"], "%Y-%m-%d %H:%M:%S")
                except (KeyError, ValueError):
                    continue
                if ts < since or ts > now:
                    continue
                cpm = int(r["CPM"]) if r.get("CPM") else None
                usv = float(r["uSv_h"]) if r.get("uSv_h") else None
                rows.append((ts, cpm, usv, r.get("Status", "")))
    rows.sort(key=lambda r: r[0])
    return rows


def load_state(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, path)


# --- Vurdering -----------------------------------------------------------------

def evaluate(cfg, state, now, cpm, usv, history):
    """Opdatér state og returnér (alarm, reasons, avg_cpm)."""
    alarm_usv = float(cfg["ALARM_USV"])
    factor = float(cfg["ALARM_FACTOR"])
    consecutive = int(cfg["ALARM_CONSECUTIVE"])
    clear_n = int(cfg["CLEAR_READINGS"])
    nodata_min = int(cfg["NODATA_MINUTES"])
    min_avg = int(cfg["MIN_AVG_READINGS"])

    # Snit uden den aktuelle måling og uden målinger under alarm
    valid = [c for (_, c, _, s) in history if c is not None and s == "OK"]
    avg = sum(valid) / len(valid) if len(valid) >= min_avg else None

    reasons = []
    if cpm is not None:
        state["last_valid"] = now.isoformat(timespec="seconds")
        high = []
        if usv is not None and usv > alarm_usv:
            high.append(f"dosis {usv:.3f} µSv/t > {alarm_usv:.2f}")
        if avg is not None and cpm > factor * avg:
            high.append(f"CPM {cpm} > {factor:g} x snit {avg:.1f}")
        state["high_count"] = state.get("high_count", 0) + 1 if high else 0
        state["normal_count"] = 0 if high else state.get("normal_count", 0) + 1
        if high and state["high_count"] >= consecutive:
            reasons += high
    else:
        last = state.get("last_valid")
        last_ts = datetime.fromisoformat(last) if last else None
        if last_ts is None or now - last_ts >= timedelta(minutes=nodata_min):
            since = f"siden {last_ts:%H:%M}" if last_ts else "endnu ingen måling"
            reasons.append(f"ingen data fra tælleren ({since})")
        state["normal_count"] = 0

    was_alarm = state.get("alarm", False)
    if reasons:
        alarm = True
        state["reasons"] = reasons
    elif was_alarm and state.get("normal_count", 0) < clear_n:
        # Bliv i alarm, til det har været normalt længe nok
        alarm = True
        reasons = state.get("reasons", []) + [
            f"afventer {clear_n} normale målinger i træk ({state.get('normal_count', 0)} indtil nu)"]
    else:
        alarm = False
        state.pop("reasons", None)

    if alarm and not was_alarm:
        state["alarm_since"] = now.isoformat(timespec="seconds")
    state["alarm"] = alarm
    return alarm, reasons, avg


# --- HTML ----------------------------------------------------------------------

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
    footer {
      margin-top: 5rem; font-size: 0.7rem; font-weight: 300;
      letter-spacing: 0.18em; color: #bbb; text-align: center;
    }
"""
FONT_LINK = ('<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:'
             'ital,wght@0,300;0,400;1,300&display=swap" rel="stylesheet">')


def sparkline(history, width=960, height=140):
    buckets = {}
    for ts, c, _, _ in history:
        if c is not None:
            key = ts.replace(minute=ts.minute - ts.minute % 10, second=0)
            buckets.setdefault(key, []).append(c)
    pts = [(k, sum(v) / len(v)) for k, v in sorted(buckets.items())]  # snit pr. 10 min
    if len(pts) < 2:
        return '<p class="chart-note">For få målinger til en graf endnu</p>'
    t0, t1 = pts[0][0], pts[-1][0]
    span = max((t1 - t0).total_seconds(), 1)
    cmax = max(c for _, c in pts) or 1
    coords = " ".join(
        f"{(ts - t0).total_seconds() / span * width:.1f},{height - c / cmax * (height - 10):.1f}"
        for ts, c in pts)
    return (f'<div class="chart"><svg viewBox="0 0 {width} {height}" width="100%" height="{height}" '
            f'preserveAspectRatio="none" role="img" aria-label="CPM de sidste 24 timer">'
            f'<polyline fill="none" stroke="#888" stroke-width="1" vector-effect="non-scaling-stroke" '
            f'points="{coords}"/></svg></div>'
            f'<p class="chart-note">{t0:%d/%m %H:%M} – {t1:%d/%m %H:%M} &nbsp;·&nbsp; snit pr. 10 min &nbsp;·&nbsp; top {cmax:.0f} CPM</p>')


def write_html(cfg, data_dir, now, cpm, usv, alarm, reasons, avg, history):
    row_cls = {"OK": ("", "status-ok"), "HØJ": ("warn", "status-warn"),
               "ALARM": ("alarm", "status-alarm"), "INGEN DATA": ("alarm", "status-alarm")}
    rank = {"OK": 0, "HØJ": 1, "ALARM": 2, "INGEN DATA": 2}

    # Normalt: én række pr. time (snit, min-max, antal målinger, værste status)
    hours = {}
    for ts, c, u, s in history:
        hours.setdefault(ts.replace(minute=0, second=0), []).append((c, u, s))
    hour_rows = []
    for h in sorted(hours, reverse=True):
        vals = hours[h]
        cs = [c for c, _, _ in vals if c is not None]
        us = [u for _, u, _ in vals if u is not None]
        worst = max((s for _, _, s in vals), key=lambda s: rank.get(s, 0))
        tr, td = row_cls.get(worst, ("", "status-ok"))
        hour_rows.append(
            f'<tr class="{tr}"><td>{h:%Y-%m-%d %H}:00</td>'
            f'<td class="right">{f"{sum(cs) / len(cs):.1f}" if cs else "–"}</td>'
            f'<td class="right dim">{f"{min(cs)}–{max(cs)}" if cs else "–"}</td>'
            f'<td class="right">{f"{sum(us) / len(us):.3f}" if us else "–"}</td>'
            f'<td class="right dim">{len(vals)}</td>'
            f'<td class="{td}">{html.escape(worst)}</td></tr>')
    if not hour_rows:
        hour_rows.append('<tr><td colspan="6" class="empty">Ingen målinger endnu</td></tr>')

    # Under alarm: også hvert minut (de seneste TABLE_ROWS målinger)
    minute_rows = []
    if alarm:
        for ts, c, u, s in reversed(history[-TABLE_ROWS:]):
            tr, td = row_cls.get(s, ("", "status-ok"))
            minute_rows.append(f'<tr class="{tr}"><td>{ts:%Y-%m-%d %H:%M}</td>'
                               f'<td class="right">{"" if c is None else c}</td>'
                               f'<td class="right">{"" if u is None else f"{u:.3f}"}</td>'
                               f'<td class="{td}">{html.escape(s)}</td></tr>')
    minute_html = "" if not minute_rows else f"""
    <div class="section-label status-alarm">Alarm — minut for minut (seneste {TABLE_ROWS})</div>
    <table>
      <thead><tr><th>Tid</th><th class="right">CPM</th><th class="right"><span class="nocase">µSv/t</span></th><th>Status</th></tr></thead>
      <tbody>{''.join(minute_rows)}</tbody>
    </table>
"""
    valid = [c for (_, c, _, _) in history if c is not None]
    status = "ALARM" if alarm else "OK"
    usv_cls = "alarm" if alarm else ""
    reason_rows = "".join(
        f'<div class="info-row"><span class="info-label">Årsag</span>'
        f'<span class="info-text status-alarm">{html.escape(r)}</span></div>' for r in reasons)
    station = html.escape(cfg["STATION_NAME"])
    page = f"""<!DOCTYPE html>
<html lang="da">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="refresh" content="60">
  <title>Geiger Monitor — Dragic.com</title>
  {FONT_LINK}
  <style>{SITE_CSS}</style>
</head>
<body>
  <main>
    <a href="https://www.dragic.com" class="site-name">Dragic.com</a>
    <h1>Geiger Monitor</h1>
    <p class="tagline">Baggrundsstråling — {station}</p>
    <div class="divider"></div>

    <div class="info-block">
      <div class="info-row">
        <span class="info-label">Måling</span>
        <span class="info-text">GQ GMC-800 Geiger-tæller, én måling i minuttet. Dosis = CPM × {html.escape(cfg['CPM_TO_USV'])} µSv/t. Normal dansk baggrund er ca. 0,08–0,15 µSv/t.</span>
      </div>
      <div class="info-row">
        <span class="info-label">Alarm</span>
        <span class="info-text">Over {html.escape(cfg['ALARM_USV'])} µSv/t eller {html.escape(cfg['ALARM_FACTOR'])} × døgnets gennemsnit ({html.escape(cfg['ALARM_CONSECUTIVE'])} målinger i træk), eller ingen data i {html.escape(cfg['NODATA_MINUTES'])} minutter.</span>
      </div>
      <div class="info-row">
        <span class="info-label">Visning</span>
        <span class="info-text">Én række pr. time med gennemsnit og værste status. Under alarm vises også hvert minut, og siden opdateres hvert minut i stedet for hver time.</span>
      </div>
      <div class="info-row">
        <span class="info-label">Status</span>
        <span class="info-text">
          <span class="legend-ok">&#9679; OK</span>
          <span class="legend-warn">&#9679; Høj</span>
          <span class="legend-alarm">&#9679; Alarm / ingen data</span>
        </span>
      </div>
      {reason_rows}
    </div>

    <p class="meta">
      <span><span class="live-dot{' alarm' if alarm else ''}"></span><span class="{'status-alarm' if alarm else 'status-ok'}">{status}</span></span>
      <span>Opdateret: {now:%Y-%m-%d %H:%M}</span>
    </p>

    <div class="section-label">Lige nu</div>
    <div class="cards">
      <div class="card"><div class="label">CPM</div><div class="value {usv_cls}">{'–' if cpm is None else cpm}</div></div>
      <div class="card"><div class="label"><span class="nocase">µSv/t</span></div><div class="value {usv_cls}">{'–' if usv is None else f'{usv:.3f}'}</div></div>
      <div class="card"><div class="label">Snit 24 t (CPM)</div><div class="value muted">{'–' if avg is None else f'{avg:.1f}'}</div></div>
      <div class="card"><div class="label">Min / max 24 t</div><div class="value muted">{f'{min(valid)} / {max(valid)}' if valid else '–'}</div></div>
    </div>

    <div class="section-label">Sidste 24 timer (CPM)</div>
    {sparkline(history)}

{minute_html}
    <div class="section-label">Time for time — sidste 24 timer</div>
    <table>
      <thead><tr><th>Time</th><th class="right">CPM snit</th><th class="right">Min–max</th><th class="right"><span class="nocase">µSv/t</span> snit</th><th class="right">Målinger</th><th>Status</th></tr></thead>
      <tbody>{''.join(hour_rows)}</tbody>
    </table>
  </main>
  <footer>© {now:%Y} Nenad Ahlstrøm Dragic</footer>
</body>
</html>
"""
    path = os.path.join(data_dir, "html", HTML_NAME)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(page)
    os.replace(tmp, path)
    return path


# --- Upload og mail ------------------------------------------------------------

def upload(cfg, files):
    path = cfg["FTP_CONFIG"]
    if not os.access(path, os.R_OK):
        log(f"FEJL: mangler FTP-konfiguration {path}")
        return False
    if oct(os.stat(path).st_mode & 0o777) != "0o600":
        log(f"ADVARSEL: {path} bør have rettigheder 600")
    ftp_cfg = read_conf(path)
    for k in ("FTP_HOST", "FTP_USER", "FTP_PASS"):
        if not ftp_cfg.get(k) or ftp_cfg.get(k) == "hemmelig-adgangskode":
            log(f"FEJL: {k} mangler eller er ikke udfyldt i {path}")
            return False
    try:
        with ftplib.FTP(ftp_cfg["FTP_HOST"], timeout=30) as ftp:
            ftp.login(ftp_cfg["FTP_USER"], ftp_cfg["FTP_PASS"])
            ftp.cwd(cfg["FTP_REMOTEPATH"])
            for local in files:
                with open(local, "rb") as f:
                    ftp.storbinary(f"STOR {os.path.basename(local)}", f)
        log(f"Upload OK: {', '.join(os.path.basename(p) for p in files)}")
        return True
    except (ftplib.all_errors) as e:
        log(f"FEJL ved upload: {e}")
        return False


def send_mail(cfg, subject, body):
    to = cfg.get("MAIL_TO", "")
    if not to or to == "din@mailadresse.dk":
        log("Mail ikke sendt: MAIL_TO er ikke sat")
        return False
    msmtp = shutil.which("msmtp")
    if not msmtp:
        log("Mail ikke sendt: msmtp er ikke installeret")
        return False
    msg = f"To: {to}\nSubject: {cfg['MAIL_SUBJECT_PREFIX']} {subject}\n" \
          f"Content-Type: text/plain; charset=utf-8\n\n{body}\n"
    r = subprocess.run([msmtp, "-t"], input=msg.encode("utf-8"), capture_output=True)
    if r.returncode != 0:
        log(f"FEJL ved mail: {r.stderr.decode(errors='replace').strip()}")
        return False
    log(f"Mail sendt: {subject}")
    return True


# --- Hovedprogram --------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="Geiger-måling, HTML og upload (én kørsel).")
    ap.add_argument("--config", default=DEFAULT_CONFIG)
    ap.add_argument("--fake-cpm", type=int, help="brug denne CPM i stedet for tælleren (test)")
    ap.add_argument("--fake-nodata", action="store_true", help="simulér at tælleren ikke svarer (test)")
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--no-mail", action="store_true")
    ap.add_argument("--force-upload", action="store_true", help="upload nu uanset interval")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    cfg = load_settings(args.config)
    data_dir = cfg["GEIGER_DATA_DIR"]
    for sub in ("csv", "html"):
        os.makedirs(os.path.join(data_dir, sub), exist_ok=True)

    lock = open(os.path.join(data_dir, ".lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log("En anden kørsel er i gang, springer over")
        return 0

    now = datetime.now().replace(microsecond=0)
    if args.fake_nodata:
        cpm = None
    elif args.fake_cpm is not None:
        cpm = args.fake_cpm
    else:
        cpm = read_cpm(cfg["GEIGER_DEVICE"], int(cfg["GEIGER_BAUD"]))
    usv = None if cpm is None else cpm * float(cfg["CPM_TO_USV"])

    state_path = os.path.join(data_dir, "state.json")
    state = load_state(state_path)
    was_alarm = state.get("alarm", False)
    history = load_readings(data_dir, now)
    alarm, reasons, avg = evaluate(cfg, state, now, cpm, usv, history)

    if cpm is None:
        status = "INGEN DATA"
    elif alarm:
        status = "ALARM"
    elif state.get("high_count", 0) > 0:
        status = "HØJ"  # over grænsen, men endnu ikke ALARM_CONSECUTIVE gange
    else:
        status = "OK"
    append_csv(data_dir, now, cpm, usv, status)
    history = load_readings(data_dir, now)
    page = write_html(cfg, data_dir, now, cpm, usv, alarm, reasons, avg, history)

    # Mail ved skift
    if not args.no_mail:
        if alarm and not was_alarm:
            send_mail(cfg, "ALARM", f"Alarm {now:%Y-%m-%d %H:%M}:\n" + "\n".join(reasons) +
                      f"\n\nSeneste CPM: {cpm}, µSv/t: {'' if usv is None else f'{usv:.3f}'}")
        elif was_alarm and not alarm:
            send_mail(cfg, "normal igen", f"Normal igen {now:%Y-%m-%d %H:%M}.\n"
                      f"Alarmen startede {state.get('alarm_since', '?')}.\nSeneste CPM: {cpm}")

    # Upload efter interval
    interval = int(cfg["UPLOAD_ALARM_MINUTES"] if alarm else cfg["UPLOAD_NORMAL_MINUTES"])
    last_up = state.get("last_upload")
    due = (args.force_upload or last_up is None or alarm != was_alarm or
           now - datetime.fromisoformat(last_up) >= timedelta(minutes=interval) - timedelta(seconds=30))
    uploaded = False
    if due and not args.no_upload:
        uploaded = upload(cfg, [page, csv_path(data_dir, now)])
        if uploaded:
            state["last_upload"] = now.isoformat(timespec="seconds")
    save_state(state_path, state)

    msg = (f"CPM={'-' if cpm is None else cpm} µSv/t={'-' if usv is None else f'{usv:.3f}'} "
           f"snit24={'-' if avg is None else f'{avg:.1f}'} status={status}"
           f"{' upload' if uploaded else ''}")
    if args.verbose or alarm or cpm is None or uploaded:
        log(msg + ("" if not reasons else " | " + "; ".join(reasons)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
