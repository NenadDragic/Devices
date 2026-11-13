# Delete Old Files - Delete_10Days_Old_Files.sh

This script cleans up old files on the router's SD card and log folders: raw SD card files older than 10 days, and DashCam/log files older than 30 days.

## How it works

1. Finds all files under `/mnt/sda1/` older than 10 days, deletes them one by one (`rm -f --`, so names with spaces are safe) and **appends** the path of every deleted file to `/root/File-Delete/<today>.txt`.
2. Does the same for files older than 30 days under `/root/File-Count-DashCam/`, `/root/File-Count-SD/`, and `/root/File-Delete/` (in that order), appending to the same day's log file.
3. Prints only a count per folder on stdout (`<folder>: N fil(er) slettet`), so the caller `File-Count-SSH-Upload.sh` — which stores this script's output in the same log — doesn't record every path twice.

Up to v1.0 the four `find … | tee` calls all truncated the same log file, so the list of deleted dashcam files was lost as soon as the next `find` ran.

## Notes

- Everything on the SD card older than 10 days is deleted, whether or not it reached the NAS. If the uploads fail for more than 10 days, those files are gone.
- The script is started with `sh` by `File-Count-SSH-Upload.sh`, so it is kept POSIX-compatible (no bash-only syntax).

## Usage

Intended to run periodically (e.g. via cron) on the GL.iNet router to keep the SD card and log directories from filling up.

```shell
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
```
