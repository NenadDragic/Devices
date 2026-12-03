#!/usr/bin/env python3
"""
FR24 Dashboard Generator
Henter live data fra lokal FR24 feeder og genererer:
  - fr24_dashboard.html  → statisk dashboard med statistik og fly-tabel
  - fr24_map.html        → interaktivt Leaflet-kort med fly-positioner
Brug: python3 fr24_dashboard.py [PI_IP]
"""

import urllib.request
import json
import sys
import os
from datetime import datetime

try:
    import folium
    HAS_FOLIUM = True
except ImportError:
    HAS_FOLIUM = False

PI_IP   = sys.argv[1] if len(sys.argv) > 1 else "10.0.0.6"
PORT    = 8754
TIMEOUT = 5
OUT_DASH = "fr24_dashboard.html"
OUT_MAP  = "fr24_map.html"

IDX_ICAO     = 0
IDX_LAT      = 1
IDX_LON      = 2
IDX_HEADING  = 3
IDX_ALT      = 4
IDX_SPEED    = 5
IDX_SQUAWK   = 6
IDX_CALLSIGN = 16


def fetch(endpoint):
    url = f"http://{PI_IP}:{PORT}/{endpoint}"
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        print(f"[ERROR] Could not fetch {url}: {e}")
        return None


def heading_arrow(h):
    try:
        arrows = ["↑","↗","→","↘","↓","↙","←","↖"]
        return arrows[round(int(h) % 360 / 45) % 8]
    except:
        return "·"


def fmt_uptime(seconds):
    try:
        s = int(seconds)
        d, rem = divmod(s, 86400)
        h, rem = divmod(rem, 3600)
        m, _   = divmod(rem, 60)
        parts = []
        if d: parts.append(f"{d}d")
        if h: parts.append(f"{h}h")
        parts.append(f"{m}min")
        return " ".join(parts)
    except:
        return "—"


def fmt_msgs(n):
    try:
        return f"{int(n):,}".replace(",", ".")
    except:
        return str(n)


# ── Kort ───────────────────────────────────────────────────────
def generate_map(flights_data):
    if not HAS_FOLIUM:
        print("[!] folium not installed — map skipped")
        return

    # Centrer over Danmark
    m = folium.Map(
        location=[56.0, 11.5],
        zoom_start=7,
        tiles="https://basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}.png?key=cb1_3lu9_1_ced229daa3fa441b72da4de3",
        attr='&copy; <a href="https://carto.com/attributions">CARTO</a>',
        prefer_canvas=True,
    )

    fly_med_pos = 0

    if flights_data and isinstance(flights_data, dict):
        for f in flights_data.values():
            if len(f) < 6:
                continue
            lat  = f[IDX_LAT]  if len(f) > IDX_LAT  else None
            lon  = f[IDX_LON]  if len(f) > IDX_LON  else None
            if not lat or not lon:
                continue

            icao     = (f[IDX_ICAO]   or "?").upper()
            heading  = f[IDX_HEADING] if len(f) > IDX_HEADING else 0
            alt      = f[IDX_ALT]     if len(f) > IDX_ALT     else 0
            speed    = f[IDX_SPEED]   if len(f) > IDX_SPEED   else 0
            callsign = f[IDX_CALLSIGN].strip() if len(f) > IDX_CALLSIGN and f[IDX_CALLSIGN] else icao

            alt_str  = f"{int(alt):,} ft".replace(",", ".") if alt   else "—"
            spd_str  = f"{int(speed)} kt"                   if speed else "—"
            hdg_str  = f"{int(heading)}°"                   if heading else "—"

            # Fly-ikon som roteret unicode-pil i en DivIcon
            arrow    = heading_arrow(heading)
            try:
                rot = int(heading)
            except:
                rot = 0

            popup_html = f"""
            <div style="font-family:monospace;font-size:12px;min-width:140px">
              <b style="font-size:14px">{callsign}</b><br>
              ICAO: {icao}<br>
              Højde: {alt_str}<br>
              Fart: {spd_str}<br>
              Kurs: {hdg_str}
            </div>"""

            icon_html = f"""
            <div style="
              font-size:20px;
              color:#00c8ff;
              text-shadow: 0 0 6px #00c8ff;
              transform: rotate({rot}deg);
              display:inline-block;
              line-height:1;
            ">✈</div>"""

            folium.Marker(
                location=[lat, lon],
                popup=folium.Popup(popup_html, max_width=200),
                tooltip=f"{callsign}  {alt_str}",
                icon=folium.DivIcon(
                    html=icon_html,
                    icon_size=(24, 24),
                    icon_anchor=(12, 12),
                )
            ).add_to(m)

            fly_med_pos += 1

    # Tilføj tæller i øverste venstre hjørne
    now = datetime.now().strftime("%d %b %Y  %H:%M:%S")
    title_html = f"""
    <div style="
      position: fixed; top: 12px; left: 50px; z-index: 1000;
      background: rgba(8,13,20,.85); border: 1px solid #1a2a3a;
      border-left: 3px solid #00c8ff;
      padding: 10px 16px; font-family: 'Share Tech Mono', monospace;
      color: #c8dae8; font-size: 13px; backdrop-filter: blur(4px);
    ">
      <span style="color:#00c8ff;font-size:16px">✈ FR24 Live Map</span><br>
      <span style="color:#4a6070;font-size:11px">{fly_med_pos} aircraft with position &nbsp;|&nbsp; {now}</span><br>
      <span style="color:#4a6070;font-size:11px">
        <a href="fr24_dashboard.html" style="color:#00c8ff">← Back to dashboard</a>
      </span>
    </div>"""

    m.get_root().html.add_child(folium.Element(title_html))

    # Google Fonts til titlen
    font_html = '<link href="https://fonts.googleapis.com/css2?family=Share+Tech+Mono&display=swap" rel="stylesheet">'
    m.get_root().header.add_child(folium.Element(font_html))

    m.save(OUT_MAP)
    print(f"[✓] Map saved:         {os.path.abspath(OUT_MAP)}  ({fly_med_pos} aircraft with GPS position)")


