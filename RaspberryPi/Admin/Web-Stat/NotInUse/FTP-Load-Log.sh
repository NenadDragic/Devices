#!/bin/bash
# Version:      1.1
# Date:         2026-12-03
# Test Run:
# Developper:   Nenad(a)dragic(.)com
#
# Henter cPanel-logfiler fra dragic-playground.info via FTPS.
# Afløst af Weblog-analyse/fetch-logs.sh; ligger her som reference.
#
# Adgangen (FTP_HOST, FTP_USER, FTP_PASS) ligger i en fil uden for Git:
#   mkdir -p ~/.config/ftp-upload
#   cp ../ftp-upload.conf.example ~/.config/ftp-upload/logs.conf
#   chmod 600 ~/.config/ftp-upload/logs.conf
#
# Kræver lftp:  sudo apt install lftp
#

set -euo pipefail

CONFIG="${FTP_CONFIG:-$HOME/.config/ftp-upload/logs.conf}"
LOCALPATH='/home/admina/Web-Stat/Log'
PATTERN='*.gz'

# ---------------------------------------------------------------

if [[ ! -r "$CONFIG" ]]; then
    echo "FEJL: mangler konfigurationsfil: $CONFIG" >&2
    echo "Kopier ftp-upload.conf.example dertil, udfyld den og kør: chmod 600 $CONFIG" >&2
    exit 1
fi
if [[ "$(stat -c '%a' "$CONFIG")" != "600" ]]; then
    echo "ADVARSEL: $CONFIG bør have rettigheder 600 (kør: chmod 600 $CONFIG)" >&2
fi
# shellcheck source=/dev/null
source "$CONFIG"
: "${FTP_HOST:?mangler i konfigurationsfilen}"
: "${FTP_USER:?mangler i konfigurationsfilen}"
: "${FTP_PASS:?mangler i konfigurationsfilen}"

if ! command -v lftp >/dev/null 2>&1; then
    echo "FEJL: lftp mangler. Installer med: sudo apt install lftp" >&2
    exit 1
fi

mkdir -p "$LOCALPATH"

# Sikrer at password aldrig havner i 'ps' eller bash-historik:
# det sendes til lftp via miljøet, ikke som kommandolinjeargument.
export LFTP_PASSWORD="$FTP_PASS"

echo "Forbinder til $FTP_HOST ..."

lftp -u "$FTP_USER" --env-password "$FTP_HOST" <<END_SCRIPT
set ftp:ssl-force true
set ftp:ssl-protect-data true
set ssl:verify-certificate no
set net:max-retries 3
set net:timeout 20
set xfer:clobber on
lcd $LOCALPATH
cd /
mget -c $PATTERN
bye
END_SCRIPT

unset LFTP_PASSWORD

echo
echo "Verificerer downloadede filer ..."

fejl=0
antal=0
for f in "$LOCALPATH"/$PATTERN; do
    [[ -e "$f" ]] || continue
    antal=$((antal + 1))
    if ! gzip -t "$f" 2>/dev/null; then
        echo "  KORRUPT: $(basename "$f")" >&2
        fejl=$((fejl + 1))
    fi
done

if [[ $antal -eq 0 ]]; then
    echo "Ingen filer hentet." >&2
    exit 1
fi

echo "  $antal filer, $fejl korrupte"
echo
ls -lh "$LOCALPATH"/$PATTERN

[[ $fejl -eq 0 ]] || exit 1
