# FileCount - SFTP - DashCam

Counts the number of files in each DashCam directory and prints the results to the console.

## Command

```bash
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
```

## Usage

```bash
bash "FileCount - SFTP - DashCam.sh"
```

> **Note:** Counts only regular, non-hidden files directly in each directory. Subdirectories are not counted, so `RO` and `Parking` are not part of the `Movie` count. Uses `find -printf`, which requires GNU find.
