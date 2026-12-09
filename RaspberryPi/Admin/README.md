# Admin

Scripts and source for services running on the Raspberry Pi `rpi-debs-admin` (Debian 13 trixie, user `admina`).

## Projects

| Folder | What |
| --- | --- |
| [DNSSEC](DNSSEC/) | Daily DNS health check (DNSSEC, DMARC, CAA, SPF) of dragic.com and related domains, published as an HTML page. See [DNSSEC/Overview.md](DNSSEC/Overview.md). |
| [ElOVerblik](ElOVerblik/) | Fetches electricity consumption from Eloverblik (Energinet DataHub) and estimates the meter reading. See [ElOVerblik/Overview.md](ElOVerblik/Overview.md). |
| [JaTak](JaTak/) | Checks DetFisk's JaTak page every 5 minutes and mails when a new offer appears. No web page. See [JaTak/jatak_watch.md](JaTak/jatak_watch.md). |
| [Loppe](Loppe/) | **Paused since 2026-12-08** (cron lines commented out). Scrapes one Børneloppen stand several times a day and sums up its prices. See [Loppe/Loppe.md](Loppe/Loppe.md). |
| [Power](Power/) | Scrapers that track outlet and clearance products on Power.dk; every two hours a page with current and new products is uploaded to dragic.com. See [Power/Overview.md](Power/Overview.md). |
| [Router](Router/) | Pulls dash-cam photos and videos, status files and a weekly backup from the GL.iNet travel router to the NAS and a USB disk. See [Router/Overview.md](Router/Overview.md). |
| [Web-Stat](Web-Stat/) | Uploads the GoAccess reports to dragic.com. See [Web-Stat/Overview.md](Web-Stat/Overview.md). |
| [Weblog-analyse](Weblog-analyse/) | Builds GoAccess web-traffic reports from cPanel access logs for dragic.com: fetch over FTPS, build reports per domain/month/day, keep an unoverwritable archive, and clean up on a schedule. See [Weblog-analyse/Overview.md](Weblog-analyse/Overview.md) for the script index, or [Weblog-analyse/README.md](Weblog-analyse/README.md) for the full setup guide. |

## Layout on the Pi

| What | Where |
| --- | --- |
| Code (this folder) | `/home/admina/git/Devices/RaspberryPi/Admin/` |
| Shared `lib/require_tools.sh` | `/home/admina/git/lib/` (clone of the `lib` repo; found by the scripts by walking up from their folder) |
| Data | `~/DNSSEC`, `~/eloverblik`, `~/JaTak`, `~/Loppe`, `~/Power`, `~/Web-Stat`, `~/weblogs` |
| Access data (not in Git) | `~/.config/ftp-upload/dnssec.conf`, `~/.config/ftp-upload/stat.conf`, `~/.config/ftp-upload/power.conf`, `~/.config/logfetch/config`, `~/.eloverblik_token`, `~/.config/jatak/jatak.conf`, `~/.msmtprc`, all mode 600 |

## Crontab (admina)

