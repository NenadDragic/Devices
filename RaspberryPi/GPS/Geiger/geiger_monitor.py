#!/usr/bin/env python3
# Version:      1.1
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

def sparkline(history, width=720, height=120):
    pts = [(ts, c) for (ts, c, _, _) in history if c is not None]
    if len(pts) < 2:
        return "<p>For få målinger til en graf endnu.</p>"
    t0, t1 = pts[0][0], pts[-1][0]
    span = max((t1 - t0).total_seconds(), 1)
    cmax = max(c for _, c in pts) or 1
    coords = " ".join(
        f"{(ts - t0).total_seconds() / span * width:.1f},{height - c / cmax * (height - 10):.1f}"
        for ts, c in pts)
    return (f'<svg viewBox="0 0 {width} {height}" width="100%" height="{height}" '
            f'role="img" aria-label="CPM de sidste 24 timer">'
            f'<polyline fill="none" stroke="#2b6cb0" stroke-width="1.5" points="{coords}"/></svg>'
            f'<p class="small">{t0:%d/%m %H:%M} – {t1:%d/%m %H:%M}, top {cmax} CPM</p>')


def write_html(cfg, data_dir, now, cpm, usv, alarm, reasons, avg, history):
    rows = []
    for ts, c, u, s in reversed(history[-TABLE_ROWS:]):
        cls = "" if s == "OK" else ' class="warn"'
        rows.append(f"<tr{cls}><td>{ts:%Y-%m-%d %H:%M}</td><td>{'' if c is None else c}</td>"
                    f"<td>{'' if u is None else f'{u:.3f}'}</td><td>{html.escape(s)}</td></tr>")
    valid = [c for (_, c, _, _) in history if c is not None]
    status = "ALARM" if alarm else "OK"
    color = "#c53030" if alarm else "#2f855a"
    reason_html = "".join(f"<li>{html.escape(r)}</li>" for r in reasons)
    page = f"""<!DOCTYPE html>
<html lang="da">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="60">
<title>Geiger – {html.escape(cfg['STATION_NAME'])}</title>
<style>
 body {{ font-family: system-ui, sans-serif; max-width: 760px; margin: 2em auto; padding: 0 1em; color: #1a202c; }}
 .status {{ font-size: 1.6em; font-weight: bold; color: {color}; }}
 .big {{ font-size: 2.2em; font-weight: bold; }}
 table {{ border-collapse: collapse; width: 100%; font-size: .9em; }}
 td, th {{ border-bottom: 1px solid #e2e8f0; padding: .25em .5em; text-align: right; }}
 td:first-child, th:first-child, td:last-child, th:last-child {{ text-align: left; }}
 tr.warn td {{ background: #fff5f5; }}
 .small {{ color: #718096; font-size: .85em; }}
 .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1em; margin: 1em 0; }}
</style>
</head>
<body>
<h1>Geiger – {html.escape(cfg['STATION_NAME'])}</h1>
<p class="status">Status: {status}</p>
{f'<ul>{reason_html}</ul>' if reasons else ''}
<div class="grid">
 <div><div class="small">Seneste CPM</div><div class="big">{'–' if cpm is None else cpm}</div></div>
 <div><div class="small">µSv/t</div><div class="big">{'–' if usv is None else f'{usv:.3f}'}</div></div>
 <div><div class="small">Snit 24 t (CPM)</div><div class="big">{'–' if avg is None else f'{avg:.1f}'}</div></div>
 <div><div class="small">Min / max 24 t</div><div class="big">{f'{min(valid)} / {max(valid)}' if valid else '–'}</div></div>
</div>
<h2>Sidste 24 timer</h2>
{sparkline(history)}
<h2>Seneste {TABLE_ROWS} målinger</h2>
<table>
<tr><th>Tid</th><th>CPM</th><th>µSv/t</th><th>Status</th></tr>
{''.join(rows)}
</table>
<p class="small">Opdateret {now:%Y-%m-%d %H:%M:%S}. GQ GMC-800, omregning {cfg['CPM_TO_USV']} µSv/t pr. CPM.
Alarmgrænser: {cfg['ALARM_USV']} µSv/t, {cfg['ALARM_FACTOR']} x 24-timers snit, {cfg['NODATA_MINUTES']} min uden data.</p>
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
