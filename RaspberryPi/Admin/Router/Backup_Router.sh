#!/bin/bash
# Version:      1.1
# Date:         2026-12-09
# Test Run:     2026-12-09 rpi-debs-admin
# Developper:   Nenad(a)dragic(.)com
#
# Backup_Router.sh – ugentlig backup af GL.iNet Mudi (GL-E750) til NAS'en.
# Henter /root/ (egne filer, eSIM-db m.m.) og /etc/config/ (alle routerens
# indstillinger: WiFi, VPN, firewall, netværk) til
#   /mnt/NetBackup/Muddi-E750/<YYYY-MM-DD>/root/
#   /mnt/NetBackup/Muddi-E750/<YYYY-MM-DD>/etc-config/
# Nøglen på routeren går gennem /etc/dropbear/auto-gate.sh, som kun tillader
# rsync-læsning af /root, /mnt/sda1/DCIM og /etc/config fra Admin.
# Køres med /bin/sh fra cron (intet bash-specifikt).

ROUTER="root@192.168.3.4"
NAS="/mnt/NetBackup"
DEST="$NAS/Muddi-E750/$(date +%Y-%m-%d)"

# Sti til låsefilen
LOCKFILE="/tmp/rsync_job_Backup-Muddi-E750.lock"

# Tjekker om låsefilen eksisterer. Hvis den gør, betyder det, at den forrige kørsel stadig er aktiv.
if [ -f "$LOCKFILE" ]; then
    echo "Tidligere kørsel er stadig aktiv. Afslutter."
    exit 1
fi

# Uden NAS'en ville rsync fylde den tomme mappe på Pi'ens eget SD-kort
if ! mountpoint -q "$NAS"; then
    echo "$(date '+%F %T') FEJL: $NAS er ikke monteret – ingen backup."
    exit 1
fi

# Opret låsefilen for at markere, at jobbet er startet
touch "$LOCKFILE"
echo "$(date '+%F %T') Starter rsync-job til $DEST"

FEJL=0
hent() {  # $1 = sti på routeren, $2 = undermappe i DEST
    echo "--- $1 -> $DEST/$2/"
    rsync -avz --update --mkpath "$ROUTER:$1/" "$DEST/$2/"
    STATUS=$?
    if [ $STATUS -eq 0 ]; then
        echo "Rsync af $1 fuldført uden fejl."
    else
        echo "Rsync af $1 mislykkedes med status: $STATUS"
        FEJL=$((FEJL + 1))
    fi
}

hent /root root
hent /etc/config etc-config

# Fjern låsefilen for at tillade fremtidige kørsler
rm -f "$LOCKFILE"

if [ $FEJL -eq 0 ]; then
    echo "$(date '+%F %T') Job fuldført."
    exit 0
fi
echo "$(date '+%F %T') Job fuldført med $FEJL fejl."
exit 1
