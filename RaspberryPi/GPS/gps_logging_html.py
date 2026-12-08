import gps
import time
import math
import os
import sys
import json
import shlex
import shutil
import subprocess
from datetime import datetime
from string import Template

# --- KONFIGURATION ---
DATA_DIR = "/home/admina/GPS"                  # data folder (not in Git)
BASE_DIR = os.path.join(DATA_DIR, "logs")
CRASH_LOG = os.path.join(DATA_DIR, "crash_log.txt")
DEFAULT_LAT = 56.078441667
DEFAULT_LON = 12.445576667
SPOOFING_THRESHOLD_METERS = 500
CSV_INTERVAL = 60
HTML_INTERVAL = 3600
MAX_HTML_ROWS = 500

# Mail ved unormale værdier (spoofing, jamming, nedbrud). Modtager og
# indstillinger ligger uden for Git i MAIL_CONFIG; uden MAIL_TO sendes intet.
MAIL_CONFIG = os.path.expanduser("~/.config/gps/gps.conf")
MAIL_STATE = os.path.join(DATA_DIR, "mail_state.json")
MAIL_DEFAULTS = {
    "MAIL_TO": "",
    "MAIL_SUBJECT_PREFIX": "[GPS]",
    "MAIL_COOLDOWN_MINUTES": "30",   # højst én mail pr. hændelsestype i dette tidsrum
    "JAMMING_CLEAR_SECONDS": "120",  # så længe skal der være >= 3 satellitter før "normal igen"
}

HTML_STYLE = Template("""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>GPS Monitor — Dragic.com</title>
  <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;1,300&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after { margin: 0; padding: 0; box-sizing: border-box; }
    body {
      background-color: #f7f5f1;
      font-family: 'Cormorant Garamond', Georgia, serif;
      color: #1a1a1a;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 4rem 2rem 6rem;
    }
    main { max-width: 900px; width: 100%; animation: fadein 1.4s ease both; }
    @keyframes fadein {
      from { opacity: 0; transform: translateY(14px); }
      to   { opacity: 1; transform: translateY(0); }
    }
    .site-name {
      display: block;
      font-size: 0.75rem; font-weight: 300; letter-spacing: 0.3em;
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
    }
    table { width: 100%; border-collapse: collapse; }
    thead tr { border-bottom: 1px solid #ccc; }
    thead th {
      font-size: 0.7rem; font-weight: 300; letter-spacing: 0.25em;
      text-transform: uppercase; color: #999; padding: 0 0.5rem 0.9rem; text-align: left;
    }
    thead th:first-child { padding-left: 0; }
    tbody tr { border-bottom: 1px solid #e8e4de; transition: background 0.15s; }
    tbody tr:hover { background: #f0ede8; }
    tbody tr.alarm { background: #fdf0f0; }
    tbody tr.alarm:hover { background: #f9e4e4; }
    tbody td {
      font-size: 1.0rem; font-weight: 300; line-height: 1.5;
      padding: 0.85rem 0.5rem; color: #333; vertical-align: top;
    }
    tbody td:first-child { padding-left: 0; }
    .status-ok { color: #888; }
    .status-alarm { font-weight: 400; color: #b94a48; }
    .status-warn { font-weight: 400; color: #c07a2a; }
    .info-block {
      border-top: 1px solid #e8e4de;
      margin-bottom: 2.2rem;
    }
    .info-row {
      display: flex;
      gap: 1.5rem;
      padding: 0.7rem 0;
      border-bottom: 1px solid #e8e4de;
      align-items: baseline;
    }
    .info-label {
      font-size: 0.68rem;
      font-weight: 300;
      letter-spacing: 0.25em;
      text-transform: uppercase;
      color: #aaa;
      min-width: 80px;
      flex-shrink: 0;
    }
    .info-text {
      font-size: 0.92rem;
      font-weight: 300;
      color: #555;
      font-style: italic;
      line-height: 1.55;
    }
    .legend-ok   { color: #888; margin-right: 1.2rem; }
    .legend-warn { color: #c07a2a; margin-right: 1.2rem; }
    .legend-alarm { color: #b94a48; }
    footer {
      margin-top: 5rem; font-size: 0.7rem; font-weight: 300;
      letter-spacing: 0.18em; color: #bbb; text-align: center;
    }
  </style>
</head>
<body>
  <main>
    <a href="https://www.dragic.com" class="site-name">Dragic.com</a>
    <h1>GPS Monitor</h1>
    <p class="tagline">Live position log — Hornbæk reference point</p>
    <div class="divider"></div>

    <div class="info-block">
      <div class="info-row">
        <span class="info-label">Spoofing</span>
        <span class="info-text">A sudden position shift of more than 500 m from the reference point triggers an alarm — indicating a potentially falsified GPS signal.</span>
      </div>
      <div class="info-row">
        <span class="info-label">Jamming</span>
        <span class="info-text">Fewer than 3 visible satellites detected — possible interference with the GPS signal.</span>
      </div>
      <div class="info-row">
        <span class="info-label">Parameters</span>
        <span class="info-text">Reference: Hornbæk (56.0784°N, 12.4456°E) &nbsp;·&nbsp; Threshold: 500 m &nbsp;·&nbsp; CSV interval: every 60 s &nbsp;·&nbsp; HTML: every hour or on event</span>
      </div>
      <div class="info-row">
        <span class="info-label">Status</span>
        <span class="info-text">
          <span class="legend-ok">&#9679; OK</span>
          <span class="legend-warn">&#9679; Jamming</span>
          <span class="legend-alarm">&#9679; Spoofing</span>
        </span>
      </div>
    </div>

    <p class="meta">Reference: $lat, $lon &nbsp;·&nbsp; Max rows: $max_rows &nbsp;·&nbsp; Generated: $generated</p>
    <table>
      <thead>
        <tr>
          <th>Timestamp</th>
          <th>Latitude</th>
          <th>Longitude</th>
          <th>Distance</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
$rows
      </tbody>
    </table>
  </main>
  <footer>© 2026 Nenad Ahlstrøm Dragic</footer>
</body>
</html>
""")