```cron
# Router (dash-cam) - see Router/Overview.md
*/2 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-NAS-Pictures.sh >> /var/log/Router-NAS-Pictures_job.log 2>&1
*/2 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-USB-Pictures.sh >> /var/log/Router-USB-Pictures_job.log 2>&1
*/5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-NAS-Movie-RO.sh >> /var/log/Router-NAS-Movie-RO_job.log 2>&1
*/5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-USB-Movie-RO.sh >> /var/log/Router-USB-Movie-RO_job.log 2>&1
0 11 * * 7 /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Backup_Router.sh >> /var/log/Backup_Router_job.log 2>&1
5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-File-Count-SD.sh >> /var/log/Router-File-Count-SD_job.log 2>&1
5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-File-Count-DashCam.sh >> /var/log/Router-File-Count-DashCam_job.log 2>&1
5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-File-Delete.sh >> /var/log/Router-File-Delete_job.log 2>&1

# JaTak - see JaTak/jatak_watch.md
*/5 * * * * /usr/bin/python3 /home/admina/git/Devices/RaspberryPi/Admin/JaTak/jatak_watch.py >> $HOME/JaTak/jatak.log 2>&1

# Loppe - see Loppe/Loppe.md (Loppe.sh needs bash) - PAUSED, lines commented out
# 1 9-19 * * 1-5 /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/Loppe/Loppe.sh >> /var/log/Loppe_day_job.log 2>&1
# 1 9-17 * * 6,0 /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/Loppe/Loppe.sh >> /var/log/Loppe_week_job.log 2>&1
# 5 9-19 * * * cd /home/admina/Loppe && /usr/bin/python3 /home/admina/git/Devices/RaspberryPi/Admin/Loppe/status.py > status.txt 2>&1
# 7 9-19 * * * /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/Loppe/DatoSortFiles.sh >> /var/log/DatoSortFiles.log 2>&1

# DNSSEC - see DNSSEC/Overview.md
00 02 * * * cd /home/admina/DNSSEC && /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/DNSSEC/Dns_Sundhedstjek.sh > "Sundhedscheck-$(date +\%F).txt" 2>&1
05 02 * * * cd /home/admina/DNSSEC && OUTFILE=/home/admina/DNSSEC/index.html /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/DNSSEC/Dns_Sundhedstjek_html.sh "Sundhedscheck-$(date +\%F).txt" >> /var/log/DNSSEC_html_job.log 2>&1 && { date; /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/DNSSEC/FTP-Upload-Web.sh; } >> /var/log/DNSSEC_ftp_upload.log 2>&1
10 02 * * * cd /home/admina/DNSSEC && mv "Sundhedscheck-$(date +\%F).txt" Old/ >> /var/log/DNSSEC_move_job.log 2>&1

# Weblog-analyse - see Weblog-analyse/Overview.md (/usr/local/bin for goaccess)
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
15 1 * * * ( /home/admina/git/Devices/RaspberryPi/Admin/Weblog-analyse/sync-logs.sh --days 60; rsync -a --backup --backup-dir="$HOME/weblogs/attic/$(date +\%F)" $HOME/weblogs/raw/ $HOME/weblogs/archive/ ) >> $HOME/weblogs/sync.log 2>&1
30 4 1 * * /home/admina/git/Devices/RaspberryPi/Admin/Weblog-analyse/cleanup-data.sh --yes >> $HOME/weblogs/cleanup.log 2>&1
0 9 * * 1 /home/admina/git/Devices/RaspberryPi/Admin/Weblog-analyse/goaccess-build.sh --check >> $HOME/weblogs/goaccess.log 2>&1

# Web-Stat - see Web-Stat/Overview.md
MAILTO=""
45 1 * * * { date '+\%F \%T start'; /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/Web-Stat/FTP-Upload-Web.sh; echo "exit $?"; } >> /var/log/webstat/cron.log 2>&1

# Power - see Power/power_report.md
0 */2 * * * /usr/bin/python3 /home/admina/git/Devices/RaspberryPi/Admin/Power/power_report.py >> /var/log/power/power.log 2>&1

# ElOVerblik - see ElOVerblik/Overview.md
05 * * * * /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/ElOVerblik/eloverblik.sh >> /var/log/eloverblik/cron.log 2>&1
```

## Notes

- The cron logs in `/var/log` (`*_job.log`, DNSSEC, DatoSortFiles, dns-tjek, `webstat/`, `power/`, `eloverblik/`) are rotated by `logrotate-admin` (weekly or at 10 MB, 4 kept), installed with `sudo install -m 644 ~/git/Devices/RaspberryPi/Admin/logrotate-admin /etc/logrotate.d/admin-jobs`.
- Code and data are kept apart: the scripts run from the Git clone and write to the data folders in the home directory, so `git pull` never touches data.
- The Weblog-analyse scripts and `Loppe.sh` need `~/git/lib`; without it they stop with "Kunne ikke finde lib/require_tools.sh".
- Power runs every two hours through `power_report.py`; `Outlet.py` and `Restsalg.py` can still be run by hand.
