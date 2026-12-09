#!/bin/sh
# Version:      1.0
# Date:         2026-12-09
# Test Run:     2026-12-09 rpi-debs-admin
# Developper:   Nenad(a)dragic(.)com
#
# Router-USB-Cleanup.sh – sletter DashCam-filer på Admins USB-disk, der er ældre end
# KEEP_DAYS dage (standard 30, samme som "Oprydning - DashCam" på NAS'en).
# Router-USB-Pictures.sh og Router-USB-Movie-RO.sh kopierer uden --delete, så uden
# dette job vokser USB-disken for evigt.
#
# Kun mapperne Photo og Movie/RO på USB-disken. Alderen er filens mtime, som rsync -a
# har bevaret fra routeren (dvs. optagetidspunktet).
# Hver slettet fil skrives i loggen. Kører med /bin/sh fra cron (POSIX sh).
#
# Brug:  sh Router-USB-Cleanup.sh            # slet
#        sh Router-USB-Cleanup.sh -n         # prøvekørsel: vis hvad der ville blive slettet
#        KEEP_DAYS=60 sh Router-USB-Cleanup.sh

USB="/media/admina/ED7E-EEF2"
FOLDERS="Photo Movie/RO"
KEEP_DAYS="${KEEP_DAYS:-30}"
DRYRUN=0
[ "${1:-}" = "-n" ] && DRYRUN=1

LOCKFILE="/tmp/Router-USB-Cleanup.lock"

log() { echo "$(date '+%F %T') $*"; }

case "$KEEP_DAYS" in
    ''|*[!0-9]*) log "FEJL: KEEP_DAYS skal være et helt antal dage"; exit 2 ;;
esac
[ "$KEEP_DAYS" -ge 1 ] || { log "FEJL: KEEP_DAYS skal være mindst 1"; exit 2; }

if [ -f "$LOCKFILE" ]; then
    log "Tidligere kørsel er stadig aktiv. Afslutter."
    exit 1
fi

# USB-disken er en systemd-automount: mappen findes altid, også uden disk.
# Rør mappen, så automount prøver at montere, og tjek at det er den rigtige exfat-disk.
ls "$USB" >/dev/null 2>&1
if ! findmnt -n -t exfat --mountpoint "$USB" >/dev/null 2>&1; then
    log "USB-disken er ikke monteret på $USB - intet slettet."
    exit 1
fi

touch "$LOCKFILE"
trap 'rm -f "$LOCKFILE"' EXIT

[ "$DRYRUN" -eq 1 ] && log "PRØVEKØRSEL - intet slettes"
log "Sletter filer ældre end $KEEP_DAYS dage i $USB ($FOLDERS)"

total=0
for f in $FOLDERS; do
    dir="$USB/$f"
    if [ ! -d "$dir" ]; then
        log "$f: findes ikke - sprunget over"
        continue
    fi
    # -mmin i stedet for -mtime: præcis samme grænse som NAS-opgaven (KEEP_DAYS * 1440 min).
    # Hver fil logges på stderr (cron sender 2>&1 til samme log); stdout tælles.
    n=$(find "$dir" -type f -mmin +$((KEEP_DAYS * 1440)) | while IFS= read -r file; do
            if [ "$DRYRUN" -eq 1 ]; then
                log "  ville slette: $file" >&2; echo x
            elif rm -f -- "$file"; then
                log "  slettet: $file" >&2; echo x
            else
                log "  FEJL: kunne ikke slette $file" >&2
            fi
        done | wc -l)
    log "$f: $n fil(er)"
    total=$((total + n))
done

log "Færdig: $total fil(er) i alt. Ledig plads: $(df -h --output=avail "$USB" | tail -1 | tr -d ' ')"
exit 0
