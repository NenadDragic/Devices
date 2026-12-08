#!/bin/sh
# Version:      1.1
# Date:         2026-12-03
# Test Run:
# Developper:   Nenad(a)dragic(.)com
#
# FTP-Data.sh — uploader FR24-dashboardet og -kortet til dragic.com.
#
# Filerne genereres af Data_Output.py (FR24.service) i OUTDIR.
# Adgangen (FTP_HOST, FTP_USER, FTP_PASS) ligger i en fil uden for Git:
#   mkdir -p ~/.config/ftp-upload
#   cp ftp-upload.conf.example ~/.config/ftp-upload/fr24.conf
#   chmod 600 ~/.config/ftp-upload/fr24.conf
#
# Køres fra cron med sh (POSIX, ingen bash-udvidelser).

echo "--- $(date '+%Y-%m-%d %H:%M:%S') --- FTP upload started"

CONFIG="${FTP_CONFIG:-$HOME/.config/ftp-upload/fr24.conf}"
OUTDIR='/home/pi/Scripts/FR24-Output'

FILE_1='fr24_dashboard.html'
FILE_2='fr24_map.html'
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
ftp -i -n -v "$FTP_HOST" <<END_SCRIPT
quote USER $FTP_USER
quote PASS $FTP_PASS
binary
lcd $OUTDIR

cd $REMOTEPATH
mput $FILE_1
mput $FILE_2

quit
END_SCRIPT

echo "--- $(date '+%Y-%m-%d %H:%M:%S') --- FTP upload finished"
exit 0
