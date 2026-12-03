# Web Statistics Upload - FTP-Upload-Web.sh

Uploads every file in `/home/admina/Web-Stat/reports` (top level only) to the FTP account on dragic.com and checks the server's reply codes. All output goes to `/var/log/webstat/ftp-upload.log`.

---

## Usage

```console
bash ~/git/Devices/RaspberryPi/Admin/Web-Stat/FTP-Upload-Web.sh
```

Run from cron at 01:45 (see [Overview.md](Overview.md)).

Prerequisites:

- The `ftp` client
- `~/.config/ftp-upload/stat.conf` with `FTP_HOST`, `FTP_USER` and `FTP_PASS` (copy `ftp-upload.conf.example`, mode 600)
- Write access to `/var/log/webstat/ftp-upload.log`

### Configuration (top of script)

| Variable | Default | Meaning |
| --- | --- | --- |
| `WORKDIR` | `/home/admina/Web-Stat` | Working folder |
| `LOCALPATH` | `/home/admina/Web-Stat/reports` | Folder whose files are uploaded |
| `CONFIG` | `$FTP_CONFIG`, else `~/.config/ftp-upload/stat.conf` | Access file |
| `LOGFILE` | `/var/log/webstat/ftp-upload.log` | All output is appended here |

---

## What the Script Does

### Step 1 – Prepare

Changes to `WORKDIR` (exit 1 if that fails) and redirects all output to `LOGFILE`, starting with a timestamped `start` line.

### Step 2 – Load access

Exits 1 if the access file cannot be read, warns if its mode is not 600, sources it and exits if any of the three variables is empty.

### Step 3 – Upload

Exits 1 if `LOCALPATH` is missing. Otherwise runs `ftp -i -n -v`, logs in with `user`, switches to binary and uploads all files with `mput *`.

### Step 4 – Check

Writes the FTP dialogue to the log. If any reply starts with a 4xx or 5xx code, exits 1; otherwise logs `=== OK ===`.

---

## Notes

- `mput *` does not descend into subfolders; only files directly in `reports/` are uploaded.
- Plain FTP: user and password cross the network unencrypted.
- Version 1.1 moved the access data out of the script into the config file.
- Messages are in Danish.
