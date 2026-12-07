# Date Sort Files - DatoSortFiles.sh

This script changes to `/home/admina/Loppe` and organizes the Loppe CSV files there into date-named subfolders, based on a `YYYY-MM-DD_*.csv` filename pattern, while keeping the oldest file for each date in the root.

## How it works

0. Changes to `/home/admina/Loppe` (exit 1 if that fails), so it works from cron without a `cd`.
1. Scans the current directory for files matching `YYYY-MM-DD_*.csv` (digits only in the date) and extracts the unique dates from their filenames.
2. For each date, lists all matching CSV files sorted alphabetically.
3. Keeps the first (oldest) file for that date in the root directory.
4. Creates a subfolder named after the date (if it doesn't already exist) and moves the remaining files for that date into it. A file that already exists in the subfolder is not overwritten: it stays in the root and a `Skipped: ...` message is printed to stderr.

Filenames with spaces are supported. If no files match, the script does nothing.

## Usage

Run from cron at xx:07 between 09 and 19, after `Loppe.sh` (xx:01) and `status.py` (xx:05):

```cron
7 9-19 * * * /bin/bash /home/admina/git/Devices/RaspberryPi/Admin/Loppe/DatoSortFiles.sh >> /var/log/DatoSortFiles.log 2>&1
```

The code:

```shell
#!/bin/bash
# Version:      1.1
# Date:         2026-12-07
# Test Run:
# Developper:   Nenad(a)dragic(.)com
#
# DatoSortFiles.sh — flytter Loppe-CSV'er i /home/admina/Loppe til
# datomapper og beholder den ældste fil pr. dato i roden. Kræver bash.

cd /home/admina/Loppe || exit 1

# Move all root CSVs to date folders, keeping the oldest per date in root
shopt -s nullglob
declare -A seen=()
for csv in ./[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]_*.csv; do
  date="${csv:2:10}"
  [[ -n "${seen[$date]:-}" ]] && continue
  seen[$date]=1
  files=(./"${date}"_*.csv)   # globs are already sorted
  # Keep the first (oldest) in root, move the rest
  for f in "${files[@]:1}"; do
    mkdir -p "./$date"
    mv -n "$f" "./$date/"
    [[ -e "$f" ]] && echo "Skipped: '$f' (already exists in ./$date/)" >&2
  done
done
```
