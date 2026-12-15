# gmcmap_upload.py

Sends the Geiger readings from the GPS Pi to GQ's public radiation map [www.gmcmap.com](http://www.gmcmap.com) every 5 minutes. Runs as the systemd service `gmcmap-upload.service` as user `admina`.

## Why it reads the CSV and not the counter

`geiger_monitor.py` (cron, every minute) is the only program that talks to the GMC-800 over USB. Two programs sending `<GETCPM>>` to the same serial port at the same time get each other's answers and report wrong values. `gmcmap_upload.py` therefore reads the newest row from `~/Geiger/csv/Geiger_<date>.csv` instead, so dragic.com/Geiger and gmcmap.com always show the same reading.

The serial port is also not `/dev/ttyUSB0`: the numbers swap between reboots (the GPS receiver is also a USB serial device). `geiger_monitor.py` uses the stable name `/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0` at 115200 baud.

## What is sent

`http://www.gmcmap.com/log2.asp?AID=<account>&GID=<counter>&CPM=<cpm>&ACPM=<avg>&uSV=<µSv/h>`

| Field | Value |
| --- | --- |
| `CPM` | The newest valid reading |
| `ACPM` | Average of the valid readings in the last `GMCMAP_AVG_MINUTES` (60) minutes, one decimal |
| `uSV` | The newest reading in µSv/h, with the same factor as dragic.com (`CPM_TO_USV` in `geiger.conf`) |

gmcmap.com answers `OK.ERR0.` on success. Any other answer (for example a wrong AID/GID) is logged as `AFVIST`.

Nothing is sent when there is no new reading, or when the newest one is older than `GMCMAP_MAX_AGE_MIN` (5) minutes. If the counter or the cron job stops, the map shows the counter as offline instead of repeating an old value. Rows without a reading (`ingen data`) are skipped. A failed request is retried on the next minute.

The loop wakes 20 seconds past every 5th minute (10:05:20, 10:10:20 ...), after the cron job (`hh:mm:00`) has written its row. gmcmap.com stores at most one reading per 5 minutes: more frequent uploads are answered `OK.ERR0` but not stored (seen 2026-12-15 with 1-minute uploads), so v1.1 sends every 300 seconds by default.

## Setup on the GPS Pi

```bash
# 1. Account ids (AID = User Account ID, GID = Geiger Counter ID, both on gmcmap.com under "My Geiger Counters")
cp ~/git/Devices/RaspberryPi/GPS/Geiger/gmcmap.conf.example ~/.config/geiger/gmcmap.conf
chmod 600 ~/.config/geiger/gmcmap.conf
nano ~/.config/geiger/gmcmap.conf

# 2. Test: show the URL (ids masked), then send one reading
python3 ~/git/Devices/RaspberryPi/GPS/Geiger/gmcmap_upload.py --dry-run
python3 ~/git/Devices/RaspberryPi/GPS/Geiger/gmcmap_upload.py --once

# 3. Install and start the service
sudo cp ~/git/Devices/RaspberryPi/GPS/Geiger/gmcmap-upload.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now gmcmap-upload
journalctl -u gmcmap-upload -f
```

The service only logs its start, errors and refused uploads. To log every upload, add `-v` to `ExecStart` in the unit.

## Configuration

`~/.config/geiger/gmcmap.conf` (`KEY=VALUE`, see `gmcmap.conf.example`):

| Key | Default | Meaning |
| --- | --- | --- |
| `GMCMAP_AID` | – (required) | gmcmap.com User Account ID, digits only |
| `GMCMAP_GID` | – (required) | gmcmap.com Geiger Counter ID, digits only |
| `GMCMAP_URL` | `http://www.gmcmap.com/log2.asp` | Upload address |
| `GMCMAP_INTERVAL` | `300` | Seconds between uploads; a multiple of 60 aligns to the clock |
| `GMCMAP_MAX_AGE_MIN` | `5` | Older readings are not sent |
| `GMCMAP_AVG_MINUTES` | `60` | Window for `ACPM` |

The data folder is read from `GEIGER_DATA_DIR` in `~/.config/geiger/geiger.conf` (default `~/Geiger`).

## Notes

- AID and GID are not passwords, but they identify the account and let anyone post readings in its name. Keep them out of git (this repo is public) and out of logs: `--dry-run` masks them.
- gmcmap.com only offers plain `http`.
- Standard library only; no extra packages.
