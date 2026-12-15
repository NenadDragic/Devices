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
