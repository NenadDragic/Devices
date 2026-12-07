# GPS Monitor - gps_logging_html.py

Reads position and satellite reports from `gpsd`, measures the distance to a fixed reference position and writes a daily CSV log and an HTML status report (`GPS_Status_Rapport.html`). It flags possible spoofing (a jump of more than 500 m between two fixes) and possible jamming (fewer than 3 visible satellites). Runs continuously as `GPS.service`.

---

## Usage

```console
python3 ~/git/Devices/RaspberryPi/GPS/gps_logging_html.py
```

Normally started by `GPS.service` as `admina`.

Prerequisites:

- `gpsd` running with the receiver, and the Python module `gps` (`python3-gps`)
- Write access to `BASE_DIR` and `CRASH_LOG` (`/home/admina/GPS/crash_log.txt`)

### Configuration (top of script)

| Variable | Default | Meaning |
| --- | --- | --- |
| `DATA_DIR` | `/home/admina/GPS` | Data folder (not in Git); the only path to change when moving the data |
| `BASE_DIR` | `DATA_DIR/logs` | `csv/` and `html/` are created here |
| `CRASH_LOG` | `DATA_DIR/crash_log.txt` | Crash log |
| `DEFAULT_LAT`, `DEFAULT_LON` | home position | Reference position |
| `SPOOFING_THRESHOLD_METERS` | `500` | Jump between two fixes that counts as spoofing |
| `CSV_INTERVAL` | `60` | Seconds between CSV lines |
| `HTML_INTERVAL` | `3600` | Seconds between regular report rows |
| `MAX_HTML_ROWS` | `500` | Rows kept in the report |
| `MAIL_CONFIG` | `~/.config/gps/gps.conf` | Mail settings (not in Git), see `gps.conf.example` |
| `MAIL_STATE` | `DATA_DIR/mail_state.json` | When each kind of mail was last sent |

### Alarm mails

With `MAIL_TO` set in `~/.config/gps/gps.conf` and `msmtp` configured (`~/.msmtprc`, see `Geiger/msmtprc.example`), the script mails:

| Event | Subject | When |
| --- | --- | --- |
| Spoofing | `ALARM: spoofing mistænkt` | A jump of more than `SPOOFING_THRESHOLD_METERS` between two fixes |
| Jamming | `ADVARSEL: jamming mistænkt` | Fewer than 3 satellites; one mail and one report row at the start, not per SKY report |
| Jamming over | `normal igen: satellitter tilbage` | 3 or more satellites for `JAMMING_CLEAR_SECONDS` |
| Crash | `FEJL: GPS-monitoren stoppede` | The script stops with an error (also when `gpsd` is not reachable); `GPS.service` restarts it after 60 s |

Each kind is mailed at most once per `MAIL_COOLDOWN_MINUTES` (also across restarts); suppressed events are counted in the next mail. Mail errors go to `CRASH_LOG`. Test with `python3 gps_logging_html.py --test-mail`.

Positions without a fix (lat/lon 0) are not compared, so a fix after a gap is not taken as a spoofing jump.

---

## What the Script Does

### Step 1 – Start

Creates `csv/` and `html/`, writes the CSV header for today's file `GPS_Data_<YYYY-MM-DD>.csv` and an empty report if they are missing, and loads the rows already in the report.

### Step 2 – Position reports (TPV)

Computes the distance to the reference position (haversine). Every `CSV_INTERVAL` seconds a line is appended to today's CSV. If the new fix is more than 500 m from the previous one, the status becomes `⚠️ ALARM: SPOOFING`.

### Step 3 – Report rows

At the first fix (`System Start`), on a spoofing event, or every `HTML_INTERVAL` seconds, a row is added at the top of the report and the HTML file is rewritten (at most `MAX_HTML_ROWS` rows).

### Step 4 – Satellite reports (SKY)

If fewer than 3 satellites are visible (after the first fix), a `📡 ADVARSEL: Jamming mistænkt` row is added to the report and a `JAMMING_WARNING` line to the CSV.

### Step 5 – Crash

Any exception ends the loop; the time and message are appended to `crash_log.txt` and the script exits.

---

## Notes

- A jamming warning is written for every SKY report with fewer than 3 satellites, which can be about once a second while it lasts.
- A lost fix reported as 0/0 is not treated specially; the jump back to a real fix can count as spoofing.
- The report is in English, the statuses and code comments in Danish.
- Paths are hardcoded to the user `admina`.
