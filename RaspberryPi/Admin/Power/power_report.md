# Power Report - power_report.py

Runs both Power.dk scrapers ([Outlet.py](Outlet.md) and [Restsalg.py](Restsalg.md)), builds an HTML page with the current products and what is new, and uploads it to dragic.com by FTP. Meant to run from cron every two hours.

---

## Usage

```console
python3 ~/git/Devices/RaspberryPi/Admin/Power/power_report.py [--no-fetch] [--no-upload] [-v]
```

| Option | Meaning |
| --- | --- |
| `--no-fetch` | Do not contact power.dk; rebuild the page from the latest data |
| `--no-upload` | Do not upload |
| `-v`, `--verbose` | Also print the scrapers' own output |

Crontab of `admina`:

```cron
0 */2 * * * /usr/bin/python3 /home/admina/git/Devices/RaspberryPi/Admin/Power/power_report.py >> /var/log/power/power.log 2>&1
```

Prerequisites: `python3-requests`, `/var/log/power` writable by `admina`, and `~/.config/ftp-upload/power.conf` (copy `ftp-upload.conf.example`, mode 600) with `FTP_HOST`, `FTP_USER`, `FTP_PASS` and optionally `FTP_REMOTEPATH`.

### Files (all in `~/Power`)

| File | Written by | Content |
| --- | --- | --- |
| `power_<source>_varer.csv` | scraper's `save_to_csv` | History: every product of every run is appended |
| `power_<source>_set.json` | scraper's `save_seen_ids` | IDs seen before |
| `power_<source>_aktuel.json` | this script | Latest successful fetch |
| `power_first_seen.json` | this script | When each product was first seen |
| `html/index.html` | this script | The page that is uploaded |
| `html/power_<source>_aktuel.csv` | this script | Current products as CSV, uploaded with the page |

`<source>` is `outlet` or `restsalg`.

---

## What the Script Does

### Step 1 – Lock

Takes a lock on `~/Power/.lock`, so two runs never overlap.

### Step 2 – Fetch

Loads `Outlet.py` and `Restsalg.py` as modules and, for each, calls the scraper's own `fetch_all_products()`. If the scraper reports `FEJL` or finds no products, that source is skipped and the page keeps showing the previous list with a red note. Otherwise the products are appended to the history CSV, the seen IDs are updated (exactly as when the scraper runs by hand) and the list is saved as the current one. One source failing does not stop the other.

### Step 3 – First seen

Records the time a product ID is first seen, but only for products the scraper had not seen before. Products already in the seen-IDs file, and everything on the very first run of a source, get no time, so they are not shown as new.

### Step 4 – Page

Writes `html/index.html` with one section per source: count, products first seen within the last 24 hours (green, marked **NY**), and all products in a folded list sorted by category, saving and price, with links to power.dk. Also writes the current lists as CSV.

### Step 5 – Upload

Uploads the page and the two CSV files with `ftplib` to `FTP_REMOTEPATH`. A missing or unfilled access file is logged and skipped.

### Step 6 – Exit code

`0` if both sources were fetched, `1` if one failed.

---

## Notes

- The scrapers can still be run by hand; they share the same seen-IDs files, so a manual run in between means those products are no longer "new" for the next report, but they keep their first-seen time on the page.
- The history CSVs grow by about 60 rows per run (some 700 per day).
- Plain FTP, like the other uploads.
- Messages are in Danish.
