#!/bin/sh
# Version:      1.2
# Date:         2026-12-09
# Test Run:     2026-12-09 GL-E750
# Developper:   Nenad(a)dragic(.)com

# Sletter dashcam-filer i /mnt/sda1/DCIM, der er ældre end 10 dage, og rapportfiler under
# /root, der er ældre end 30 dage. Kun DCIM - resten af SD-kortet røres ikke (fra v1.2;
# før slettede den alt på /mnt/sda1).
#
# Stierne på alle slettede filer TILFØJES til dagens log /root/File-Delete/<dato>.txt.
# Tidligere skrev fire "tee"-kald til samme fil og overskrev hinanden, så listen over
# slettede dashcam-filer gik tabt. På skærmen (og dermed i File-Count-SSH-Upload.sh, der
# gemmer dette scripts output) vises kun antallet - så står hver fil kun én gang i loggen.
#
# Kaldes med "sh" fra File-Count-SSH-Upload.sh, så scriptet holder sig til POSIX sh.

LOG="${LOG:-/root/File-Delete/$(date +%Y-%m-%d).txt}"   # kan sættes udefra ved test
DCIM=/mnt/sda1/DCIM
mkdir -p /root/File-Delete

# delete_old <mappe> <dage>: sletter filer ældre end <dage> dage og logger hver slettet fil
delete_old() {
    if [ ! -d "$1" ]; then
        echo "$1: findes ikke - intet slettet"
        return
    fi
    count=$(find "$1" -type f -mtime +"$2" 2>/dev/null | while IFS= read -r f; do
                rm -f -- "$f" && echo "$f"
            done | tee -a "$LOG" | wc -l)
    echo "$1: $count fil(er) slettet (ældre end $2 dage)"
}

echo '**************************************'
echo '** File delete 10 days on SD Router **'
echo '**************************************'
echo ""
delete_old "$DCIM" 10
echo ""
echo '**************************************'
echo '** File delete 10 days on SD Router **'
echo '**************************************'

echo '**************************************'
echo '** File delete 30 days on SD Router **'
echo '**************************************'
echo ""
delete_old /root/File-Count-DashCam/ 30
delete_old /root/File-Count-SD/ 30
delete_old /root/File-Delete/ 30
echo ""
echo '**************************************'
echo '** File delete 30 days on SD Router **'
echo '**************************************'
