# FR24 Dashboard Generator - Data_Output.py

Fetches live data from the local FlightRadar24 feeder and writes two static web pages: a dashboard with feeder statistics and an aircraft table (`fr24_dashboard.html`), and an interactive Leaflet map with aircraft positions (`fr24_map.html`). Started every 2 minutes by `FR24.timer`.

---

## Usage

```console
cd ~/Scripts/FR24-Output && python3 ~/git/Devices/RaspberryPi/Flight/Data_Output.py [PI_IP]
```

The HTML files are written to the current directory (the service sets `WorkingDirectory=/home/pi/Scripts/FR24-Output/`).

Prerequisites:

- `python3`; `folium` for the map (without it the map is skipped with a message)
- The feeder's web interface on port 8754

### Configuration (top of script)

| Variable | Default | Meaning |
| --- | --- | --- |
| `PI_IP` | first argument, else `10.0.0.6` | Address of the feeder |
| `PORT` | `8754` | Feeder web port |
| `TIMEOUT` | `5` | Seconds per HTTP request |
| `OUT_DASH`, `OUT_MAP` | `fr24_dashboard.html`, `fr24_map.html` | Output files (relative to the working directory) |

---

## What the Script Does

### Step 1 – Fetch

Reads `http://PI_IP:8754/flights.json` and `/monitor.json`. A failed request prints `[ERROR]` and returns nothing; if both fail the script exits 1.

### Step 2 – Dashboard

Builds the dashboard HTML from the monitor data (radar ID, feed status, tracked aircraft, receiver, messages, timeouts, uptime) and the aircraft list, and writes `fr24_dashboard.html`.

### Step 3 – Map

With `folium` installed, draws every aircraft that has a position on a CARTO map centred on Denmark and writes `fr24_map.html`.

### Step 4 – Summary

Prints the saved files, the number of aircraft and the main feeder figures.

---

## Notes

- The CARTO tile URL contains an API key. It is also in the published `fr24_map.html`, so it is public anyway.
- `10.0.0.6` is hardcoded as the default feeder address.
- Output messages are in English, code comments in Danish.
