# Børneloppen Stand Status - status.py

Reads every CSV file produced by [`main.py`](main.md) / [`Loppe.sh`](Loppe.md) and prints, per file, how many products belong to one stand and what their prices add up to, formatted the Danish way (`1.234,50 kr.`).

---

## Usage

```console
cd /home/admina/Loppe && python3 ~/git/Devices/RaspberryPi/Admin/Loppe/status.py > status.txt
```

In the crontab of `admina` it runs at minute 20 every hour from 9 to 19 and writes `status.txt`.

### Configuration (bottom of script)

| Variable | Default | Meaning |
| --- | --- | --- |
| `folder_path` | `/home/admina/Loppe` | Folder with the CSV files |
| `target_stand` | `127` | Stand number to sum up |

---

## What the Script Does

### Step 1 – Find files

Lists all `.csv` files in `folder_path` (not subfolders) and sorts them by modification time, newest first. Prints a message and stops if the folder is missing or has no CSV files.

### Step 2 – Read each file

Skips the header row, then for each row with at least four fields takes column 3 (stand) and column 4 (price).

### Step 3 – Parse the price

Removes ` kr.` and quotes, removes `.` (thousands separator) and turns `,` into `.`, so `1.234,50 kr.` becomes 1234.50 and `25 kr.` becomes 25.

### Step 4 – Sum the stand

Adds the price and counts the row if the stand is a number equal to `target_stand`. Rows with a non-numeric stand or price print a `Fejl: ...` line and are skipped.

### Step 5 – Print

One line per file: `Status for <file>: Antal fundet: <count> | Total beløb: <sum> kr.`

---

## Notes

- Read-only: the script changes no files.
- Uses no `locale`; the Danish number format is built by swapping `,` and `.` in Python's own formatting.
- Messages are in Danish.
- `target_stand` must match `STANDNR` in `main.py`.
