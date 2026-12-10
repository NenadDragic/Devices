# SD Card File Count - Count_Files_SD.sh

This script prints a status report for the router's SD card: photo/video counts by folder, disk usage, and the WWAN0 network interface's IP address(es).

## How it works

1. Prints a header and the router's `uptime`.
2. Counts files in `/mnt/sda1/DCIM/Photo`, `/mnt/sda1/DCIM/Movie`, `/mnt/sda1/DCIM/Movie/RO`, and `/mnt/sda1/DCIM/Movie/Parking` with `find <folder> -maxdepth 1 -type f | wc -l`, printing each count. Only regular files directly in each folder are counted (subfolders such as `RO` and `Parking` are not included in the `Movie` count).
3. Prints disk usage via `df -h`.
4. Prints the `wwan0` interface's addresses via `ip address show` (the `grep 'inet'` matches both `inet` (IPv4) and `inet6` lines).

## Usage

Run this script on the GL.iNet router to get a quick overview of the DashCam SD card contents and connectivity status.

```shell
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
```
