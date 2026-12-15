#!/bin/bash
# Version:      1.0
# Date:         2026-12-09
# Test Run:
# Developper:   Nenad(a)dragic(.)com
#
# Zip-Folders.sh - laver én zip-fil pr. undermappe. Zip-filen får mappens navn.
#
#   /volume1/NetBackup/Muddi-E750/2026-11-29/  ->  /volume1/NetBackup/Muddi-E750/2026-11-29.zip
#
# Regler:
#   - Kun mapper direkte i MAPPE (ikke dybere).
#   - Skjulte mapper, @eaDir og #recycle springes over. @eaDir inde i mapperne
#     (Synologys indekseringsdata) kommer ikke med i zip-filen.
#   - Findes <navn>.zip allerede, røres hverken mappen eller zip-filen.
#   - Tomme mapper springes over.
#   - Mapper, hvor noget er ændret inden for --min-alder minutter, springes
#     over, så en backup der stadig bliver skrevet ikke pakkes halvt.
#   - Zip-filen skrives først som en skjult midlertidig fil og får først sit
#     rigtige navn, når den er testet. En afbrudt kørsel efterlader derfor
#     aldrig en halv <navn>.zip.
#   - Mappen slettes KUN med --slet, og kun efter zip-filen er testet OK.
#   - Exit-kode 1, hvis mindst én mappe fejlede (DSM kan maile ved fejl).

set -u
set -o pipefail

STANDARD_MAPPE="/volume1/NetBackup/Muddi-E750"
PROEVE=0
SLET=0
MIN_ALDER=60
LAAS="/tmp/zip-mapper.lock"

hjaelp() {
    cat <<EOF
Brug: $(basename "$0") [valg] [MAPPE]

Laver én zip-fil pr. undermappe i MAPPE. Zip-filen får mappens navn.
Uden MAPPE bruges $STANDARD_MAPPE

Valg:
  -n, --proeve        Vis hvad der ville ske, men gør intet
  -s, --slet          Slet mappen, når zip-filen er lavet og testet OK
  -a, --min-alder M   Spring mapper over, hvor noget er ændret inden for
                      de sidste M minutter (standard $MIN_ALDER, 0 = slå fra)
  -h, --hjaelp        Vis denne hjælp
EOF
}

log()  { printf '%s %s\n' "$(date '+%F %T')" "$*"; }
fejl() { printf '%s FEJL: %s\n' "$(date '+%F %T')" "$*" >&2; }

# --- Argumenter ---------------------------------------------------------------
while [ $# -gt 0 ]; do
    case "$1" in
        -n|--proeve) PROEVE=1 ;;
        -s|--slet)   SLET=1 ;;
        -a|--min-alder)
            [ $# -ge 2 ] || { fejl "$1 mangler et antal minutter"; exit 2; }
            MIN_ALDER="$2"; shift ;;
        -h|--hjaelp) hjaelp; exit 0 ;;
        --) shift; break ;;
        -*) fejl "Ukendt valg: $1"; hjaelp >&2; exit 2 ;;
        *)  break ;;
    esac
    shift
done

[ $# -le 1 ] || { fejl "Kun én mappe ad gangen"; exit 2; }
MAPPE="${1:-$STANDARD_MAPPE}"

case "$MIN_ALDER" in
    ''|*[!0-9]*) fejl "--min-alder skal være et helt antal minutter"; exit 2 ;;
esac

# --- Værktøjer ----------------------------------------------------------------
for k in find head stat du cut mv rm id; do
    command -v "$k" >/dev/null 2>&1 || { fejl "Kommandoen '$k' mangler"; exit 2; }
done

if command -v zip >/dev/null 2>&1; then
    PAKKER=zip
elif command -v 7z >/dev/null 2>&1; then
    PAKKER=7z
else
    fejl "Hverken zip eller 7z findes på systemet"; exit 2
fi

if command -v unzip >/dev/null 2>&1; then
    TESTER=unzip
elif command -v 7z >/dev/null 2>&1; then
    TESTER=7z
else
    fejl "Hverken unzip eller 7z findes - kan ikke teste zip-filerne"; exit 2
fi

pak() {   # $1 = mappe, $2 = zip-fil
    case "$PAKKER" in
        # -y: gem symlinks som links i stedet for at følge dem
        zip) zip -r -q -y "$2" "./$1" -x '*/@eaDir/*' '*/@eaDir/' ;;
        7z)  7z a -tzip "$2" "./$1" '-xr!@eaDir' >/dev/null ;;
    esac
}

