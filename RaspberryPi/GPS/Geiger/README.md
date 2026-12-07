# Geiger

Radiation monitoring on the Raspberry Pi `gps` with a **GQ GMC-800** Geiger counter on USB. Work in progress: this folder so far holds the setup script and the configuration templates; the logging and upload job comes next.

## Plan

- Read CPM from the counter over USB (GQ-RFC1201 protocol, 115200 baud, `pyserial`) and log it to a daily CSV in `~/Geiger/csv`.
- Build an HTML status page in `~/Geiger/html` and upload it to dragic.com by FTP:
  - **normal:** once an hour (`UPLOAD_NORMAL_MINUTES`)
  - **alarm:** every minute (`UPLOAD_ALARM_MINUTES`)
- **Alarm** when any of these holds, with a mail at the start and at the end of an alarm:
  1. dose above `ALARM_USV` µSv/h (default 0.30; Danish background is about 0.08–0.15)
  2. CPM above `ALARM_FACTOR` × the 24-hour average (default 2)
  3. no valid reading for `NODATA_MINUTES` minutes (default 5)

## Contents

| File | Doc | What |
| --- | --- | --- |
| `setup-geiger.sh` | [setup-geiger.md](setup-geiger.md) | Creates the data, config and log folders and copies the templates. Safe to run again; never overwrites. |
| `geiger.conf.example` | – | Template for `~/.config/geiger/geiger.conf`: device, thresholds, upload intervals, mail recipient. |
| `ftp-upload.conf.example` | – | Template for the FTP access file `~/.config/ftp-upload/geiger.conf` (account `geiger@dragic.com`). |

## Layout on the Pi

| What | Where |
| --- | --- |
| Code (this folder) | `/home/admina/git/Devices/RaspberryPi/GPS/Geiger/` |
| Data: daily CSV, HTML page | `/home/admina/Geiger/csv/`, `/home/admina/Geiger/html/` |
| Settings (not in Git: contains the mail address) | `/home/admina/.config/geiger/geiger.conf`, mode 600 |
| FTP access (not in Git) | `/home/admina/.config/ftp-upload/geiger.conf`, mode 600 |
| Logs | `/var/log/geiger/` (owned by `admina`) |

## Hardware

| Device | USB ID | Stable name |
| --- | --- | --- |
| GQ GMC-800, firmware `Re1.18` | CH340 `1a86:7523` | `/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0` |
| GPS receiver (for comparison) | Prolific `067b:23a3` | `/dev/serial/by-id/usb-Prolific_Technology_Inc._USB-Serial_Controller_AGARh10CD20-if00-port0` |

Use the `by-id` names: `ttyUSB0`/`ttyUSB1` can swap at boot.

## Notes

- `gpsd` is configured with `DEVICES="/dev/ttyUSB0"` and `USBAUTO="true"`. It did not grab the counter when it was plugged in, but before the job goes live `gpsd` should use the Prolific `by-id` name and `USBAUTO` should be off, so it can never open the CH340.
- `CPM_TO_USV` (default 0.0065) must be checked against the counter's own µSv/h display.
- Alarm mails need mail on `gps` (for example `msmtp`), which is not set up yet.
