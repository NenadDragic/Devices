# Loppe.sh

> **Paused since 2026-12-08.** The four Loppe cron lines on `admin` are commented out (see [../README.md](../README.md)), and the NAS does not fetch the data (both DSM tasks disabled, `Hent - Loppe.sh` not set up). To resume: remove the `# ` from the four lines in `crontab -e` on `admin`, and set up `NAS/Synology/Hent - Loppe.sh` as a DSM task (ElBosso) instead of the old "Loppe Status" and "Copy Loppe Files To Nas".

Runs [`main.py`](main.md) (from the same folder as the script) to download the product list for one Børneloppen stand, then renames `/home/admina/Loppe/output.csv` to a timestamped file and gives all CSV files in that folder back to `admina`.

---

## Usage

```console
bash ~/git/Devices/RaspberryPi/Admin/Loppe/Loppe.sh
```

Prerequisites:

- `bash` (the dependency check uses `BASH_SOURCE` and `source`; it fails under `sh`)
- `sudo` and `python3` with the `requests` module (`sudo apt install python3-requests`)
- The shared `lib/require_tools.sh`, found by walking up from the script's folder (on `admin`: `~/git/lib`)
- `admina` must be allowed to run `sudo` from cron without a password

Crontab of `admina`:

```cron
1 9-19 * * 1-5 /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/Loppe/Loppe.sh >> /var/log/Loppe_day_job.log 2>&1
1 9-17 * * 6,0 /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/Loppe/Loppe.sh >> /var/log/Loppe_week_job.log 2>&1
5 9-19 * * * cd /home/admina/Loppe && /usr/bin/python3 /home/admina/git/Devices/RaspberryPi/Admin/Loppe/status.py > status.txt 2>&1
7 9-19 * * * /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/Loppe/DatoSortFiles.sh >> /var/log/DatoSortFiles.log 2>&1
```

---

## What the Script Does

### Step 1 – Dependency check

Walks up from the script's folder until it finds `lib/require_tools.sh`, sources it and requires `sudo` and `python3`. Exits 1 if the library is not found.

### Step 2 – Run the scraper

Runs `sudo python3 <script folder>/main.py`, which writes `/home/admina/Loppe/output.csv`.

### Step 3 – Rename the output

If `/home/admina/Loppe/output.csv` exists, it is moved to `/home/admina/Loppe/YYYY-MM-DD_HH-MM-SS.csv`; otherwise "output.csv does not exist." is printed.

### Step 4 – Fix ownership

`sudo chown admina:admina /home/admina/Loppe/*.csv` (the scraper ran as root).

---

## Notes

- Code and data are separate: the scripts live in Git, the CSV files stay in `/home/admina/Loppe`.
- The data path `/home/admina/Loppe` is hardcoded here and in `main.py` and `status.py`.
- The timestamp in the echo is taken a moment after the `mv`, so it can differ by a second from the real file name.
- Output messages are in English.
