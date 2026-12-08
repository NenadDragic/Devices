# GPS

Scripts and service unit on the Raspberry Pi `rpi-debs-gps` (Raspberry Pi OS based on Debian 12, user `admina`). A GPS receiver read through `gpsd` is compared with a fixed reference position to spot GPS spoofing and jamming over North Zealand. The result is an HTML status report that is uploaded to dragic.com.

## Contents

| File | Doc | What |
| --- | --- | --- |
| `gps_logging_html.py` | [gps_logging_html.md](gps_logging_html.md) | Runs as `GPS.service`. Logs positions to a daily CSV and writes `GPS_Status_Rapport.html` (hourly, on events and at start). |
| `GPS.service` | – | systemd unit for `gps_logging_html.py`. |
| `FTP-Data.sh` | [FTP-Data.md](FTP-Data.md) | Uploads `GPS_Status_Rapport.html` to dragic.com. Runs from cron every 2 minutes. |
| `gps_read.py` | – | Manual test: prints latitude/longitude from `gpsd` once a second until Ctrl+C. |
| `ftp-upload.conf.example` | – | Template for the FTP access file `~/.config/ftp-upload/gps.conf`. |
| `gps.conf.example` | – | Template for `~/.config/gps/gps.conf`: recipient and limits for alarm mails (spoofing, jamming, crash). |
| `logrotate-gps` | – | logrotate rule for `/var/log/FTP-Data_job.log` and `/var/log/geiger/*.log` (weekly or at 10 MB, 4 kept), installed as `/etc/logrotate.d/gps-jobs`. |
| [`Geiger/`](Geiger/) | [Geiger/README.md](Geiger/README.md) | Radiation monitoring with a GQ GMC-800 on USB: `geiger_monitor.py` (cron every minute), setup script and config templates. |
| `NotInUse/gps_logging.py` | – | Earlier version that wrote a Markdown report instead of HTML and logged to CSV every second. |

## Layout on the Pi

| What | Where |
| --- | --- |
| Code (this folder) | `/home/admina/git/Devices/RaspberryPi/GPS/` |
| Data: daily CSV, HTML report | `/home/admina/GPS/logs/csv/`, `/home/admina/GPS/logs/html/` |
| Crash log | `/home/admina/GPS/crash_log.txt` |
| FTP access (not in Git) | `/home/admina/.config/ftp-upload/gps.conf`, mode 600 |

The data folder is set once, in `DATA_DIR` at the top of `gps_logging_html.py` (and `OUTDIR` in `FTP-Data.sh`), so the data stays in `~/GPS` while the code lives in Git. Until December 2026 the data folder was `~/gps_monitor`.

## Setup

```console
sudo apt install gpsd python3-gps
git clone https://github.com/NenadDragic/Devices ~/git/Devices
mkdir -p ~/.config/ftp-upload
cp ~/git/Devices/RaspberryPi/GPS/ftp-upload.conf.example ~/.config/ftp-upload/gps.conf
chmod 600 ~/.config/ftp-upload/gps.conf        # then fill in user and password
mkdir -p ~/.config/gps
cp ~/git/Devices/RaspberryPi/GPS/gps.conf.example ~/.config/gps/gps.conf
chmod 600 ~/.config/gps/gps.conf                # then set MAIL_TO
sudo cp ~/git/Devices/RaspberryPi/GPS/GPS.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now GPS.service
sudo install -m 644 ~/git/Devices/RaspberryPi/GPS/logrotate-gps /etc/logrotate.d/gps-jobs
```

Crontab of `admina`:

```cron
*/2 * * * * sh /home/admina/git/Devices/RaspberryPi/GPS/FTP-Data.sh >> /var/log/FTP-Data_job.log 2>&1
```

## Notes

- `gpsd` is pinned to the receiver by its stable name, so it never grabs the Geiger counter (CH340, also a USB serial port): in `/etc/default/gpsd` `DEVICES="/dev/serial/by-id/usb-Prolific_Technology_Inc._USB-Serial_Controller_AGARh10CD20-if00-port0"` and `USBAUTO="false"`.
- The reference position (`DEFAULT_LAT`, `DEFAULT_LON`) is the home position. It is also shown in the published report.
- Own FTP account `gps@dragic.com`, home directory `dragic.com/gps` (since 2026-12-08). The report is at https://dragic.com/gps/GPS_Status_Rapport.html. FR24 has its own account `fr24@` since the same day.
- `GPS.service` has no `Restart=`: if the script stops with an exception, it writes `crash_log.txt` and the service stays stopped until the next boot or a manual restart.
