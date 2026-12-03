# Web-Stat Overview

Publishes the GoAccess web statistics from the Raspberry Pi `admin` to dragic.com. The reports themselves are built by [Weblog-analyse](../Weblog-analyse/Overview.md); this folder only uploads them. Each script has a matching `.md` file (same base name).

---

| Script | Doc | Summary |
| --- | --- | --- |
| `FTP-Upload-Web.sh` | [FTP-Upload-Web.md](FTP-Upload-Web.md) | Uploads every file in `/home/admina/Web-Stat/reports` to dragic.com and checks the FTP reply codes. |
| `ftp-upload.conf.example` | – | Template for the FTP access files `~/.config/ftp-upload/stat.conf` (and `logs.conf`). |
| `NotInUse/FTP-Load-Log.sh` | – | Older manual download of cPanel logs over FTPS with `lftp`, replaced by `Weblog-analyse/fetch-logs.sh`. Reads `~/.config/ftp-upload/logs.conf`. |

## Crontab (admina)

```cron
45 1 * * * { date '+\%F \%T start'; /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/Web-Stat/FTP-Upload-Web.sh; echo "exit $?"; } >> /var/log/webstat/cron.log 2>&1
```

---

## Notes

- `/var/log/webstat/` must exist and be writable by `admina`.
- `~/bin/FTP-Upload-Web.sh` on `admin` was only a symlink to `~/Web-Stat/FTP-Upload-Web.sh` and can be removed.
