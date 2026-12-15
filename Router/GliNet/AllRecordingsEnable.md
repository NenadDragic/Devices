# AllRecordingsEnable - turn on full DashCam recording download

Run by hand on the router. Removes the `# ` in front of the `DashCam-Router-Movie.sh` and `DashCam-Router-Movie-Parking.sh` lines in `/etc/crontabs/root` and restarts cron, so the router starts downloading all recordings and parking recordings (every 5 minutes), not only the locked RO videos.

Undo with `AllRecordingsDisable.sh`. This is why the two crontab lines are kept as commented-out lines and must not be deleted from the crontab.

```sh
sh /root/Scripts/AllRecordingsEnable.sh
```

## Notes

- Uses `sed -i '/…/s/^# //'`: it only works if the lines start with exactly `# ` (hash and one space), as in `System/crontab.txt`.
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

# Fjern "# " fra linjer der indeholder vores scripts
sed -i '/DashCam-Router-Movie.sh/s/^# //' "$CRON_FILE"
sed -i '/DashCam-Router-Movie-Parking.sh/s/^# //' "$CRON_FILE"

# Genstart cron for at aktivere ændringerne
/etc/init.d/cron restart

echo "DashCam scripts er nu aktiveret."
```
