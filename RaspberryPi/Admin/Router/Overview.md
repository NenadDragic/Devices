# Router Overview

Scripts on the Raspberry Pi `admin` that pull files from the GL.iNet travel router (Mudi E750, `root@192.168.3.4`) over SSH with `rsync`: dash-cam photos and videos, the router's own status files, and a weekly copy of the router's `/root`. They run from the crontab of the user `admina`.

The scripts on the router itself (that write the files fetched here) are in [Router/GliNet](../../../Router/GliNet/).

---

All scripts in this folder use the same template:

1. If the lock file `/tmp/rsync_job_<name>.lock` exists, print "Tidligere kørsel er stadig aktiv. Afslutter." and exit 1.
2. Create the lock file and run one `rsync -avz --update` from the router.
3. Print whether rsync succeeded, remove the lock file and exit 0 (also when rsync failed).

| Script | Cron (admina) | Source on router | Destination on `admin` |
| --- | --- | --- | --- |
| `Router-NAS-Pictures.sh` | `*/2 * * * *` | `/mnt/sda1/DCIM/Photo/` | `/mnt/DashCam/Photo` |
| `Router-USB-Pictures.sh` | `*/2 * * * *` | `/mnt/sda1/DCIM/Photo/` | `/media/admina/ED7E-EEF2/Photo` |
| `Router-NAS-Movie-RO.sh` | `*/5 * * * *` | `/mnt/sda1/DCIM/Movie/RO` | `/mnt/DashCam/Movie` |
| `Router-USB-Movie-RO.sh` | `*/5 * * * *` | `/mnt/sda1/DCIM/Movie/RO` | `/media/admina/ED7E-EEF2/Movie` |
| `Router-File-Count-SD.sh` | `5 * * * *` | `/root/File-Count-SD` | `/mnt/DashCam` |
| `Router-File-Count-DashCam.sh` | `5 * * * *` | `/root/File-Count-DashCam` | `/mnt/DashCam` |
| `Router-File-Delete.sh` | `5 * * * *` | `/root/File-Delete` | `/mnt/DashCam` |
| `Backup_Router.sh` | `0 11 * * 7` | `/root/` | `/mnt/NetBackup/Muddi-E750/<YYYY-MM-DD>/root/` (`--mkpath`) |

`NotInUse/` holds earlier variants that are no longer in the crontab: all movies (`Router-*-Movie.sh`), parking-mode movies (`Router-*-Movie-Parking.sh`) and `TruncLog.sh` (empties `/var/log/R*.*` with `sudo truncate -s 0`).

## Crontab

```cron
*/2 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-NAS-Pictures.sh >> /var/log/Router-NAS-Pictures_job.log 2>&1
*/2 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-USB-Pictures.sh >> /var/log/Router-USB-Pictures_job.log 2>&1
*/5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-NAS-Movie-RO.sh >> /var/log/Router-NAS-Movie-RO_job.log 2>&1
*/5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-USB-Movie-RO.sh >> /var/log/Router-USB-Movie-RO_job.log 2>&1
0 11 * * 7 /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Backup_Router.sh >> /var/log/Backup_Router_job.log 2>&1
5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-File-Count-SD.sh >> /var/log/Router-File-Count-SD_job.log 2>&1
5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-File-Count-DashCam.sh >> /var/log/Router-File-Count-DashCam_job.log 2>&1
5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-File-Delete.sh >> /var/log/Router-File-Delete_job.log 2>&1
```

---

## Notes

- **Requirements:** an SSH key for `admina` that logs in to `root@192.168.3.4` without a password, the NAS shares mounted on `/mnt/DashCam` and `/mnt/NetBackup`, and the USB disk with UUID `ED7E-EEF2` mounted on `/media/admina/ED7E-EEF2`.
- **Not mounted = written to the SD card:** none of the scripts check that the destination is a mount point. If a NAS share is not mounted, rsync fills the empty folder `/mnt/DashCam` or `/mnt/NetBackup` on the Pi's own SD card. (When the USB disk is unplugged its folder under `/media/admina` normally disappears, so the USB jobs fail instead.)
- **Stale lock file:** if a run is killed (reboot, power loss) the lock file stays in `/tmp` and every later run exits at step 1. `/tmp` is normally emptied at boot; otherwise delete the file by hand.
- **Exit code:** always 0 after rsync has run, also when rsync failed. Check the `_job.log` files.
- The scripts are called with `/bin/sh`, although the shebang says bash. They contain nothing bash-specific.
- `Backup_Router.sh` also copies `/root/Adm/pw_nas.txt` from the router to the NAS backup.
