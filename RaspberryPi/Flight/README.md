# Flight

Scripts and service units on the Raspberry Pi `flightradar24` (Raspbian 10, user `pi`). The Pi runs the FlightRadar24 feeder (`fr24feed`, installed and updated by its own package and cron jobs). The files here turn the feeder's live data into two web pages and upload them to dragic.com.

## Contents

| File | Doc | What |
| --- | --- | --- |
| `Data_Output.py` | [Data_Output.md](Data_Output.md) | Reads `flights.json` and `monitor.json` from the local feeder and writes `fr24_dashboard.html` and `fr24_map.html`. |
| `FR24.service`, `FR24.timer` | – | Runs `Data_Output.py` every 2 minutes (and 2 minutes after boot). |
| `FTP-Data.sh` | [FTP-Data.md](FTP-Data.md) | Uploads the two HTML files to dragic.com. Runs from cron every 2 minutes. |
| `logrotate-fr24` | – | logrotate rule for `cronlog.log` (weekly, 4 weeks kept), installed as `/etc/logrotate.d/fr24-output`. |
| `ftp-upload.conf.example` | – | Template for the FTP access file `~/.config/ftp-upload/gps.conf`. |

## Layout on the Pi

| What | Where |
| --- | --- |
| Code (this folder) | `/home/pi/git/Devices/RaspberryPi/Flight/` |
| Generated HTML (`WorkingDirectory` of the service) | `/home/pi/Scripts/FR24-Output/` |
| FTP access (not in Git) | `/home/pi/.config/ftp-upload/gps.conf`, mode 600 |

## Setup

```console
git clone https://github.com/NenadDragic/Devices ~/git/Devices
mkdir -p ~/Scripts/FR24-Output ~/.config/ftp-upload
cp ~/git/Devices/RaspberryPi/Flight/ftp-upload.conf.example ~/.config/ftp-upload/gps.conf
chmod 600 ~/.config/ftp-upload/gps.conf        # then fill in user and password
sudo cp ~/git/Devices/RaspberryPi/Flight/FR24.service ~/git/Devices/RaspberryPi/Flight/FR24.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now FR24.timer
sudo install -m 644 ~/git/Devices/RaspberryPi/Flight/logrotate-fr24 /etc/logrotate.d/fr24-output
```

Crontab of `pi`:

```cron
*/2 * * * * sh /home/pi/git/Devices/RaspberryPi/Flight/FTP-Data.sh >> /home/pi/Scripts/FR24-Output/cronlog.log 2>&1
```

## Notes

- `cronlog.log` gets about 1 MB a day, because `ftp -v` logs every transfer every 2 minutes. `logrotate-fr24` rotates it weekly and keeps 4 compressed weeks. Before that it had grown to 202 MB (December 2026).
- The FTP account `gps@dragic.com` is shared with the GPS Pi.
- `.gitignore` keeps generated HTML and logs out of Git if the script is ever run inside this folder.
