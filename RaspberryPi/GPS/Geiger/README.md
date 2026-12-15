# Geiger

Radiation monitoring on the Raspberry Pi `rpi-debs-gps` with a **GQ GMC-800** Geiger counter on USB. `geiger_monitor.py` runs from cron every minute: one reading, CSV log, HTML status page, FTP upload and alarm mails.

## How it works

- Every minute, read CPM from the counter over USB (GQ-RFC1201 protocol, 115200 baud, `pyserial`) and log it to a daily CSV in `~/Geiger/csv`.
- Build an HTML status page in `~/Geiger/html` and upload it to dragic.com by FTP:
  - **normal:** once an hour (`UPLOAD_NORMAL_MINUTES`)
  - **alarm:** every minute (`UPLOAD_ALARM_MINUTES`)
- **Alarm** when any of these holds, with a mail at the start and at the end of an alarm:
  1. dose above `ALARM_USV` µSv/h (default 0.30; Danish background is about 0.08–0.15)
  2. CPM above `ALARM_FACTOR` × the 24-hour average (default 2)
  3. no valid reading for `NODATA_MINUTES` minutes (default 5)

  Rules 1 and 2 must hold for `ALARM_CONSECUTIVE` readings in a row (default 2), and the alarm ends after `CLEAR_READINGS` normal readings in a row (default 10).

## Contents

| File | Doc | What |
| --- | --- | --- |
| `geiger_monitor.py` | [geiger_monitor.md](geiger_monitor.md) | The job: reads the counter, logs, writes `index.html`, uploads and mails. Run from cron every minute. |
| `gmcmap_upload.py` | [gmcmap_upload.md](gmcmap_upload.md) | Sends the newest reading (CPM, 1-hour average, µSv/h) to the public map www.gmcmap.com every 5 minutes. Runs as `gmcmap-upload.service`; reads the CSV and never touches the counter. |
| `gmcmap-upload.service` | [gmcmap_upload.md](gmcmap_upload.md) | systemd unit for `gmcmap_upload.py` (user `admina`, restarts on failure). |
| `setup-geiger.sh` | [setup-geiger.md](setup-geiger.md) | Creates the data, config and log folders and copies the templates. Safe to run again; never overwrites. |
| `geiger.conf.example` | – | Template for `~/.config/geiger/geiger.conf`: device, thresholds, upload intervals, mail recipient. |
| `ftp-upload.conf.example` | – | Template for the FTP access file `~/.config/ftp-upload/geiger.conf` (account `geiger@dragic.com`). |
| `gmcmap.conf.example` | – | Template for `~/.config/geiger/gmcmap.conf`: gmcmap.com account id (AID) and counter id (GID). |
| `msmtprc.example` | – | Template for `~/.msmtprc` (Gmail SMTP with app password) used for alarm mails. |

## Layout on the Pi

| What | Where |
| --- | --- |
| Code (this folder) | `/home/admina/git/Devices/RaspberryPi/GPS/Geiger/` |
| Data: daily CSV, HTML page | `/home/admina/Geiger/csv/`, `/home/admina/Geiger/html/` |
| Settings (not in Git: contains the mail address) | `/home/admina/.config/geiger/geiger.conf`, mode 600 |
| gmcmap.com ids (not in Git) | `/home/admina/.config/geiger/gmcmap.conf`, mode 600 |
| FTP access (not in Git) | `/home/admina/.config/ftp-upload/geiger.conf`, mode 600 |
| Alarm state | `/home/admina/Geiger/state.json` |
| Logs | `/var/log/geiger/geiger.log` (folder owned by `admina`); gmcmap upload: `journalctl -u gmcmap-upload` |

## Crontab (admina)

```cron
* * * * * /usr/bin/python3 /home/admina/git/Devices/RaspberryPi/GPS/Geiger/geiger_monitor.py >> /var/log/geiger/geiger.log 2>&1
```

## Hardware

| Device | USB ID | Stable name |
| --- | --- | --- |
| GQ GMC-800, firmware `Re1.18` | CH340 `1a86:7523` | `/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0` |
| GPS receiver (for comparison) | Prolific `067b:23a3` | `/dev/serial/by-id/usb-Prolific_Technology_Inc._USB-Serial_Controller_AGARh10CD20-if00-port0` |

Use the `by-id` names: `ttyUSB0`/`ttyUSB1` can swap at boot.

## Notes

- `gpsd` is configured with `DEVICES="/dev/ttyUSB0"` and `USBAUTO="true"`. It did not grab the counter when it was plugged in, but before the job goes live `gpsd` should use the Prolific `by-id` name and `USBAUTO` should be off, so it can never open the CH340.
- `CPM_TO_USV` (default 0.01) matches the GMC-800 display (16 CPM = 0.16 µSv/h, checked 2026-12-08).
- Alarm mails are sent with `msmtp` through Gmail (app password). Setup: `sudo apt install msmtp`, then `cp msmtprc.example ~/.msmtprc`, `chmod 600 ~/.msmtprc`, fill in `from`, `user` and `password`, and set `MAIL_TO` in `~/.config/geiger/geiger.conf`. msmtp logs to `/var/log/geiger/msmtp.log` (rotated by `../logrotate-gps`). `~/.msmtprc` holds the password and must never go into Git.
