# Flight

Scripts and service units on the Raspberry Pi 4 `rpi-debs-fr24` (Raspberry Pi OS Lite 64-bit, Debian 13 trixie, user `pi`; reinstalled December 2026, before that `flightradar24` on Raspbian 10). The Pi decodes ADS-B with `readsb` and feeds FlightRadar24 with `fr24feed`. The files here turn the feeder's live data into two web pages and upload them to dragic.com.

## Contents

| File | Doc | What |
| --- | --- | --- |
| `Data_Output.py` | [Data_Output.md](Data_Output.md) | Reads `flights.json` and `monitor.json` from the local feeder and writes `fr24_dashboard.html` and `fr24_map.html`. |
| `FR24.service`, `FR24.timer` | – | Runs `Data_Output.py` every 2 minutes (and 2 minutes after boot). |
| `FTP-Data.sh` | [FTP-Data.md](FTP-Data.md) | Uploads the two HTML files to dragic.com. Runs from cron every 2 minutes. |
| `logrotate-fr24` | – | logrotate rule for `cronlog.log` (weekly, 4 weeks kept), installed as `/etc/logrotate.d/fr24-output`. |
| `ftp-upload.conf.example` | – | Template for the FTP access file `~/.config/ftp-upload/fr24.conf`. |

## Layout on the Pi

| What | Where |
| --- | --- |
| Code (this folder) | `/home/pi/git/Devices/RaspberryPi/Flight/` |
| Generated HTML (`WorkingDirectory` of the service) | `/home/pi/Scripts/FR24-Output/` |
| FTP access (not in Git) | `/home/pi/.config/ftp-upload/fr24.conf`, mode 600 |

## Receiver stack

| Part | What | Notes |
| --- | --- | --- |
| Dongle | RTL2832U / R820T (`0bda:2838`) | The kernel DVB-T drivers are blacklisted in `/etc/modprobe.d/blacklist-rtl-sdr.conf`. |
| Decoder | `readsb`, built with RTL-SDR support by [wiedehopf's installer](https://github.com/wiedehopf/adsb-scripts) | Debian's own `readsb` package has no RTL-SDR support, and `dump1090-mutability` is not in trixie. Location set with `sudo readsb-set-location 56.0784 12.4456`. Beast output on port 30005. |
| Feeder | `fr24feed` from FlightRadar24's apt repo | Installed by hand (key, `/etc/apt/sources.list.d/fr24feed.list`, `apt install fr24feed`), not with FR24's `install.sh`, which stops on trixie and starts the sign-up wizard. `/etc/fr24feed.ini` keeps the old `fr24key` (radar T-ESTA36) with `receiver="beast-tcp"`, `host="127.0.0.1:30005"` and `bs`, `raw`, `mlat` set to `"no"`. The key is not in Git. |
| Map | `tar1090` + `lighttpd` | Local live map at `http://10.0.0.6/tar1090`. |
| Watchdog | systemd | `/etc/systemd/system.conf.d/watchdog.conf`: `RuntimeWatchdogSec=15s`, `RebootWatchdogSec=2min`. |

Extra packages for the scripts here: `python3-folium` (map page) and `ftp` (upload). `pi` has passwordless sudo (`/etc/sudoers.d/010_pi-nopasswd`) for Ansible, and the journal is persistent (`/etc/systemd/journald.conf.d/persistent.conf`).

## Setup

```console
sudo apt install -y git python3-folium ftp
git clone https://github.com/NenadDragic/Devices ~/git/Devices
mkdir -p ~/Scripts/FR24-Output ~/.config/ftp-upload
cp ~/git/Devices/RaspberryPi/Flight/ftp-upload.conf.example ~/.config/ftp-upload/fr24.conf
chmod 600 ~/.config/ftp-upload/fr24.conf        # then fill in user and password
sudo cp ~/git/Devices/RaspberryPi/Flight/FR24.service ~/git/Devices/RaspberryPi/Flight/FR24.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now FR24.timer
sudo install -m 644 ~/git/Devices/RaspberryPi/Flight/logrotate-fr24 /etc/logrotate.d/fr24-output
sudo cp ~/git/Devices/RaspberryPi/shared/net-watchdog.service ~/git/Devices/RaspberryPi/shared/net-watchdog.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now net-watchdog.timer
```

Crontab of `pi`:

```cron
*/2 * * * * sh /home/pi/git/Devices/RaspberryPi/Flight/FTP-Data.sh >> /home/pi/Scripts/FR24-Output/cronlog.log 2>&1
```

## Notes

- `cronlog.log` gets about 1 MB a day, because `ftp -v` logs every transfer every 2 minutes. `logrotate-fr24` rotates it weekly and keeps 4 compressed weeks. Before that it had grown to 202 MB (December 2026).
- Own FTP account `fr24@dragic.com` (since 2026-12-08), home directory `dragic.com/FR24`, so it can only write there. The pages are at https://dragic.com/FR24/fr24_dashboard.html. Until then FR24 shared `gps@dragic.com` (web root) with the GPS Pi.
- The Pi is on WiFi only. [net-watchdog](../shared/net-watchdog.md) (since 2026-12-09) pings the gateway every 5 minutes and reconnects, restarts NetworkManager or finally reboots if the network stays gone. Before that, an outage on 2026-12-09 lasted 4 hours, because NetworkManager gave up after an hour of rejected connections.
- `.gitignore` keeps generated HTML and logs out of Git if the script is ever run inside this folder.
