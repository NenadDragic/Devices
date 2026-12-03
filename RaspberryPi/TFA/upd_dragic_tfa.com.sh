#!/bin/sh
# Version:      1.1
# Date:         2026-12-03
# Test Run:
# Developper:   Nenad(a)dragic(.)com
#
# upd_dragic_tfa.com.sh — uploader weewx' temperatur- og fugtgrafer
# (dag, uge, måned, år) fra kl-rapporten til dragic.com.
#
# Graferne genereres af weewx (rapporten [[kl]] i /etc/weewx/weewx.conf).
# Adgangen (FTP_HOST, FTP_USER, FTP_PASS) ligger i en fil uden for Git:
#   mkdir -p ~/.config/ftp-upload
#   cp ftp-upload.conf.example ~/.config/ftp-upload/tfa.conf
#   chmod 600 ~/.config/ftp-upload/tfa.conf
#
# Køres fra cron med sh (POSIX, ingen bash-udvidelser).

CONFIG="${FTP_CONFIG:-$HOME/.config/ftp-upload/tfa.conf}"
LOCALPATH='/var/www/html/weewx/kl'

FILE_day='daytemp.png dayhumidity.png'
REMOTEPATH_day='/'

FILE_week='weektemp.png weekhumidity.png'
REMOTEPATH_week='/'

FILE_month='monthtemp.png monthhumidity.png'
REMOTEPATH_month='/'

FILE_year='yeartemp.png yearhumidity.png'
REMOTEPATH_year='/'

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
lcd $LOCALPATH

cd $REMOTEPATH_day
mput $FILE_day

cd $REMOTEPATH_week
mput $FILE_week

cd $REMOTEPATH_month
mput $FILE_month

cd $REMOTEPATH_year
mput $FILE_year


quit
END_SCRIPT
exit 0
