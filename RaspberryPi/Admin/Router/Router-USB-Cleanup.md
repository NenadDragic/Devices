# Router-USB-Cleanup

Deletes DashCam files older than 30 days from Admin's USB disk (`/media/admina/ED7E-EEF2`). `Router-USB-Pictures.sh` and `Router-USB-Movie-RO.sh` copy from the router with `rsync` without `--delete`, so without this job the USB disk would grow forever. 30 days matches the NAS task *Oprydning - DashCam*, which cleans `/volume1/DashCam` the same way.

## Retention chain

| Where | Kept | Cleaned by |
| --- | --- | --- |
| Router `/mnt/sda1/DCIM` | 10 days | `Delete_10Days_Old_Files.sh` on the router (hourly) |
| NAS `/volume1/DashCam` | 30 days (+ up to a week) | DSM task *Oprydning - DashCam* (Saturday 23:50) |
| Admin USB disk `Photo`, `Movie/RO` | 30 days | this script (daily 03:30) |

## Usage

```bash
sh Router-USB-Cleanup.sh              # delete
sh Router-USB-Cleanup.sh -n           # dry run: list what would be deleted
KEEP_DAYS=60 sh Router-USB-Cleanup.sh # other limit
```

## How it works

1. Checks that `KEEP_DAYS` is a whole number of at least 1 (exit `2` otherwise).
2. Takes the lock file `/tmp/Router-USB-Cleanup.lock` (exit `1` if it exists).
3. The USB disk is a systemd automount, so the folder always exists. The script touches it to trigger the mount and then checks with `findmnt` that an `exfat` file system is mounted there. If not, it logs `USB-disken er ikke monteret` and exits `1` without deleting anything.
4. In `Photo` and `Movie/RO` only, finds files whose modification time is more than `KEEP_DAYS * 1440` minutes old and deletes them one by one (`rm -f --`, names with spaces are safe). `rsync -a` keeps the router's mtime, so the age is the recording time.
5. Logs every deleted file, a count per folder, the total and the free space.

Everything else on the USB disk is left alone.

## Crontab

```cron
30 3 * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-USB-Cleanup.sh >> /var/log/Router-USB-Cleanup_job.log 2>&1
```

The log is rotated by `/etc/logrotate.d/admin-jobs` (`/var/log/*_job.log`).

`/var/log` belongs to root, so `admina` cannot create the log file itself; without it the cron redirect fails and the job does not run. Create it once before adding the cron line:

```bash
sudo install -o admina -g admina -m 644 /dev/null /var/log/Router-USB-Cleanup_job.log
```

## Notes

- **Destructive:** deleted files are gone; the NAS keeps its own copies for 30 days.
- **Tested 2026-12-09 on Admin:** backdated test files in `Photo` (with a space in the name) and `Movie/RO` were listed by `-n` and deleted by a real run; a new file in `Photo` and a backdated file in the root of the USB disk were kept; `KEEP_DAYS=abc` exited `2`. The "not mounted" branch was not tested (the disk was not unplugged).
