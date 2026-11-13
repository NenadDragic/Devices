#!/bin/bash
# Version:      1.1
# Date:         2026-11-13
# Test Run:
# Developper:   Nenad(a)dragic(.)com

# Sletter filer på SD-kortet, der er ældre end 10 dage, og rapportfiler under /root,
# der er ældre end 30 dage.
#
# Stierne på alle slettede filer TILFØJES til dagens log /root/File-Delete/<dato>.txt.
# Tidligere skrev fire "tee"-kald til samme fil og overskrev hinanden, så listen over
# slettede dashcam-filer gik tabt. På skærmen (og dermed i File-Count-SSH-Upload.sh, der
# gemmer dette scripts output) vises kun antallet - så står hver fil kun én gang i loggen.
#
# Kaldes med "sh" fra File-Count-SSH-Upload.sh, så scriptet holder sig til POSIX sh.

LOG="/root/File-Delete/$(date +%Y-%m-%d).txt"
mkdir -p /root/File-Delete

# delete_old <mappe> <dage>: sletter filer ældre end <dage> dage og logger hver slettet fil
delete_old() {
    count=$(find "$1" -type f -mtime +"$2" 2>/dev/null | while IFS= read -r f; do
                rm -f -- "$f" && echo "$f"
            done | tee -a "$LOG" | wc -l)
    echo "$1: $count fil(er) slettet (ældre end $2 dage)"
}

echo '**************************************'
echo '** File delete 10 days on SD Router **'
echo '**************************************'
echo ""
delete_old /mnt/sda1/ 10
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
