#!/bin/bash

# Sti til låsefilen
LOCKFILE="/tmp/rsync_job_Backup-Muddi-E750.lock"

# Tjekker om låsefilen eksisterer. Hvis den gør, betyder det, at den forrige kørsel stadig er aktiv.
if [ -f "$LOCKFILE" ]; then
    echo "Tidligere kørsel er stadig aktiv. Afslutter."
    exit 1
fi

# Opret låsefilen for at markere, at jobbet er startet
touch "$LOCKFILE"
echo "Starter rsync-job..."

# Udfør din rsync-kommando
rsync -avz --update --mkpath root@192.168.3.4:/root/ /mnt/NetBackup/Muddi-E750/$(date +%Y-%m-%d)/root/


# Tjekker rsync's exit-status
RSYNC_STATUS=$?
if [ $RSYNC_STATUS -eq 0 ]; then
    echo "Rsync fuldført uden fejl."
else
    echo "Rsync mislykkedes med status: $RSYNC_STATUS"
fi

# Fjern låsefilen for at tillade fremtidige kørsler
rm -f "$LOCKFILE"

echo "Job fuldført."
exit 0
