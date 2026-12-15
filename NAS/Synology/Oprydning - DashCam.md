# Oprydning - DashCam

Weekly DashCam cleanup and report in one job. Replaces six separate jobs: `Delete FTP DashCam 30 over days.sh`, `Disk Used size - DashCam.sh`, `FileCount - SFTP - DashCam.sh`, `FileCount - Router - DashCam.sh`, `FileCount - Router - SD.sh` and `FileDelete - Router - DashCam.sh`. Runs as the user `DashCam`.

## Steps

1. **Delete old recordings** - deletes all files under `/volume1/DashCam` older than `KEEP_DAYS`, skipping only `#recycle` and any folder in `PROTECT`, and prints how many files and how much space was freed. This includes old files in `@eaDir` and in the router report folders (`REPORTS`).
2. **Content** - prints the file count and size of each folder in `FOLDERS`, plus the total size of the share (without `#recycle` and `@eaDir`). Counts and sizes cover only the folder's own files, not subfolders - `Movie` does not include `Movie/RO` or `Movie/Parking`.
3. **DashCam on** - one line per hour from the last `REPORT_DAYS` days in which the DashCam answered (at least one count above 0): the DashCam's photo/movie/RO/parking counts from `File-Count-DashCam`, plus the router SD card's photo and RO counts and used space from the matching hourly block in `File-Count-SD`. Days with reports but no hour with the DashCam on are listed as `Slukket hele dagen`; days with no report file at all get `ADVARSEL: ingen rapport fra routeren`.
4. **Deleted on the router** - one line per day from `File-Delete` on which the router deleted anything: DashCam files in `DCIM` and old report files, summed over the day's hourly runs. `Intet slettet` if nothing was deleted.

Up to v1.0, step 3 printed the whole report files (24 blocks a day for each of the three folders), which made the mail around 2,000 lines long.

### Reading the router reports

The router's `File-Count-SSH-Upload.sh` writes one block per hourly run into each of the three day files. The line `Additional data added on <time>` comes **before** the block it belongs to, and the first block of a day has no time stamp. Each run writes one block to every file, so block *k* in the DashCam file belongs to block *k* in the SD file; the time is taken from the SD block's `Uptime` line (or from the DashCam file's time stamp if the SD file is missing).

## Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `ROOT` | `/volume1/DashCam` | DashCam share |
| `KEEP_DAYS` | `30` | Delete files older than this |
| `REPORT_DAYS` | `7` | Summarise router reports from this many days, today included (job runs weekly) |
| `FOLDERS` | `Photo Movie Movie/RO Movie/Parking` | Folders that are counted |
| `COUNT_DASHCAM` | `File-Count-DashCam` | Router reports with DashCam counts |
| `COUNT_SD` | `File-Count-SD` | Router reports with the router SD card's status |
| `DELETE_LOG` | `File-Delete` | Router reports from the router's cleanup |
| `PROTECT` | *(empty)* | Folders that are never deleted from, e.g. `(Movie/RO)` |

## Usage

```bash
bash "Oprydning - DashCam.sh"
```

Step 1 deletes files permanently (`rm`, not the recycle bin). Add folders to `PROTECT` to keep their recordings.
