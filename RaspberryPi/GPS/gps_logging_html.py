import gps
import time
import math
import os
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

# --- HOVEDPROGRAM ---
session = gps.gps(mode=gps.WATCH_ENABLE)
last_lat, last_lon = None, None
last_csv_time = 0
last_html_time = 0
first_run = True

init_files()
html_rows = load_existing_rows()

try:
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
            if last_lat is not None and lat != 0:
                if haversine(last_lat, last_lon, lat, lon) > SPOOFING_THRESHOLD_METERS:
                    status = "⚠️ ALARM: SPOOFING"
                    is_event = True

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

            last_lat, last_lon = lat, lon

        if report['class'] == 'SKY':
            sats = getattr(report, 'satellites', [])
            if len(sats) < 3 and not first_run:
                warn_row = {
                    "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    "lat": 0.0,
                    "lon": 0.0,
                    "dist": 0.0,
                    "status": "📡 ADVARSEL: Jamming mistænkt"
                }
                html_rows.insert(0, warn_row)
                if len(html_rows) > MAX_HTML_ROWS:
                    html_rows = html_rows[:MAX_HTML_ROWS]
                write_html(html_rows)
                log_to_csv(0, 0, 0, "JAMMING_WARNING")

        time.sleep(0.1)

except Exception as e:
    with open(CRASH_LOG, "a") as f:
        f.write(f"{datetime.now()}: {str(e)}\n")
