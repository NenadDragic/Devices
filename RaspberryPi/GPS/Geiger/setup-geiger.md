# Geiger Setup - setup-geiger.sh

Prepares the Raspberry Pi `gps` for the Geiger job: creates the data, config and log folders, copies the configuration templates into place and checks the prerequisites. It can be run any number of times; existing files are never overwritten.

---

## Usage

```console
bash ~/git/Devices/RaspberryPi/GPS/Geiger/setup-geiger.sh
```

Run as `admina` (not with sudo). It asks for the sudo password once, only if `/var/log/geiger` does not exist yet.

### What it creates

| Path | Mode | Content |
| --- | --- | --- |
| `~/Geiger/csv`, `~/Geiger/html` | default | Data folders |
| `~/.config/geiger/` | 700 | Settings folder |
| `~/.config/geiger/geiger.conf` | 600 | Copy of `geiger.conf.example` |
| `~/.config/ftp-upload/` | 700 | FTP access folder (already used by `gps.conf`) |
| `~/.config/ftp-upload/geiger.conf` | 600 | Copy of `ftp-upload.conf.example` |
| `/var/log/geiger/` | 755, owner `admina` | Log folder (created with `sudo install -d`) |

---

## What the Script Does

### Step 1 – Folders

Creates each folder that is missing and reports `OPRETTET`; existing folders are reported `OK`. Sets mode 700 on the two config folders.

### Step 2 – Configuration

Copies each template only if the target does not exist (`umask 077`, then mode 600). An existing file is left alone, but its mode is corrected to 600 if needed. Prints a `HUSK` line if `MAIL_TO` or `FTP_PASS` still holds the placeholder.

### Step 3 – Prerequisites

Checks, without changing anything:

- `python3-serial` (pyserial) can be imported
- the user is in the `dialout` group (needed to open the counter)
- the device in `GEIGER_DEVICE` (read from the settings file) exists
- `msmtp` is installed (only needed for alarm mails)

### Step 4 – Summary

Ends with `Færdig: alt er på plads.` or a pointer to the `HUSK` lines.

---

## Notes

- Never prints passwords; it only checks whether the placeholder is still there.
- Messages are in Danish.
