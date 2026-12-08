# Geiger Monitor - geiger_monitor.py

Takes one reading from the GQ GMC-800 Geiger counter on USB, logs it, writes an HTML status page and uploads it to dragic.com. Detects alarms and sends a mail when an alarm starts and ends. Meant to run from cron every minute.

---

## Usage

```console
python3 ~/git/Devices/RaspberryPi/GPS/Geiger/geiger_monitor.py [options]
```

| Option | Meaning |
| --- | --- |
| `--config FILE` | Settings file (default `~/.config/geiger/geiger.conf`) |
| `--no-upload` | Do not upload |
| `--no-mail` | Do not send mail |
| `--force-upload` | Upload now, regardless of the interval |
| `-v`, `--verbose` | Always print the summary line |
| `--fake-cpm N` | Test: use N instead of reading the counter |
| `--fake-nodata` | Test: act as if the counter did not answer |

Crontab of `admina`:

```cron
* * * * * /usr/bin/python3 /home/admina/git/Devices/RaspberryPi/GPS/Geiger/geiger_monitor.py >> /var/log/geiger/geiger.log 2>&1
```

Prerequisites: `python3-serial`, membership of `dialout`, and the files made by [`setup-geiger.sh`](setup-geiger.md). Mail needs `msmtp`.

### Configuration

All settings are in `~/.config/geiger/geiger.conf` (see `geiger.conf.example`); missing keys fall back to the defaults in the script.

| Variable | Default | Meaning |
| --- | --- | --- |
| `GEIGER_DEVICE` | CH340 `by-id` path | Serial port of the counter |
| `GEIGER_BAUD` | `115200` | Baud rate (GMC-800) |
| `CPM_TO_USV` | `0.01` | µSv/h per CPM; matches the GMC-800 display (checked 2026-12-08) |
| `GEIGER_DATA_DIR` | `~/Geiger` | Data folder |
| `STATION_NAME` | `GPS, Nordsjælland` | Shown on the page |
| `ALARM_USV` | `0.30` | Dose limit in µSv/h |
| `ALARM_FACTOR` | `2` | Limit as a multiple of the 24-hour average CPM |
| `ALARM_CONSECUTIVE` | `2` | Readings in a row over a limit before the alarm starts |
| `MIN_AVG_READINGS` | `60` | Readings needed before the 24-hour average is used |
| `CLEAR_READINGS` | `10` | Normal readings in a row before the alarm ends |
| `NODATA_MINUTES` | `5` | Minutes without a valid reading before a no-data alarm |
| `UPLOAD_NORMAL_MINUTES` | `60` | Upload interval when all is well |
| `UPLOAD_ALARM_MINUTES` | `1` | Upload interval during an alarm |
| `FTP_CONFIG` | `~/.config/ftp-upload/geiger.conf` | FTP access (`FTP_HOST`, `FTP_USER`, `FTP_PASS`) |
| `FTP_REMOTEPATH` | `/` | Remote folder |
| `MAIL_TO` | – | Alarm mail recipient |
| `MAIL_SUBJECT_PREFIX` | `[Geiger GPS]` | Mail subject prefix |

---

## What the Script Does

### Step 1 – Prepare

Loads the settings (warns if the file is not mode 600), creates `csv/` and `html/` in the data folder and takes a lock (`.lock`), so two runs never overlap.

### Step 2 – Read the counter

Opens the port, sends `<GETCPM>>` and reads 4 bytes (big-endian CPM). Up to 3 tries; a missing or invalid answer gives no reading. The dose is `CPM × CPM_TO_USV`.

### Step 3 – Evaluate

Computes the 24-hour average from readings with status `OK` (once there are `MIN_AVG_READINGS`). A reading over the dose limit or over `ALARM_FACTOR` × the average counts as high; after `ALARM_CONSECUTIVE` high readings in a row the alarm starts. No valid reading for `NODATA_MINUTES` also starts an alarm. An alarm ends after `CLEAR_READINGS` normal readings in a row. State is kept in `state.json`.

### Step 4 – Log and page

Appends `Timestamp, CPM, uSv_h, Status` to `csv/Geiger_YYYY-MM-DD.csv`. Status is `OK`, `HØJ` (high but not yet an alarm), `ALARM` or `INGEN DATA`. Writes `html/index.html` (shown at https://dragic.com/Geiger/): status and reasons, latest CPM and µSv/h, 24-hour average, min/max, a 24-hour graph (10-minute averages) and a table with one row per hour for the last 24 hours (average and min-max CPM, average µSv/h, number of readings, worst status). During an alarm the page also lists the latest 60 readings minute by minute. The page uses the same layout and colours as the GPS Monitor and FR24 Dashboard pages and reloads itself every minute.

### Step 5 – Mail

When the alarm starts, mails `ALARM` with the reasons; when it ends, mails `normal igen`. Skipped with a log line if `MAIL_TO` is not set or `msmtp` is missing.

### Step 6 – Upload

Uploads the page and today's CSV with `ftplib` when the interval has passed (60 minutes normally, every minute during an alarm), and always when the alarm starts or ends.

### Step 7 – Log line

Prints one line to stdout (the cron log) when there is an alarm, no data, an upload, or with `-v`.

---

## Notes

- Plain FTP, like the other uploads: user and password cross the network unencrypted.
- The CSV is the source for the graph and the average, so deleting old CSVs only shortens the history.
- Messages are in Danish.
