# GPS Report Upload - FTP-Data.sh

Uploads `GPS_Status_Rapport.html` from `/home/admina/gps_monitor/logs/html` to the root of the FTP account on dragic.com. Runs from cron every 2 minutes.

---

## Usage

```console
sh ~/git/Devices/RaspberryPi/GPS/FTP-Data.sh
```

Prerequisites:

- The `ftp` client
- `~/.config/ftp-upload/gps.conf` with `FTP_HOST`, `FTP_USER` and `FTP_PASS` (copy `ftp-upload.conf.example`, mode 600)

### Configuration (top of script)

| Variable | Default | Meaning |
| --- | --- | --- |
| `CONFIG` | `$FTP_CONFIG`, else `~/.config/ftp-upload/gps.conf` | Access file |
| `OUTDIR` | `/home/admina/gps_monitor/logs/html` | Folder with the report |
| `FILE` | `GPS_Status_Rapport.html` | File to upload |
| `REMOTEPATH` | `/` | Remote folder |

---

## What the Script Does

### Step 1 – Load access

Exits 1 if the access file cannot be read, warns if its mode is not 600, sources it and exits if any of the three variables is empty.

### Step 2 – Upload

Runs `ftp -i -n`, logs in with `quote USER`/`quote PASS`, switches to binary, and uploads the report with `mput`.

---

## Notes

- Always exits 0: `ftp` does not report failed logins or transfers in its exit code.
- Plain FTP: user and password cross the network unencrypted.
- POSIX `sh` (dash) compatible, because cron runs it with `sh`.
- Version 1.1 moved the access data out of the script into the config file.
