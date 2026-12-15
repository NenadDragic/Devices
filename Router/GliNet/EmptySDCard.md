# EmptySDCard - empty the DCIM folders on the router's SD card

Run by hand on the router. Deletes all files (not folders) directly in `/mnt/sda1/DCIM/Photo`, `Movie`, `Movie/RO` and `Movie/Parking`. Stops with exit 1 if `/mnt/sda1/DCIM` does not exist (SD card not mounted).

```sh
sh /root/Scripts/EmptySDCard.sh
```

## Notes

- **Destructive, no confirmation.** Files that have not yet been copied to the NAS (`rpi-debs-admin` pulls every 2-5 minutes) are lost.
- `-maxdepth 1` per folder: `Movie` itself does not reach into `Movie/RO`; the subfolders are listed separately.
- Not in cron. The automatic cleanup is `Delete_10Days_Old_Files.sh` (files older than 10 days).

## Script

```shell
#!/bin/sh
# Version:      1.0
# Date:         2026-12-15
# Test Run:     2026-12-15 Mudi GL-E750
# Developper:   Nenad(a)dragic(.)com

# Stien til dit SD-kort
BASE_PATH="/mnt/sda1/DCIM"

# Tjek om stien findes
if [ ! -d "$BASE_PATH" ]; then
    echo "Fejl: $BASE_PATH blev ikke fundet. Er SD-kortet monteret?"
    exit 1
fi

# Mapper der skal tømmes
TARGETS="Photo Movie Movie/RO Movie/Parking"

for dir in $TARGETS; do
    CURRENT_DIR="$BASE_PATH/$dir"
    
    if [ -d "$CURRENT_DIR" ]; then
        echo "Sletter filer i: $dir..."
        # 'find' er mere effektiv end 'rm *.*'
        # Vi sletter kun filer (-type f) for at beholde mappestrukturen
        find "$CURRENT_DIR" -maxdepth 1 -type f -delete 2>/dev/null || find "$CURRENT_DIR" -maxdepth 1 -type f -exec rm -f {} +
    else
        echo "Spring over: $dir (mappen findes ikke)"
    fi
done

echo "Rengøring fuldført!"
```
