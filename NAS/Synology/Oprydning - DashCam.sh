#!/bin/bash
# Version:      1.1
# Date:         2026-12-15
# Test Run:
# Developper:   Nenad(a)dragic(.)com

# DashCam - ugentlig oprydning og rapport (erstatter 6 jobs)
# 1. Sletter optagelser ældre end KEEP_DAYS
# 2. Viser antal filer og størrelse pr. mappe + total
# 3. Viser kort de timer hvor DashCam var tændt, og hvad routeren har slettet,
#    fra de sidste REPORT_DAYS dage (v1.1 - før: hele rapportfilerne)
# Køres som brugeren DashCam.
ROOT=/volume1/DashCam
KEEP_DAYS=30                                      # slet filer ældre end dette
REPORT_DAYS=7                                     # jobbet kører ugentligt -> vis en uges rapporter
FOLDERS=(Photo Movie Movie/RO Movie/Parking)      # mapper der tælles
COUNT_DASHCAM=File-Count-DashCam                 # routerens rapportmapper
COUNT_SD=File-Count-SD
DELETE_LOG=File-Delete
PROTECT=()                                        # mapper der aldrig slettes i, fx (Movie/RO)

[[ -d $ROOT ]] || { echo "FEJL: $ROOT findes ikke"; exit 1; }

human() { awk -v b="$1" 'BEGIN { split("B KB MB GB TB", u); i = 1
          while (b >= 1024 && i < 5) { b /= 1024; i++ }
          printf (i == 1 ? "%d %s" : "%.1f %s"), b, u[i] }'; }

# --- 1. Slet gamle filer -----------------------------------------------------
prune=(-path "$ROOT/#recycle")
for p in "${PROTECT[@]}"; do prune+=(-o -path "$ROOT/$p"); done

read -r n bytes < <(
    find "$ROOT" \( "${prune[@]}" \) -prune -o \
         -type f -mmin +$((KEEP_DAYS * 1440)) -exec rm -- {} \; -printf '%s\n' |
    awk '{ n++; s += $1 } END { print n + 0, s + 0 }'
)
echo "=== Slettet (ældre end $KEEP_DAYS dage) ==="
echo "$n filer, $(human "$bytes")"
(( ${#PROTECT[@]} )) && echo "Beskyttet: ${PROTECT[*]}"
echo

# --- 2. Filer og størrelse pr. mappe ----------------------------------------
echo "=== Indhold ==="
printf '%-15s %7s %10s\n' "Mappe" "Filer" "Størrelse"
for f in "${FOLDERS[@]}"; do
    if [[ -d $ROOT/$f ]]; then
        cnt=$(find "$ROOT/$f" -maxdepth 1 -type f | wc -l)
        size=$(du -shS "$ROOT/$f" | cut -f1)        # -S: kun mappens egne filer
        printf '%-15s %7s %10s\n' "$f" "$cnt" "$size"
    else
        printf '%-15s %7s\n' "$f" "mangler"
    fi
done
echo "Hele DashCam: $(du -sh --exclude='#recycle' --exclude='@eaDir' "$ROOT" | cut -f1)"
echo

# --- 3. Router-rapporter (kun timer hvor DashCam var tændt) ---------------
# Routeren skriver hver time en blok i dagsfiler (<dato>.txt) i COUNT_DASHCAM,
# COUNT_SD og DELETE_LOG. Hver kørsel skriver én blok i hver fil, så blok nr. k
# i DashCam-filen hører til blok nr. k i SD-filen (den med klokkeslæt i "Uptime").
# Vises kun de timer hvor DashCam svarede (mindst én tæller > 0).
echo "=== DashCam tændt (sidste $REPORT_DAYS dage) ==="
printf '%18s%-23s   %s\n' "" "--------- DashCam -----" "--- Router-SD ---"
printf '%-10s %-5s  %5s %5s %4s %6s   %5s %4s %6s\n' "Dato" "Kl." "Foto" "Film" "RO" "Park." "Foto" "RO" "Brugt"
missing=() off=()
for (( i = REPORT_DAYS - 1; i >= 0; i-- )); do
    d=$(date -d "-$i day" +%F)
    dc="$ROOT/$COUNT_DASHCAM/$d.txt" sd="$ROOT/$COUNT_SD/$d.txt"
    [[ -f $dc ]] || { missing+=("$d"); continue; }
    [[ -f $sd ]] || sd=/dev/null
    rows=$(awk -v d="$d" '
        # SD-filen først: klokkeslæt, fotos, RO og brugt plads pr. blok
        { f = (FILENAME == ARGV[1]) ? 1 : 2 }
        /^Output of the shell script/ { k = ++n[f]; if (f == 2) { dt[k] = nt; nt = "" }; next }
        f == 1 && /^Uptime:/          { t[k] = substr($2, 1, 5) }
        f == 1 && /^Photos:/          { sp[k] = $2 }
        f == 1 && /^Movie RO:/        { sr[k] = $3 }
        f == 1 && /\/dev\/sda1 /      { s = substr($0, index($0, "/dev/sda1 ")); split(s, a, " "); su[k] = a[3] }
        # DashCam-filen: klokkeslæt fra "Additional data added on <dag> <md> <d> HH:MM:SS"
        f == 2 && /^Additional data added on/ { nt = substr($8, 1, 5) }
        f == 2 && /^Photos:/          { p[k] = $2 }
        f == 2 && /^Movie:/           { m[k] = $2 }
        f == 2 && /^Movie RO:/        { r[k] = $3 }
        f == 2 && /^Movie Parking:/   { pk[k] = $3 }
        END {
            for (k = 1; k <= n[2]; k++) {
                if (p[k] + m[k] + r[k] + pk[k] == 0) continue
                tm = (k in t) ? t[k] : dt[k]; if (tm == "") tm = "?"
                printf "%-10s %-5s  %5d %5d %4d %6d   %5s %4s %6s\n", d, tm, p[k], m[k], r[k], pk[k],
                       (k in sp) ? sp[k] : "-", (k in sr) ? sr[k] : "-", (k in su) ? su[k] : "-"
            }
        }' "$sd" "$dc")
    if [[ -n $rows ]]; then echo "$rows"; else off+=("$d"); fi
done
(( ${#off[@]} ))     && echo "Slukket hele dagen: ${off[*]}"
(( ${#missing[@]} )) && echo "ADVARSEL: ingen rapport fra routeren: ${missing[*]}"
echo

# Sletning på routeren: kun dage hvor der blev slettet noget
echo "=== Slettet på routeren (sidste $REPORT_DAYS dage) ==="
deleted=0
for (( i = REPORT_DAYS - 1; i >= 0; i-- )); do
    d=$(date -d "-$i day" +%F)
    f="$ROOT/$DELETE_LOG/$d.txt"
    [[ -f $f ]] || continue
    line=$(awk -v d="$d" '
        / fil\(er\) slettet/ { n = $2 + 0; if ($1 ~ /DCIM/) dcim += n; else rep += n }
        END { if (dcim + rep) printf "%s  DashCam-filer (DCIM): %d  gamle rapporter: %d\n", d, dcim, rep }' "$f")
    [[ -n $line ]] && { echo "$line"; deleted=1; }
done
(( deleted )) || echo "Intet slettet"
