# DNS Report Upload - FTP-Upload-Web.sh

Uploads the DNS health page `/home/admina/DNSSEC/index.html` to the FTP account on dragic.com and checks the server's reply codes. All output goes to `/var/log/DNSSEC_ftp_upload.log`.

---

## Usage

```console
bash ~/git/Devices/RaspberryPi/Admin/DNSSEC/FTP-Upload-Web.sh
```

Run from cron right after `Dns_Sundhedstjek_html.sh` (see [Overview.md](Overview.md)).

Prerequisites:

- The `ftp` client
- `~/.config/ftp-upload/dnssec.conf` with `FTP_HOST`, `FTP_USER` and `FTP_PASS` (copy `ftp-upload.conf.example`, mode 600)
- Write access to `/var/log/DNSSEC_ftp_upload.log`

### Configuration (top of script)

| Variable | Default | Meaning |
| --- | --- | --- |
| `WORKDIR`, `LOCALPATH` | `/home/admina/DNSSEC` | Folder with `index.html` |
| `CONFIG` | `$FTP_CONFIG`, else `~/.config/ftp-upload/dnssec.conf` | Access file |
| `LOGFILE` | `/var/log/DNSSEC_ftp_upload.log` | All output is appended here |

---

## What the Script Does

### Step 1 – Prepare

Changes to `WORKDIR` (exit 1 if that fails) and redirects all output to `LOGFILE`, starting with a timestamped `start` line.

### Step 2 – Load access

Exits 1 if the access file cannot be read, warns if its mode is not 600, sources it and exits if any of the three variables is empty.

### Step 3 – Upload

Exits 1 if `index.html` is missing. Otherwise runs `ftp -i -n -v`, logs in with `user`, switches to binary and uploads `index.html`.

### Step 4 – Check

Writes the FTP dialogue to the log. If any reply starts with a 4xx or 5xx code, exits 1; otherwise logs `=== OK ===`.

---

## Notes

- Plain FTP: user and password cross the network unencrypted.
- Version 1.1 moved the access data out of the script into the config file.
- Messages are in Danish.
