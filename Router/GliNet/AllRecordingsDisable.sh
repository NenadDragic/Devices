#!/bin/sh

# Stien til crontab filen på OpenWrt
CRON_FILE="/etc/crontabs/root"

# Tilføj "# " foran linjer der starter med * og indeholder vores scripts
sed -i '/DashCam-Router-Movie.sh/s/^\*/# \*/' "$CRON_FILE"
sed -i '/DashCam-Router-Movie-Parking.sh/s/^\*/# \*/' "$CRON_FILE"

# Genstart cron
/etc/init.d/cron restart

echo "DashCam scripts er nu deaktiveret."
