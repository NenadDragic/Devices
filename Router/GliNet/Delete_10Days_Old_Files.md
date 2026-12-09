# Delete Old Files - Delete_10Days_Old_Files.sh

This script cleans up old files on the router: DashCam files in `/mnt/sda1/DCIM` older than 10 days, and report files under `/root` older than 30 days.

## How it works

1. Finds all files under `/mnt/sda1/DCIM` older than 10 days (only DCIM since v1.2 - v1.1 and earlier deleted from the whole SD card), deletes them one by one (`rm -f --`, so names with spaces are safe) and **appends** the path of every deleted file to `/root/File-Delete/<today>.txt`.
2. Does the same for files older than 30 days under `/root/File-Count-DashCam/`, `/root/File-Count-SD/`, and `/root/File-Delete/` (in that order), appending to the same day's log file.
3. A folder that does not exist (e.g. SD card not mounted) is reported as `findes ikke - intet slettet` and skipped.
4. Prints only a count per folder on stdout (`<folder>: N fil(er) slettet`), so the caller `File-Count-SSH-Upload.sh` — which stores this script's output in the same log — doesn't record every path twice.

Up to v1.0 the four `find … | tee` calls all truncated the same log file, so the list of deleted dashcam files was lost as soon as the next `find` ran.

## Notes

- Everything in `DCIM` older than 10 days is deleted, whether or not it reached the NAS. If the uploads fail for more than 10 days, those files are gone.
- The script is started with `sh` by `File-Count-SSH-Upload.sh`, so it is kept POSIX-compatible (no bash-only syntax). The router has no bash; the shebang is `#!/bin/sh` since v1.2.
- `LOG` can be set from outside for a test run: `LOG=/tmp/test.log sh Delete_10Days_Old_Files.sh`.
- **Tested 2026-12-09 on the router:** backdated files in `DCIM/_TEST` (one with spaces in the name) were deleted and logged, a new file in the same folder and a backdated file outside `DCIM` were kept.

## Usage

Intended to run periodically (e.g. via cron) on the GL.iNet router to keep the SD card and log directories from filling up.

```shell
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
```