# ── Dashboard HTML ─────────────────────────────────────────────
def generate_dashboard(flights_data, monitor_data):
    now = datetime.now().strftime("%d. %b %Y  %H:%M:%S")

    radar_id     = "—"
    feed_status  = "—"
    ac_tracked   = "—"
    ac_adsb      = "—"
    ac_non_adsb  = "—"
    ac_uploaded  = "—"
    receiver_str = "—"
    num_messages = "—"
    uptime_str   = "—"
    rx_since     = "—"
    num_timeouts = "0"

    if monitor_data:
        radar_id     = monitor_data.get("feed_alias",                   "—")
        feed_status  = monitor_data.get("feed_status",                  "—")
        ac_uploaded  = monitor_data.get("feed_num_ac_tracked",          "—")
        ac_adsb      = monitor_data.get("feed_num_ac_adsb_tracked",     "—")
        ac_non_adsb  = monitor_data.get("feed_num_ac_non_adsb_tracked", "—")
        receiver_str = monitor_data.get("cfg_receiver",                 "—").upper()
        num_messages = fmt_msgs(monitor_data.get("num_messages", 0))
        num_timeouts = monitor_data.get("num_global_timeouts", "0")
        uptime_str   = fmt_uptime(monitor_data.get("local_tods", 0))
        rx_since     = monitor_data.get("last_rx_connect_time_s", "—")
        try:
            d11 = int(monitor_data.get("d11_map_size", 0))
            ac  = int(monitor_data.get("ac_map_size",  0))
            ac_tracked = str(d11 if d11 > 0 else ac)
        except:
            ac_tracked = "—"

    link_ok     = str(feed_status).lower() == "connected"
    status_text = "ONLINE" if link_ok else feed_status.upper()

    # Fly-tabel
    rows = ""
    flight_count = 0
    if flights_data and isinstance(flights_data, dict):
        flight_count = len(flights_data)
        for f in sorted(flights_data.values(),
                        key=lambda f: f[IDX_ALT] if len(f) > IDX_ALT and isinstance(f[IDX_ALT], (int,float)) else 0,
                        reverse=True):
            if len(f) < 7:
                continue
            icao     = (f[IDX_ICAO]   or "—").upper()
            lat      = f[IDX_LAT]     if len(f) > IDX_LAT     else None
            lon      = f[IDX_LON]     if len(f) > IDX_LON     else None
            heading  = f[IDX_HEADING] if len(f) > IDX_HEADING else None
            alt      = f[IDX_ALT]     if len(f) > IDX_ALT     else None
            speed    = f[IDX_SPEED]   if len(f) > IDX_SPEED   else None
            squawk   = f[IDX_SQUAWK]  if len(f) > IDX_SQUAWK  else "—"
            callsign = f[IDX_CALLSIGN].strip() if len(f) > IDX_CALLSIGN and f[IDX_CALLSIGN] else "—"

            alt_str = f"{int(alt):,} ft".replace(",",".")          if alt     else "—"
            spd_str = f"{int(speed)} kt"                           if speed   else "—"
            hdg_str = f"{heading_arrow(heading)} {int(heading)}°"  if heading else "—"
            lat_str = f"{lat:.4f}"  if lat else "—"
            lon_str = f"{lon:.4f}"  if lon else "—"

            rows += f"""
            <tr>
              <td>{icao}</td>
              <td>{callsign}</td>
              <td class="right">{alt_str}</td>
              <td class="right">{spd_str}</td>
              <td class="right">{hdg_str}</td>
              <td class="right">{squawk or '—'}</td>
              <td class="right dim">{lat_str}</td>
              <td class="right dim">{lon_str}</td>
            </tr>"""

    if not rows:
        rows = '<tr><td colspan="8" class="empty">No flights found</td></tr>'

    status_dot_color = "#6aab6a" if link_ok else "#b94a48"
    status_label_class = "status-ok" if link_ok else "status-alarm"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>FR24 Dashboard — Dragic.com</title>
  <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;1,300&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
      background-color: #f7f5f1;
      font-family: 'Cormorant Garamond', Georgia, serif;
      color: #1a1a1a;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 4rem 2rem 6rem;
    }}
    main {{ max-width: 960px; width: 100%; animation: fadein 1.4s ease both; }}
    @keyframes fadein {{
      from {{ opacity: 0; transform: translateY(14px); }}
      to   {{ opacity: 1; transform: translateY(0); }}
    }}
    .site-name {{
      font-size: 0.75rem; font-weight: 300; letter-spacing: 0.3em;
      text-transform: uppercase; color: #999; margin-bottom: 3.5rem; text-align: center;
    }}
    .site-name a {{
      color: inherit; text-decoration: none;
      transition: color 0.2s;
    }}
    .site-name a:hover {{ color: #555; }}
    h1 {{ font-size: 2.6rem; font-weight: 300; letter-spacing: 0.03em; margin-bottom: 0.4rem; line-height: 1.2; }}
    .tagline {{ font-size: 1.05rem; font-style: italic; font-weight: 300; color: #777; margin-bottom: 2.8rem; }}
    .divider {{ width: 40px; height: 1px; background: #ccc; margin: 0 0 2.8rem 0; }}
    .meta {{
      font-size: 0.75rem; font-weight: 300; letter-spacing: 0.15em;
      text-transform: uppercase; color: #aaa; margin-bottom: 2rem;
      display: flex; align-items: center; gap: 1rem; flex-wrap: wrap;
    }}
    .live-dot {{
      display: inline-block; width: 6px; height: 6px; border-radius: 50%;
      background: {status_dot_color}; margin-right: 0.3rem;
      vertical-align: middle; position: relative; top: -1px;
      animation: pulse 2s ease-in-out infinite;
    }}
    @keyframes pulse {{
      0%, 100% {{ opacity: 1; transform: scale(1); }}
      50%       {{ opacity: 0.4; transform: scale(0.7); }}
    }}
    .section-label {{
      font-size: 0.7rem; font-weight: 300; letter-spacing: 0.25em;
      text-transform: uppercase; color: #999; margin: 2.5rem 0 1rem 0;
      border-bottom: 1px solid #e8e4de; padding-bottom: 0.6rem;
    }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
      gap: 1px; background: #e8e4de;
      border: 1px solid #e8e4de;
      margin-bottom: 0.1rem;
    }}
    .card {{
      background: #f7f5f1; padding: 1.2rem 1rem;
      transition: background 0.15s;
    }}
    .card:hover {{ background: #f0ede8; }}
    .card .label {{
      font-size: 0.65rem; font-weight: 300; letter-spacing: 0.22em;
      text-transform: uppercase; color: #aaa; margin-bottom: 0.4rem;
    }}
    .card .value {{
      font-size: 1.7rem; font-weight: 300; color: #1a1a1a; line-height: 1.1;
    }}
    .card .value.muted {{ color: #888; font-size: 1.1rem; }}
    .card .value.warn  {{ color: #c07a2a; font-size: 1.1rem; }}
    table {{ width: 100%; border-collapse: collapse; }}
    thead tr {{ border-bottom: 1px solid #ccc; }}
    thead th {{
      font-size: 0.7rem; font-weight: 300; letter-spacing: 0.25em;
      text-transform: uppercase; color: #999; padding: 0 0.5rem 0.9rem; text-align: left;
    }}
    thead th:first-child {{ padding-left: 0; }}
    thead th.right {{ text-align: right; }}
    tbody tr {{ border-bottom: 1px solid #e8e4de; transition: background 0.15s; }}
    tbody tr:hover {{ background: #f0ede8; }}
    tbody td {{
      font-size: 1.0rem; font-weight: 300; line-height: 1.5;
      padding: 0.75rem 0.5rem; color: #333; vertical-align: top;
      white-space: nowrap;
    }}
    tbody td:first-child {{ padding-left: 0; color: #999; font-size: 0.8rem; letter-spacing: 0.1em; }}
    tbody td.right {{ text-align: right; }}
    tbody td.dim {{ color: #999; font-size: 0.85rem; }}
    tbody td.empty {{ text-align: center; color: #bbb; padding: 2rem; font-style: italic; }}
    .status-ok    {{ color: #888; }}
    .status-alarm {{ color: #b94a48; }}
    .map-link {{
      font-size: 0.72rem; font-weight: 300; letter-spacing: 0.18em;
      text-transform: uppercase; color: #1a1a1a; text-decoration: none;
      border-bottom: 1px solid #bbb; padding-bottom: 1px;
      transition: color 0.2s, border-color 0.2s;
    }}
    .map-link:hover {{ color: #555; border-color: #555; }}
    footer {{
      margin-top: 5rem; font-size: 0.7rem; font-weight: 300;
      letter-spacing: 0.18em; color: #bbb; text-align: center;
    }}
  </style>
</head>
<body>
  <main>
    <p class="site-name"><a href="index.html">Dragic.com</a></p>
    <h1>FR24 Dashboard</h1>
    <p class="tagline">Live FlightRadar24 feed — {radar_id}</p>
    <div class="divider"></div>
    <p class="meta">
      <span><span class="live-dot"></span><span class="{status_label_class}">{status_text}</span></span>
      <span>{PI_IP}:{PORT}</span>
      <span>Generated: {now}</span>
      {"&nbsp;·&nbsp; " + f'<a href="{OUT_MAP}" class="map-link">Live map →</a>' if HAS_FOLIUM else ""}
    </p>

    <div class="section-label">Live — aircraft in the air</div>
    <div class="cards">
      <div class="card">
        <div class="label">Aircraft now</div>
        <div class="value">{flight_count}</div>
      </div>
      <div class="card">
        <div class="label">ADS-B tracked</div>
        <div class="value">{ac_adsb}</div>
      </div>
      <div class="card">
        <div class="label">Non-ADS-B (Mode S)</div>
        <div class="value muted">{ac_non_adsb}</div>
      </div>
      <div class="card">
        <div class="label">Uploaded to FR24</div>
        <div class="value muted">{ac_uploaded}</div>
      </div>
    </div>

    <div class="section-label">Since last restart</div>
    <div class="cards">
      <div class="card">
        <div class="label">Messages received</div>
        <div class="value muted">{num_messages}</div>
      </div>
      <div class="card">
        <div class="label">Uptime</div>
        <div class="value muted">{uptime_str}</div>
      </div>
      <div class="card">
        <div class="label">Receiver online since</div>
        <div class="value muted">{rx_since}</div>
      </div>
      <div class="card">
        <div class="label">Global timeouts</div>
        <div class="value {'warn' if int(num_timeouts or 0) > 50 else 'muted'}">{num_timeouts}</div>
      </div>
      <div class="card">
        <div class="label">Receiver type</div>
        <div class="value muted">{receiver_str}</div>
      </div>
    </div>

    <div class="section-label">Flight list &nbsp;({flight_count})</div>
    <table>
      <thead>
        <tr>
          <th>ICAO</th>
          <th>Callsign</th>
          <th class="right">Altitude</th>
          <th class="right">Speed</th>
          <th class="right">Heading</th>
          <th class="right">Squawk</th>
          <th class="right">Lat</th>
          <th class="right">Lon</th>
        </tr>
      </thead>
      <tbody>{rows}</tbody>
    </table>
  </main>
  <footer>© 2026 Nenad Ahlstrøm Dragic</footer>
</body>
</html>"""
    return html


def main():
    print(f"[→] Fetching data from {PI_IP}:{PORT} ...")
    flights_data = fetch("flights.json")
    monitor_data = fetch("monitor.json")

    if flights_data is None and monitor_data is None:
        print("[!] No data received — check IP and connection.")
        sys.exit(1)

    # Dashboard
    html = generate_dashboard(flights_data, monitor_data)
    with open(OUT_DASH, "w", encoding="utf-8") as f:
        f.write(html)

    # Map
    generate_map(flights_data)

    fly = len(flights_data) if isinstance(flights_data, dict) else 0
    print(f"[✓] Dashboard saved:   {os.path.abspath(OUT_DASH)}")
    print(f"[✓] Aircraft in air:   {fly}")
    if monitor_data:
        print(f"[✓] Radar ID:          {monitor_data.get('feed_alias', '—')}")
        print(f"[✓] Feed status:       {monitor_data.get('feed_status', '—')}")
        print(f"[✓] Total messages:    {fmt_msgs(monitor_data.get('num_messages', 0))}")
        print(f"[✓] Uptime:            {fmt_uptime(monitor_data.get('local_tods', 0))}")


if __name__ == "__main__":
    main()
