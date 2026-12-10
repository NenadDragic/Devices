#!/bin/bash
# Version:      1.1
# Date:         2026-12-10
# Test Run:     2026-12-10 Mudi GL-E750
# Developper:   Nenad(a)dragic(.)com
#
# v1.1 (2026-12-10): Tæller kun filer (find -type f). Før talte ls -l | wc -l også
#                    undermapperne med (Movie viste 2 for mapperne RO og Parking, selv om den var tom).

files_count=0

echo '*****************************************'
echo '** SD kort - Router ** SD kort - Router **'
echo '*****************************************'
echo ""
echo "Uptime: $(uptime)"
echo ""

files_count=$(find /mnt/sda1/DCIM/Photo -maxdepth 1 -type f | wc -l)
echo "Photos: $files_count"

files_count=$(find /mnt/sda1/DCIM/Movie -maxdepth 1 -type f | wc -l)
echo "Movie: $files_count"

files_count=$(find /mnt/sda1/DCIM/Movie/RO -maxdepth 1 -type f | wc -l)
echo "Movie RO: $files_count" 

files_count=$(find /mnt/sda1/DCIM/Movie/Parking -maxdepth 1 -type f | wc -l)
echo "Movie Parking: $files_count"

echo ""
echo "Disk Info:"
df -h
echo ""
echo "WWAN0:"
ip address show wwan0 | grep 'inet'
echo ""
echo '*****************************************'
echo '** SD kort - Router ** SD kort - Router **'
echo '*****************************************'
