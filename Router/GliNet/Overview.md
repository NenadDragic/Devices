# GliNet Scripts Overview

An index of the scripts in this folder and their documentation. Each script has a matching `.md` file (same base name) describing how it works, with a copy of the script itself. These are the scripts in use on the GL.iNet (OpenWrt) travel router that collects DashCam files and sends them to the NAS.

---

## DashCam Download

| Script | Doc | Summary |
| --- | --- | --- |
| `DashCam-Router-Movie-RO.sh` | [DashCam-Router-Movie-RO.md](DashCam-Router-Movie-RO.md) | Downloads new "RO" (protected/locked) DashCam video files from the DashCam's web-exposed `/DCIM/Movie/RO` folder to local storage, using a PID file to prevent overlapping runs. |
| `DashCam-Router-Movie.sh` | [DashCam-Router-Movie.md](DashCam-Router-Movie.md) | Off by default (turned on with `AllRecordingsEnable.sh`). Downloads the files directly in the DashCam's `/DCIM/Movie` listing (not those in the `RO`/`Parking` subfolders), with the same PID-file lock and `.dashcam-part` download as `DashCam-Router-Movie-RO.sh`. |
| `DashCam-Router-Movie-Parking.sh` | [DashCam-Router-Movie-Parking.md](DashCam-Router-Movie-Parking.md) | Off by default (turned on with `AllRecordingsEnable.sh`). Downloads the parking recordings from the DashCam's `/DCIM/Movie/Parking` listing, with the same PID-file lock and `.dashcam-part` download as `DashCam-Router-Movie-RO.sh`. |
| `DashCam-Router-Pictures.sh` | [DashCam-Router-Pictures.md](DashCam-Router-Pictures.md) | Downloads new photo files from the DashCam's web-exposed `/DCIM/Photo` folder to local storage, using a PID file to prevent overlapping runs. |

Uploading to the NAS is not done from the router: Admin pulls the photos, movies and `/root` (`RaspberryPi/Admin/Router/`). The old upload scripts `Backup.sh`, `Router-NAS-Movie-RO.sh` and `Router-NAS-Pictures.sh` were moved to [`NotInUse/`](NotInUse/Overview.md) on 2026-12-10.

## Counting, Reporting & Cleanup

| Script | Doc | Summary |
| --- | --- | --- |
| `File-Count-SSH-Upload.sh` | [File-Count-SSH-Upload.md](File-Count-SSH-Upload.md) | The router's hourly orchestration script (run every hour from cron): runs the SD card and DashCam file-count scripts and the old-file cleanup script, logs their output to daily text files in `/root/File-*`, which Admin pulls every hour (no upload from the router since v1.2). |
| `Count_Files_SD.sh` | [Count_Files_SD.md](Count_Files_SD.md) | Prints a status report for the router's SD card: photo/video counts by folder, disk usage, and the `wwan0` interface's IP address. |
| `Count_Files_DashCam.sh` | [Count_Files_DashCam.md](Count_Files_DashCam.md) | Queries the DashCam's web file listing over HTTP and prints a count of photos and videos in each folder. |
| `Delete_10Days_Old_Files.sh` | [Delete_10Days_Old_Files.md](Delete_10Days_Old_Files.md) | Cleans up old files on the router's SD card and log folders: DCIM files older than 10 days, and DashCam/log files older than 30 days. |

## Manual Tools

Run by hand on the router, not from cron. Added to git on 2026-12-09 (they were only on the router).

| Script | Doc | Summary |
| --- | --- | --- |
| `AllRecordingsEnable.sh` | [AllRecordingsEnable.md](AllRecordingsEnable.md) | Uncomments the `DashCam-Router-Movie.sh` and `-Movie-Parking.sh` crontab lines and restarts cron: download all recordings. |
| `AllRecordingsDisable.sh` | [AllRecordingsDisable.md](AllRecordingsDisable.md) | Comments the two lines out again (normal state). |
| `EmptySDCard.sh` | [EmptySDCard.md](EmptySDCard.md) | Deletes all files in the DCIM folders on the SD card. Destructive, no confirmation. |
| `SD_Card_Files.sh` | [SD_Card_Files.md](SD_Card_Files.md) | Lists the photos and RO videos on the SD card. |

## Subfolders

| Folder | Overview | What's there |
| --- | --- | --- |
| `System` | [Overview](System/Overview.md) | Package installation/update via `opkg` and crontab backup. |
| `NotInUse` | [Overview](NotInUse/Overview.md) | Working variants that are not wired into the active pipeline. |
| `Old` | [Overview](Old/Overview.md) | Deprecated or duplicate earlier versions, kept for reference. |

---

## Notes

- **Root:** the scripts run as `root` on the router, normally from cron (see `System/crontab.txt`). None has its own root check. None of the active scripts calls `sudo`.
- **No dependency check:** the router scripts do not use the shared `lib/require_tools.sh` (it lives in the Linux-Scripts repo and is not on the router). The extra tools they need (`sshpass`, `rsync`, `nmap`) are installed with `System/Install.sh`.
- **Destructive:** `Delete_10Days_Old_Files.sh` deletes files by age with no confirmation; `File-Count-SSH-Upload.sh` runs it every hour. (Until 2026-12-09 cron also ran it on its own daily at 02:00; that line was removed.)
- **Logs live in RAM and are cleared every night:** `/var/log` is `/tmp/log` (tmpfs, about 59 MB), and GL.iNet's scheduled reboot (`00 03 * * 0-6 reboot` in `/tmp/gl_crontabs`, set in the web panel) empties it at 03:00. The `*_job.log` files grow about 300 KB a day, so no log rotation is needed. Logs from before the last 03:00 are gone; the reports in `/root/File-*` are on the SD card and survive the reboot. (Checked 2026-12-09.)
- **Password handling:** the upload scripts read the NAS password from a file under `/root/Adm/` and pass it to `sshpass` through a named pipe at `/tmp/pw_pipe.<PID>` (one per run, so the scripts can overlap); the password itself is not in git.
- **Half-downloaded files:** the two `DashCam-Router-*.sh` download scripts fetch each file into `/mnt/sda1/.dashcam-part/` and move it into `DCIM` only when it is complete. Truncated files downloaded by earlier versions are not detected or repaired — compare file sizes with the camera if in doubt.
- **Delete log:** `Delete_10Days_Old_Files.sh` appends every deleted path to `/root/File-Delete/<date>.txt` (earlier versions overwrote the list).
- Comments and console output are partly in Danish.
