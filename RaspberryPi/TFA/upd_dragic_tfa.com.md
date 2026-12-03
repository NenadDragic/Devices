# TFA Graph Upload - upd_dragic_tfa.com.sh

Uploads the temperature and humidity graphs that weewx draws for the KlimaLogg station (day, week, month and year; 8 PNG files) from `/var/www/html/weewx/kl` to the root of the FTP account on dragic.com. Runs from cron every 2 minutes.

---

## Usage

```console
sh ~/git/Devices/RaspberryPi/TFA/upd_dragic_tfa.com.sh
```

Prerequisites:

- The `ftp` client
- weewx with the `kl` report writing to `/var/www/html/weewx/kl`
- `~/.config/ftp-upload/tfa.conf` with `FTP_HOST`, `FTP_USER` and `FTP_PASS` (copy `ftp-upload.conf.example`, mode 600)

### Configuration (top of script)

| Variable | Default | Meaning |
| --- | --- | --- |
| `CONFIG` | `$FTP_CONFIG`, else `~/.config/ftp-upload/tfa.conf` | Access file |
| `LOCALPATH` | `/var/www/html/weewx/kl` | Folder with the graphs |
| `FILE_day` … `FILE_year` | `daytemp.png dayhumidity.png`, … | Files per period |
| `REMOTEPATH_day` … `REMOTEPATH_year` | `/` | Remote folder per period |

---

## What the Script Does

### Step 1 – Load access

Exits 1 if the access file cannot be read, warns if its mode is not 600, sources it and exits if any of the three variables is empty.

### Step 2 – Upload

Runs `ftp -i -n`, logs in with `quote USER`/`quote PASS`, switches to binary and, for each period, changes to its remote folder and uploads its two graphs with `mput`.

---

## Notes

- Always exits 0: `ftp` does not report failed logins or transfers in its exit code.
- Plain FTP: user and password cross the network unencrypted.
- POSIX `sh` (dash) compatible, because cron runs it with `sh`.
- Version 1.1 moved the access data out of the script into the config file and removed old, commented-out `scp` lines.
