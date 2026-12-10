# Count_Files_SD_router-2025

The version of `Count_Files_SD.sh` that ran on the router until 2026-12-10 (called every hour by `File-Count-SSH-Upload.sh`). It was never in git with this exact content.

It counted files with `ls -l <dir> | wc -l`. Busybox `ls -l` prints no `total` line, so files were counted correctly, but subfolders were counted as files too: `Movie` always showed at least 2 (its subfolders `RO` and `Parking`; on 2026-12-10 it showed `Movie: 2` with no movie files in it, v1.1 shows `Movie: 0`). v1.1 in the parent folder counts only files with `find <dir> -maxdepth 1 -type f`.

See [`../Count_Files_SD.md`](../Count_Files_SD.md) for what the script does.