def haversine(lat1, lon1, lat2, lon2):
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2)**2
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def get_paths():
    date_str = datetime.now().strftime('%Y-%m-%d')
    return {
        "csv": os.path.join(BASE_DIR, "csv", f"GPS_Data_{date_str}.csv"),
        "html": os.path.join(BASE_DIR, "html", "GPS_Status_Rapport.html")
    }

def init_files():
    paths = get_paths()
    os.makedirs(os.path.join(BASE_DIR, "csv"), exist_ok=True)
    os.makedirs(os.path.join(BASE_DIR, "html"), exist_ok=True)

    if not os.path.exists(paths["csv"]):
        with open(paths["csv"], "w", encoding="utf-8") as f:
            f.write("Timestamp,Latitude,Longitude,Dist_to_Default,Status\n")

    if not os.path.exists(paths["html"]):
        write_html([])

def log_to_csv(lat, lon, dist, status):
    path = get_paths()["csv"]
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')},{lat},{lon},{dist:.2f},{status}\n")
    except Exception:
        pass

def write_html(rows):
    """Write the full HTML file from a list of row dicts."""
    path = get_paths()["html"]
    row_html = ""
    for r in rows[:MAX_HTML_ROWS]:
        css = ""
        status_css = "status-ok"
        if "SPOOFING" in r["status"]:
            css = " alarm"
            status_css = "status-alarm"
        elif "JAMMING" in r["status"] or "ADVARSEL" in r["status"]:
            css = " alarm"
            status_css = "status-warn"
        row_html += (
            f'        <tr class="{css.strip()}">'
            f'<td>{r["timestamp"]}</td>'
            f'<td>{r["lat"]:.8f}</td>'
            f'<td>{r["lon"]:.8f}</td>'
            f'<td>{r["dist"]:.2f} m</td>'
            f'<td class="{status_css}">{r["status"]}</td>'
            f'</tr>\n'
        )

    html = HTML_STYLE.substitute(
        lat=DEFAULT_LAT,
        lon=DEFAULT_LON,
        max_rows=MAX_HTML_ROWS,
        generated=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        rows=row_html
    )
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
    except Exception as e:
        with open(CRASH_LOG, "a") as err_f:
            err_f.write(f"HTML Error: {str(e)}\n")

