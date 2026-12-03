# Børneloppen Scraper - main.py

Downloads the products of one stand (`STANDNR`, currently 127) in one Børneloppen store from the shop's search API and saves them as a CSV file. It is the Python script that [`Loppe.sh`](Loppe.md) runs.

---

## Usage

```console
sudo python3 ~/git/Devices/RaspberryPi/Admin/Loppe/main.py
```

Normally started by `Loppe.sh`, which afterwards renames `output.csv` to a timestamped file.

Prerequisites:

- `python3` with `requests` (`sudo apt install python3-requests`)

### Configuration (top of script)

| Variable | Default | Meaning |
| --- | --- | --- |
| `BASE_URL` | `https://www.boerneloppen.dk/boerneloppen-theme/searches/search.json` | Search API endpoint |
| `CSV_FILENAME` | `/home/admina/Loppe/output.csv` | Output file (folder is created if missing) |
| `HEADERS` | `name, store, stand, price` | CSV columns |
| `STANDNR` | `127` | Stand number, sent as the `sku` parameter |
| `boerneloppen_theme_store_id` (in `params`) | `12` | Which store to search |

---

## What the Script Does

### Step 1 – Check for `requests`

`install_missing_packages()` tries to import `requests` and, if that fails, runs `pip install requests` (or exits 1 if no pip is found).

### Step 2 – Fetch pages

Calls the search API one page at a time from page 1, with store `12`, sorting by `image` descending, inactive products excluded and `sku=STANDNR`. A non-200 answer prints the status code and is treated as "no more data".

### Step 3 – Write CSV

For each page with data, takes `name`, `store`, `stand` and `price` of every item and appends them to `CSV_FILENAME` (UTF-8 with BOM). The header row is written once, before the first page's rows.

### Step 4 – Stop

Stops at the first page without `data` and prints where the file was saved.

---

## Notes

- `requests` is also imported at the very top of the file, so if it is missing the script fails with `ImportError` before step 1 can install it. Install `python3-requests` with apt.
- The file is opened in append mode: an old `output.csv` that `Loppe.sh` did not rename gets the new rows and a second header line.
- `requests.get` has no timeout, so a hanging connection blocks the script (and the cron job).
- Run as root by `Loppe.sh` (`sudo`), so an automatic `pip install` would install as root.
- The block around `write_mode` does nothing (`pass`); the file is always opened with `"a"`.
