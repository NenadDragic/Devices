# Synology Scripts Overview

An index of the scripts in this folder and their documentation. Each script has a matching `.md` file (same base name) describing usage, configuration, step-by-step behavior, and notable gotchas. These are Synology NAS Task Scheduler scripts.

---

## Backup & Copy

| Script | Doc | Summary |
| --- | --- | --- |
| `USB_Copy_Clean_Delete_Dryrun.sh`, `USB_Copy_Clean_Delete_Run.sh` | [USB_Copy_Clean_Delete.md](USB_Copy_Clean_Delete.md) | Wrappers for the two DSM tasks (one per `MODE`): set `MODE`, `KEEP=3`, `LOG_DAYS=0`, `NOPRUNE` and calls `/volume1/root-scripts/USB_Copy_Clean_Delete.sh` (in [`root-scripts/`](root-scripts/Overview.md)). Holds a `Dryrun` block and a `Run` block - run as-is, it does both back-to-back. |
| `Hent - GPS-logs.sh` | [Hent - GPS-logs.md](Hent%20-%20GPS-logs.md) | Fetches the GPS monitor logs from `10.0.0.149` with `rsync` (new and changed files only), lists the fetched files and the CSV folder. Exits 1 on error. Replaces `Copy GPS log files.sh` (now in `Old/`). |
| `Zip Muddi-E750.sh` | [Zip Muddi-E750.md](Zip%20Muddi-E750.md) | Runs `/volume1/root-scripts/Zip-Folders.sh -s`: packs each router backup folder in `NetBackup/Muddi-E750` to `<YYYY-MM-DD>.zip`, tests it and deletes the folder. Daily 09:00 as `root`. |
| `Hent - Loppe.sh` | [Hent - Loppe.md](Hent%20-%20Loppe.md) | **Not set up in DSM - Loppe is paused since 2026-12-08.** Fetches the `Loppe` folder from `10.0.0.215` with `rsync` (new and changed files only), then prints `status.txt` and the fetched files. Exits 1 on error. Replaces `Loppe files Copy.sh` and `Loppe Status.sh` (both in `Old/`). |

## Cleanup: Combined jobs

| Script | Doc | Summary |
| --- | --- | --- |
| `Oprydning - Find.sh` | [Oprydning - Find.md](Oprydning%20-%20Find.md) | Runs `/volume1/root-scripts/Oprydning.sh` with `MODE=find`: one scan of `/volume1/Dragic` that reports `.bak`, `.tmp`, `Thumbs.db`, `~` files, CORRUPT/INVALID files and names with double spaces, and shows disk usage. Changes nothing. Replaces the separate Find scripts, now in `Old/`. |
| `Oprydning - Delete.sh` | [Oprydning - Delete.md](Oprydning%20-%20Delete.md) | Runs the same `Oprydning.sh` with `MODE=clean`: deletes `.bak`, `.tmp`, `Thumbs.db` and `~` files older than 24 hours and collapses double spaces in names (regardless of age). Replaces the separate Delete scripts, now in `Old/`. |
| `Oprydning - DashCam.sh` | [Oprydning - DashCam.md](Oprydning%20-%20DashCam.md) | Weekly DashCam job: deletes files older than 30 days, shows file counts and sizes per folder, and shows the hours the DashCam was on and what the router deleted in the last 7 days. Replaces six DashCam jobs, now in `Old/`. |

---

## Notes

- **User:** the scripts are run by DSM's Task Scheduler, and the user is chosen per task there. None of the scripts has its own root check or calls `sudo`. `Oprydning - Find.sh` and `Oprydning - Delete.sh` read and change the whole `Dragic` share; `USB_Copy_Clean_Delete.sh` must run as `root` (the called script checks it). `Oprydning - DashCam.sh` runs as the user `DashCam`, and the `Hent` scripts run as `ElBosso` (they use ElBosso's SSH key).
- **Destructive/irreversible scripts:** `Oprydning - Delete.sh` (`MODE=clean`, deletes junk files with `rm` and renames names with double spaces), `Oprydning - DashCam.sh` (deletes files older than 30 days), `USB_Copy_Clean_Delete_Run.sh` (in `Run` mode the called script removes files from the USB disk after copying and deletes old backups). `Zip Muddi-E750.sh` deletes each router backup folder after zipping it.
- **`root-scripts/`:** `Oprydning - Find.sh`, `Oprydning - Delete.sh`, `USB_Copy_Clean_Delete_Dryrun.sh`/`_Run.sh` and `Zip Muddi-E750.sh` are only the DSM task commands. The scripts they call, `Oprydning.sh` and `USB_Copy_Clean_Delete.sh`, are in [root-scripts/](root-scripts/) and indexed in [root-scripts/Overview.md](root-scripts/Overview.md). Copy them to `/volume1/root-scripts/` on the NAS after a change.
- **NAS and git can differ:** `nas-dss-check.sh` in the `Linux-Scripts` repository compares a DSM export with this folder.
- **`Old/`:** scripts that are no longer scheduled, or that were replaced by the jobs above, live in [Old/](Old/) and are indexed in [Old/Overview.md](Old/Overview.md).
