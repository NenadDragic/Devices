#!/bin/bash
# Version:      1.1
# Date:         2026-12-03
# Test Run:
# Developper:   Nenad(a)dragic(.)com
#
# FTP-Upload-Web.sh — uploader DNS-sundhedsrapporten (index.html) til dragic.com.
#
# index.html genereres af Dns_Sundhedstjek_html.sh i WORKDIR.
# Adgangen (FTP_HOST, FTP_USER, FTP_PASS) ligger i en fil uden for Git:
#   mkdir -p ~/.config/ftp-upload
#   cp ftp-upload.conf.example ~/.config/ftp-upload/dnssec.conf
#   chmod 600 ~/.config/ftp-upload/dnssec.conf
set -uo pipefail

WORKDIR="/home/admina/DNSSEC"
cd "$WORKDIR" || { echo "$(date -Is) Kan ikke tilgå $WORKDIR" >&2; exit 1; }

CONFIG="${FTP_CONFIG:-$HOME/.config/ftp-upload/dnssec.conf}"
LOCALPATH='/home/admina/DNSSEC'
LOGFILE="/var/log/DNSSEC_ftp_upload.log"

exec >>"$LOGFILE" 2>&1
echo "=== $(date --iso-8601=seconds) start ==="

# --- Adgang ---------------------------------------------------------------
if [ ! -r "$CONFIG" ]; then
    echo "FEJL: mangler konfigurationsfil: $CONFIG"
    echo "Kopier ftp-upload.conf.example dertil, udfyld den og kør: chmod 600 $CONFIG"
    exit 1
fi
if [ "$(stat -c '%a' "$CONFIG")" != "600" ]; then
    echo "ADVARSEL: $CONFIG bør have rettigheder 600 (kør: chmod 600 $CONFIG)"
fi
# shellcheck source=/dev/null
. "$CONFIG"
: "${FTP_HOST:?mangler i konfigurationsfilen}"
: "${FTP_USER:?mangler i konfigurationsfilen}"
: "${FTP_PASS:?mangler i konfigurationsfilen}"

if [ ! -f "$LOCALPATH/index.html" ]; then
    echo "FEJL: $LOCALPATH/index.html findes ikke - intet uploadet"
    exit 1
fi

OUTPUT=$(ftp -i -n -v "$FTP_HOST" <<END_SCRIPT
user $FTP_USER $FTP_PASS
binary
pwd
lcd $LOCALPATH
put index.html
quit
END_SCRIPT
)

echo "$OUTPUT"

# ftp returnerer altid 0 - vi er nødt til selv at læse svarkoderne
if echo "$OUTPUT" | grep -qE '^[45][0-9][0-9] '; then
    echo "FEJL: FTP-serveren svarede med en fejlkode - se loggen ovenfor"
    exit 1
fi

echo "=== OK ==="