def load_existing_rows():
    """Load existing rows from CSV to prepopulate HTML on restart."""
    path = get_paths()["csv"]
    rows = []
    if not os.path.exists(path):
        return rows
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()[1:]  # Skip header
        for line in reversed(lines[-MAX_HTML_ROWS:]):
            parts = line.strip().split(",")
            if len(parts) >= 5:
                rows.append({
                    "timestamp": parts[0],
                    "lat": float(parts[1]) if parts[1] else 0.0,
                    "lon": float(parts[2]) if parts[2] else 0.0,
                    "dist": float(parts[3]) if parts[3] else 0.0,
                    "status": parts[4]
                })
    except Exception:
        pass
    return rows

def load_mail_config():
    cfg = dict(MAIL_DEFAULTS)
    try:
        with open(MAIL_CONFIG, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                parts = shlex.split(val, comments=True)
                cfg[key.strip()] = parts[0] if parts else ""
    except FileNotFoundError:
        pass
    return cfg


def load_mail_state():
    try:
        with open(MAIL_STATE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_mail_state(state):
    tmp = MAIL_STATE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f)
        os.replace(tmp, MAIL_STATE)
    except OSError:
        pass


def send_mail(subject, body):
    to = MAIL_CFG.get("MAIL_TO", "")
    msmtp = shutil.which("msmtp")
    if not to or not msmtp:
        return False
    msg = (f"To: {to}\nSubject: {MAIL_CFG['MAIL_SUBJECT_PREFIX']} {subject}\n"
           f"Content-Type: text/plain; charset=utf-8\n\n{body}\n")
    try:
        r = subprocess.run([msmtp, "-t"], input=msg.encode("utf-8"),
                           capture_output=True, timeout=60)
        ok = r.returncode == 0
        err = r.stderr.decode(errors="replace").strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        ok, err = False, str(e)
    if not ok:
        with open(CRASH_LOG, "a") as f:
            f.write(f"{datetime.now()}: Mail fejlede ({subject}): {err}\n")
    return ok


def mail_event(kind, subject, body, force=False):
    """Send mail for en hændelsestype, højst én pr. MAIL_COOLDOWN_MINUTES.
    Undertrykte hændelser tælles og nævnes i næste mail."""
    state = load_mail_state()
    entry = state.get(kind, {"last": 0, "suppressed": 0})
    cooldown = float(MAIL_CFG["MAIL_COOLDOWN_MINUTES"]) * 60
    now = time.time()
    if not force and now - entry["last"] < cooldown:
        entry["suppressed"] += 1
    else:
        if entry["suppressed"]:
            body += f"\n\n({entry['suppressed']} lignende hændelser siden sidste mail blev ikke sendt.)"
        if send_mail(subject, body):
            entry = {"last": now, "suppressed": 0}
    state[kind] = entry
    save_mail_state(state)


def now_text():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


MAIL_CFG = load_mail_config()

if "--test-mail" in sys.argv:
    if not MAIL_CFG["MAIL_TO"]:
        sys.exit(f"MAIL_TO er ikke sat i {MAIL_CONFIG}")
    ok = send_mail("test", f"Testmail fra gps_logging_html.py {now_text()}.")
    print("Mail sendt" if ok else f"Mail fejlede, se {CRASH_LOG}")
    sys.exit(0 if ok else 1)

# --- HOVEDPROGRAM ---
last_lat, last_lon = None, None
jamming_active = False
jamming_since = 0.0
sats_ok_since = None
last_csv_time = 0
last_html_time = 0
first_run = True

init_files()
html_rows = load_existing_rows()

def add_row(status, lat=0.0, lon=0.0, dist=0.0):
    global html_rows
    html_rows.insert(0, {"timestamp": now_text(), "lat": lat, "lon": lon,
                         "dist": dist, "status": status})
    html_rows = html_rows[:MAX_HTML_ROWS]
    write_html(html_rows)

try:
    session = gps.gps(mode=gps.WATCH_ENABLE)
    while True:
        report = session.next()
        current_time = time.time()

        if report['class'] == 'TPV':
            lat = getattr(report, 'lat', 0.0)
            lon = getattr(report, 'lon', 0.0)
            dist_to_def = haversine(DEFAULT_LAT, DEFAULT_LON, lat, lon)

            # 1. CSV log (hvert sekund)
            if current_time - last_csv_time >= CSV_INTERVAL:
                log_to_csv(lat, lon, dist_to_def, "OK")
                last_csv_time = current_time

            # 2. Hændelse detektering
            is_event = False
            status = "OK"
            # Uden fix sender gpsd lat/lon 0; de sammenlignes ikke, så et
            # fix efter et hul ikke ligner et spring på flere tusind km.
            if last_lat is not None and lat != 0:
                jump = haversine(last_lat, last_lon, lat, lon)
                if jump > SPOOFING_THRESHOLD_METERS:
                    status = "⚠️ ALARM: SPOOFING"
                    is_event = True
                    mail_event("spoofing", "ALARM: spoofing mistænkt",
                               f"Tid: {now_text()}\n"
                               f"Positionen sprang {jump:.0f} m mellem to fix "
                               f"(grænse {SPOOFING_THRESHOLD_METERS} m).\n"
                               f"Før: {last_lat:.6f}, {last_lon:.6f}\n"
                               f"Nu:  {lat:.6f}, {lon:.6f}\n"
                               f"Afstand til referencen: {dist_to_def:.0f} m\n"
                               f"Side: https://dragic.com/gps/GPS_Status_Rapport.html")

            # 3. HTML log (time-basis, hændelse eller første kørsel)
            if first_run or is_event or (current_time - last_html_time >= HTML_INTERVAL):
                row_status = "System Start" if first_run else status
                new_row = {
                    "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    "lat": lat,
                    "lon": lon,
                    "dist": dist_to_def,
                    "status": row_status
                }
                html_rows.insert(0, new_row)
                if len(html_rows) > MAX_HTML_ROWS:
                    html_rows = html_rows[:MAX_HTML_ROWS]
                write_html(html_rows)
                last_html_time = current_time
                first_run = False

            if lat != 0:
                last_lat, last_lon = lat, lon

        if report['class'] == 'SKY':
            sats = getattr(report, 'satellites', [])
            if len(sats) < 3 and not first_run:
                sats_ok_since = None
                log_to_csv(0, 0, 0, "JAMMING_WARNING")
                # Én række og én mail ved starten, ikke for hver SKY-rapport
                if not jamming_active:
                    jamming_active = True
                    jamming_since = current_time
                    add_row("📡 ADVARSEL: Jamming mistænkt")
                    mail_event("jamming", "ADVARSEL: jamming mistænkt",
                               f"Tid: {now_text()}\n"
                               f"Kun {len(sats)} synlige satellitter (under 3).\n"
                               f"Der kommer en mail, når der igen har været mindst 3 i "
                               f"{MAIL_CFG['JAMMING_CLEAR_SECONDS']} sekunder.\n"
                               f"Side: https://dragic.com/gps/GPS_Status_Rapport.html")
            elif jamming_active and len(sats) >= 3:
                if sats_ok_since is None:
                    sats_ok_since = current_time
                elif current_time - sats_ok_since >= float(MAIL_CFG["JAMMING_CLEAR_SECONDS"]):
                    jamming_active = False
                    minutes = (current_time - jamming_since) / 60
                    add_row("OK: satellitter tilbage")
                    mail_event("jamming_end", "normal igen: satellitter tilbage",
                               f"Tid: {now_text()}\n"
                               f"{len(sats)} synlige satellitter igen. "
                               f"Advarslen varede ca. {minutes:.0f} minutter.", force=True)

        time.sleep(0.1)

except Exception as e:
    with open(CRASH_LOG, "a") as f:
        f.write(f"{datetime.now()}: {str(e)}\n")
    mail_event("crash", "FEJL: GPS-monitoren stoppede",
               f"Tid: {now_text()}\nFejl: {e!r}\n"
               f"GPS.service genstarter scriptet efter 60 sekunder.\n"
               f"Se {CRASH_LOG} og: journalctl -u GPS.service")
    sys.exit(1)
