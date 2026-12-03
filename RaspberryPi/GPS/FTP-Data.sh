#!/bin/sh
# Version:      1.1
# Date:         2026-12-03
# Test Run:
# Developper:   Nenad(a)dragic(.)com
#
# FTP-Data.sh — uploader GPS-statusrapporten til dragic.com.
#
# Rapporten genereres af gps_logging_html.py (GPS.service) i OUTDIR.
# Adgangen (FTP_HOST, FTP_USER, FTP_PASS) ligger i en fil uden for Git:
#   mkdir -p ~/.config/ftp-upload
#   cp ftp-upload.conf.example ~/.config/ftp-upload/gps.conf
#   chmod 600 ~/.config/ftp-upload/gps.conf
#
# Køres fra cron med sh (POSIX, ingen bash-udvidelser).

CONFIG="${FTP_CONFIG:-$HOME/.config/ftp-upload/gps.conf}"
OUTDIR='/home/admina/gps_monitor/logs/html'

FILE='GPS_Status_Rapport.html'
REMOTEPATH='/'

# --- Adgang ---------------------------------------------------------------
if [ ! -r "$CONFIG" ]; then
    echo "FEJL: mangler konfigurationsfil: $CONFIG" >&2
    echo "Kopier ftp-upload.conf.example dertil, udfyld den og kør: chmod 600 $CONFIG" >&2
    exit 1
fi
if [ "$(stat -c '%a' "$CONFIG")" != "600" ]; then
    echo "ADVARSEL: $CONFIG bør have rettigheder 600 (kør: chmod 600 $CONFIG)" >&2
fi
# shellcheck source=/dev/null
. "$CONFIG"
: "${FTP_HOST:?mangler i konfigurationsfilen}"
: "${FTP_USER:?mangler i konfigurationsfilen}"
: "${FTP_PASS:?mangler i konfigurationsfilen}"

# --- Upload ---------------------------------------------------------------
ftp -i -n "$FTP_HOST" <<END_SCRIPT
quote USER $FTP_USER
quote PASS $FTP_PASS
binary
lcd $OUTDIR

cd $REMOTEPATH
mput $FILE

quit
END_SCRIPT
exit 0
