# GeoIP Update - geoip-update.sh

Downloads the free DB-IP Lite GeoIP2 databases (city and ASN) that GoAccess uses for country and provider data, verifies them, and replaces the installed copies under the fixed names `dbip-city-lite.mmdb` and `dbip-asn-lite.mmdb` in `/usr/local/share/GeoIP`. Because the names never change, `goaccess.conf` never has to be edited.

---

## Usage

```console
bash geoip-update.sh            # download this month's edition if newer than the installed one
bash geoip-update.sh --check    # only show installed and current month, download nothing
bash geoip-update.sh --force    # download again even if already current
```

Prerequisites:

- `curl`, `gzip`/`gunzip`
- `sudo` (the target folder is owned by root); from cron, `sudo` must work without a password for these commands

### Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `GEOIP_DIR` (environment) | `/usr/local/share/GeoIP` | Where the databases are installed |

---

## What the Script Does

### Step 1 – Version check

Reads the installed month from `$GEOIP_DIR/.dbip-lite-version` (or "ingen") and prints it next to the current month. Stops here with `--check`, or if the installed month is the current one and `--force` is not given.

### Step 2 – Download

In a temporary folder, downloads `https://download.db-ip.com/free/dbip-<city|asn>-lite-<YYYY-MM>.mmdb.gz` for the current month, and if that is not published yet, for last month. Each archive is tested with `gzip -t` and unpacked. If neither month can be fetched, the script exits with an error.

### Step 3 – Install

With `sudo`, creates `GEOIP_DIR` if needed, moves both files in under the fixed names (atomic `mv` in the same folder) and writes the installed month to `.dbip-lite-version`.

---

## Notes

- Not in the crontab on `admin`; run it by hand once a month or add a cron line.
- `set -euo pipefail`: a failed download of either database stops the script before anything is replaced.
- The month written to the version file is the city database's month.
- The final hint points to `~/bin/sync-logs.sh --force`; on `admin` the script is in the Git clone.
- DB-IP Lite is licensed CC BY 4.0 and needs no login.
- Messages are in Danish.