test_zip() {   # $1 = zip-fil
    case "$TESTER" in
        unzip) unzip -tqq "$1" >/dev/null ;;
        7z)    7z t "$1" >/dev/null ;;
    esac
}

# --- Forberedelse -------------------------------------------------------------
cd -- "$MAPPE" 2>/dev/null || { fejl "Kan ikke åbne mappen $MAPPE"; exit 2; }

if [ "$MIN_ALDER" -gt 0 ] && ! find . -prune -cmin -1 >/dev/null 2>&1; then
    fejl "find her understøtter ikke -cmin. Kør med --min-alder 0"; exit 2
fi

if [ "$PROEVE" -eq 0 ]; then
    if ! mkdir "$LAAS" 2>/dev/null; then
        fejl "Kører allerede ($LAAS findes). Slet den, hvis ingen kørsel er i gang."
        exit 1
    fi
fi

TMP=""
oprydning() {
    [ -n "$TMP" ] && rm -f -- "$TMP"
    [ "$PROEVE" -eq 0 ] && rmdir "$LAAS" 2>/dev/null
}
trap oprydning EXIT
trap 'exit 130' INT TERM HUP

log "Start i $PWD (pakker: $PAKKER, test: $TESTER, slet: $SLET, min-alder: $MIN_ALDER min)"

# --- Hovedløkke ---------------------------------------------------------------
shopt -s nullglob
lavet=0
antal_fejl=0

for d in */; do
    navn="${d%/}"

    case "$navn" in
        @eaDir|'#recycle'|.*) continue ;;
    esac

    if [ -L "$navn" ]; then
        log "Springer over $navn: er et symlink"
        continue
    fi

    zipfil="$navn.zip"

    if [ -e "$zipfil" ]; then
        log "Springer over $navn: $zipfil findes allerede"
        continue
    fi

    # Tom mappe (eller kun @eaDir)?
    if [ -z "$(find "./$navn" -mindepth 1 \( -name @eaDir -prune \) -o -print | head -n 1)" ]; then
        log "Springer over $navn: mappen er tom"
        continue
    fi

    # Bliver der stadig skrevet til den? ctime bruges, fordi rsync -a bevarer
    # mtime fra kilden, mens ctime altid er tidspunktet for sidste ændring her.
    if [ "$MIN_ALDER" -gt 0 ] && \
       [ -n "$(find "./$navn" \( -name @eaDir -prune \) -o -cmin "-$MIN_ALDER" -print | head -n 1)" ]; then
        log "Springer over $navn: ændret inden for de sidste $MIN_ALDER min"
        continue
    fi

    if [ "$PROEVE" -eq 1 ]; then
        if [ "$SLET" -eq 1 ]; then
            log "PRØVE: ville pakke $navn -> $zipfil og derefter slette mappen"
        else
            log "PRØVE: ville pakke $navn -> $zipfil"
        fi
        continue
    fi

    TMP=".$navn.tmp$$.zip"
    rm -f -- "$TMP"
    log "Pakker $navn -> $zipfil"

    if ! pak "$navn" "$TMP"; then
        fejl "Pakning af $navn mislykkedes - mappen er urørt"
        rm -f -- "$TMP"; TMP=""
        antal_fejl=$((antal_fejl + 1))
        continue
    fi

    if ! test_zip "$TMP"; then
        fejl "Test af zip-filen for $navn mislykkedes - mappen er urørt"
        rm -f -- "$TMP"; TMP=""
        antal_fejl=$((antal_fejl + 1))
        continue
    fi

    # Kører scriptet som root (DSM-opgave), får zip-filen mappens ejer
    if [ "$(id -u)" -eq 0 ]; then
        chown -- "$(stat -c '%u:%g' "./$navn")" "$TMP" 2>/dev/null || true
    fi

    if ! mv -- "$TMP" "$zipfil"; then
        fejl "Kunne ikke omdøbe $TMP til $zipfil"
        rm -f -- "$TMP"; TMP=""
        antal_fejl=$((antal_fejl + 1))
        continue
    fi
    TMP=""
    lavet=$((lavet + 1))
    log "OK: $zipfil ($(du -h -- "$zipfil" | cut -f1))"

    if [ "$SLET" -eq 1 ]; then
        if rm -rf -- "./$navn"; then
            log "Slettede mappen $navn"
        else
            fejl "Kunne ikke slette mappen $navn (zip-filen er OK)"
            antal_fejl=$((antal_fejl + 1))
        fi
    fi
done

log "Færdig: $lavet zip-fil(er) lavet, $antal_fejl fejl"
[ "$antal_fejl" -eq 0 ]

