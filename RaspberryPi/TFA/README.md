# TFA

Files for the Raspberry Pi `rpi-debs-tfa` (Debian 13, user `admina`). The Pi reads a TFA KlimaLogg Pro station and its sensors with [weewx](https://weewx.com) and the KlimaLogg driver, and weewx draws temperature and humidity graphs. A cron job uploads the graphs to dragic.com.

## Contents

| File | Doc | What |
| --- | --- | --- |
| `upd_dragic_tfa.com.sh` | [upd_dragic_tfa.com.md](upd_dragic_tfa.com.md) | Uploads 8 graphs (temperature and humidity: day, week, month, year) to dragic.com. Runs from cron every 2 minutes. |
| `ftp-upload.conf.example` | – | Template for the FTP access file `~/.config/ftp-upload/tfa.conf`. |
| `weewx/weewx.conf` | – | Copy of `/etc/weewx/weewx.conf` (weewx 5.6). MySQL user and password replaced with `replace_me`; SQLite is used. |
| `weewx/bin/user/kl.py` | – | KlimaLogg driver 1.4.2 (GPLv3, Luc Heijst and Matthew Wall) with one local change: `sensor_text1 = "1. WC1"`. |
| `weewx/skins/kl/` | – | The `kl` skin with local changes to labels and graphs. |

## Layout on the Pi

| What | Where |
| --- | --- |
| Code (this folder) | `/home/admina/git/Devices/RaspberryPi/TFA/` |
| weewx configuration, driver, skin | `/etc/weewx/weewx.conf`, `/etc/weewx/bin/user/kl.py`, `/etc/weewx/skins/kl/` |
| Database | `/var/lib/weewx/` (`weewx-kl.sdb`) |
| Generated graphs | `/var/www/html/weewx/kl/` (served by apache2) |
| FTP access (not in Git) | `/home/admina/.config/ftp-upload/tfa.conf`, mode 600 |

## Setup

The upload script only needs the Git clone and the access file:

```console
git clone https://github.com/NenadDragic/Devices ~/git/Devices
mkdir -p ~/.config/ftp-upload
cp ~/git/Devices/RaspberryPi/TFA/ftp-upload.conf.example ~/.config/ftp-upload/tfa.conf
chmod 600 ~/.config/ftp-upload/tfa.conf        # then fill in user and password
```

Crontab of `admina`:

```cron
*/2 * * * * sh /home/admina/git/Devices/RaspberryPi/TFA/upd_dragic_tfa.com.sh >> /var/log/upd_dragic_tfa.com_job.log 2>&1
```

Reinstalling weewx from scratch (only needed for a new SD card):

1. Install weewx 5 from the weewx apt repository, and apache2.
2. Install the driver from <https://github.com/matthewwall/weewx-klimalogg> (`weectl extension install`), as described in its `readme.txt`.
3. Copy `weewx/bin/user/kl.py` to `/etc/weewx/bin/user/`, `weewx/skins/kl/` to `/etc/weewx/skins/kl/` and compare `weewx/weewx.conf` with `/etc/weewx/weewx.conf`.
4. `sudo systemctl restart weewx`.

## Notes

- The Pi is on WiFi only. [net-watchdog](../shared/net-watchdog.md) (since 2026-12-09) pings the gateway every 5 minutes and reconnects, restarts NetworkManager or finally reboots if the network stays gone.
- The weewx files in this folder are copies for reinstalling and comparing. weewx reads its own files in `/etc/weewx`; a change here does nothing until it is copied there.
- `weewx.conf` contains the station position. The same position is shown in the public GPS report.
