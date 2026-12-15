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
