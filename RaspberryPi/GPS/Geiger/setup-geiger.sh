#!/bin/bash
# Version:      1.0
# Date:         2026-12-07
# Test Run:
# Developper:   Nenad(a)dragic(.)com
#
# setup-geiger.sh — opretter mapper og konfigurationsfiler til Geiger-jobbet
# på GPS (GQ GMC-800 på USB). Kan køres flere gange: eksisterende filer
# bliver aldrig overskrevet.
#
# Brug:  bash ~/git/Devices/RaspberryPi/GPS/Geiger/setup-geiger.sh
#
# Opretter:
#   ~/Geiger/csv, ~/Geiger/html          data (uden for Git)
#   ~/.config/geiger/geiger.conf         indstillinger, mode 600
#   ~/.config/ftp-upload/geiger.conf     FTP-adgang, mode 600
#   /var/log/geiger/                     logmappe ejet af brugeren (sudo)
# Tjekker: python3-serial, gruppen dialout og at tælleren er tilsluttet.

set -u

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR="$HOME/Geiger"
CONF_DIR="$HOME/.config/geiger"
CONF="$CONF_DIR/geiger.conf"
FTP_DIR="$HOME/.config/ftp-upload"
FTP_CONF="$FTP_DIR/geiger.conf"
LOG_DIR="/var/log/geiger"

warn=0
ok()   { echo "  OK      $*"; }
made() { echo "  OPRETTET $*"; }
todo() { echo "  HUSK    $*"; warn=1; }

copy_once() {   # copy_once <kilde> <mål>
    if [ -e "$2" ]; then
        ok "$2 findes (ikke ændret)"
    else
        (umask 077; cp "$1" "$2") && chmod 600 "$2" && made "$2 (mode 600)"
        todo "udfyld $2"
    fi
    if [ "$(stat -c '%a' "$2")" != "600" ]; then
        chmod 600 "$2" && echo "  RETTET  $2 -> mode 600"
    fi
}

echo "== Mapper"
for d in "$DATA_DIR/csv" "$DATA_DIR/html"; do
    if [ -d "$d" ]; then ok "$d"; else mkdir -p "$d" && made "$d"; fi
done
for d in "$CONF_DIR" "$FTP_DIR"; do
    if [ -d "$d" ]; then ok "$d"; else mkdir -p "$d" && made "$d"; fi
    chmod 700 "$d"
done
if [ -d "$LOG_DIR" ] && [ -w "$LOG_DIR" ]; then
    ok "$LOG_DIR"
else
    sudo install -d -o "$(id -un)" -g "$(id -gn)" -m 755 "$LOG_DIR" && made "$LOG_DIR (ejer $(id -un))"
fi

echo "== Konfiguration"
copy_once "$SRC_DIR/geiger.conf.example" "$CONF"
copy_once "$SRC_DIR/ftp-upload.conf.example" "$FTP_CONF"
if grep -q "din@mailadresse.dk" "$CONF" 2>/dev/null; then
    todo "sæt MAIL_TO i $CONF"
fi
if grep -q "hemmelig-adgangskode" "$FTP_CONF" 2>/dev/null; then
    todo "sæt FTP_PASS i $FTP_CONF (konto geiger@dragic.com oprettes i cPanel)"
fi

echo "== Forudsætninger"
if python3 -c "import serial" 2>/dev/null; then
    ok "python3-serial $(python3 -c 'import serial; print(serial.VERSION)')"
else
    todo "installér pyserial: sudo apt install python3-serial"
fi
if id -nG | grep -qw dialout; then
    ok "$(id -un) er i gruppen dialout"
else
    todo "sudo usermod -aG dialout $(id -un)  (log ud og ind bagefter)"
fi
# shellcheck source=/dev/null
DEV="$( . "$CONF" 2>/dev/null; echo "${GEIGER_DEVICE:-}" )"
if [ -n "$DEV" ] && [ -e "$DEV" ]; then
    ok "tælleren er tilsluttet: $DEV -> $(readlink -f "$DEV")"
else
    todo "tælleren blev ikke fundet på ${DEV:-<GEIGER_DEVICE ikke sat>}"
fi
if command -v msmtp >/dev/null 2>&1; then
    ok "msmtp findes (mail)"
else
    todo "mail er ikke sat op endnu (msmtp) - kun nødvendig til alarm-mails"
fi

echo
if [ "$warn" -eq 0 ]; then
    echo "Færdig: alt er på plads."
else
    echo "Færdig: se linjerne med HUSK ovenfor."
fi
