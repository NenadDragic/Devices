#!/bin/bash
# Version:      1.0
# Date:         2026-03-26
# Test Run:     2026-03-29
# Developper:   Nenad(a)dragic(.)com

files_count=0

echo '********************************************'
echo '** NAS - NAS ** NAS - NAS ** NAS - NAS **'
echo '********************************************'
echo ""

files_count=$(find /volume1/DashCam/Photo -mindepth 1 -maxdepth 1 -type f ! -name '.*' -printf '.' | wc -c)
echo "Photos: $files_count"

files_count=$(find /volume1/DashCam/Movie -mindepth 1 -maxdepth 1 -type f ! -name '.*' -printf '.' | wc -c)
echo "Movie: $files_count"

files_count=$(find /volume1/DashCam/Movie/RO -mindepth 1 -maxdepth 1 -type f ! -name '.*' -printf '.' | wc -c)
echo "Movie RO: $files_count"

files_count=$(find /volume1/DashCam/Movie/Parking -mindepth 1 -maxdepth 1 -type f ! -name '.*' -printf '.' | wc -c)
echo "Movie Parking: $files_count"

echo ""
echo '********************************************'
echo '** NAS - NAS ** NAS - NAS ** NAS - NAS **'
echo '********************************************'
