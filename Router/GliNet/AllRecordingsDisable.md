# AllRecordingsDisable - turn off full DashCam recording download

Run by hand on the router. Puts `# ` in front of the `DashCam-Router-Movie.sh` and `DashCam-Router-Movie-Parking.sh` lines in `/etc/crontabs/root` (only if they start with `*`) and restarts cron. The normal state: only photos and locked RO videos are downloaded.

Opposite of `AllRecordingsEnable.sh`.

```sh
sh /root/Scripts/AllRecordingsDisable.sh
```

## Notes

- Only matches lines whose schedule starts with `*` (e.g. `*/5`). A line with another schedule would not be commented out.
- Needs root (writes `/etc/crontabs/root`).

## Script

```shell
#!/bin/sh
# Version:      1.0
# Date:         2026-12-15
# Test Run:     2026-12-15 Mudi GL-E750
# Developper:   Nenad(a)dragic(.)com

# Stien til crontab filen på OpenWrt
CRON_FILE="/etc/crontabs/root"

# Tilføj "# " foran linjer der starter med * og indeholder vores scripts
sed -i '/DashCam-Router-Movie.sh/s/^\*/# \*/' "$CRON_FILE"
sed -i '/DashCam-Router-Movie-Parking.sh/s/^\*/# \*/' "$CRON_FILE"

# Genstart cron
/etc/init.d/cron restart

echo "DashCam scripts er nu deaktiveret."
```
