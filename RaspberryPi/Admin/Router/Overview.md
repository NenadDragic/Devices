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
| `Backup_Router.sh` | `0 11 * * 7` | `/root/` and `/etc/config/` | `/mnt/NetBackup/Muddi-E750/<YYYY-MM-DD>/root/` and `.../etc-config/` (`--mkpath`) |

`Router-USB-Cleanup.sh` does not follow the template: it pulls nothing, but deletes files older than 30 days on the USB disk, because the copy jobs never delete (no `--delete`). See [Router-USB-Cleanup.md](Router-USB-Cleanup.md).

| Script | Cron (admina) | Folders | Keeps |
| --- | --- | --- | --- |
| `Router-USB-Cleanup.sh` | `30 3 * * *` | `/media/admina/ED7E-EEF2/Photo`, `.../Movie/RO` | 30 days (same as the NAS task *Oprydning - DashCam*) |

`NotInUse/` holds earlier variants that are no longer in the crontab: all movies (`Router-*-Movie.sh`), parking-mode movies (`Router-*-Movie-Parking.sh`) and `TruncLog.sh` (empties `/var/log/R*.*` with `sudo truncate -s 0`).

## Crontab

```cron
*/2 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-NAS-Pictures.sh >> /var/log/Router-NAS-Pictures_job.log 2>&1
*/2 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-USB-Pictures.sh >> /var/log/Router-USB-Pictures_job.log 2>&1
*/5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-NAS-Movie-RO.sh >> /var/log/Router-NAS-Movie-RO_job.log 2>&1
*/5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-USB-Movie-RO.sh >> /var/log/Router-USB-Movie-RO_job.log 2>&1
0 11 * * 7 /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Backup_Router.sh >> /var/log/Backup_Router_job.log 2>&1
30 3 * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-USB-Cleanup.sh >> /var/log/Router-USB-Cleanup_job.log 2>&1
5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-File-Count-SD.sh >> /var/log/Router-File-Count-SD_job.log 2>&1
5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-File-Count-DashCam.sh >> /var/log/Router-File-Count-DashCam_job.log 2>&1
5 * * * * /bin/sh /home/admina/git/Devices/RaspberryPi/Admin/Router/Router-File-Delete.sh >> /var/log/Router-File-Delete_job.log 2>&1
```

---

## Notes

- **Requirements:** an SSH key for `admina` that logs in to `root@192.168.3.4` without a password, the NAS shares mounted on `/mnt/DashCam` and `/mnt/NetBackup`, and the USB disk with UUID `ED7E-EEF2` mounted on `/media/admina/ED7E-EEF2`.
- **Copies, not mirrors:** the copy jobs use `rsync --update` without `--delete`, so files the router deletes after 10 days stay on the NAS and the USB disk. The NAS share is cleaned after 30 days by the DSM task *Oprydning - DashCam*, the USB disk by `Router-USB-Cleanup.sh`.
- **Not mounted = written to the SD card:** none of the copy scripts except `Backup_Router.sh` check that the destination is a mount point. `Backup_Router.sh` (v1.1) stops with an error if `/mnt/NetBackup` is not mounted. If a NAS share is not mounted, rsync fills the empty folder `/mnt/DashCam` or `/mnt/NetBackup` on the Pi's own SD card. (When the USB disk is unplugged its folder under `/media/admina` normally disappears, so the USB jobs fail instead.)
- **Stale lock file:** if a run is killed (reboot, power loss) the lock file stays in `/tmp` and every later run exits at step 1. `/tmp` is normally emptied at boot; otherwise delete the file by hand.
- **Exit code:** always 0 after rsync has run, also when rsync failed. Check the `_job.log` files. Exception: `Backup_Router.sh` (v1.1) exits 1 if the NAS is not mounted or either rsync failed.
- The scripts are called with `/bin/sh`, although the shebang says bash. They contain nothing bash-specific.
- `Backup_Router.sh` also copies `/root/Adm/pw_nas.txt` from the router to the NAS backup.
- `Backup_Router.sh` copies `/etc/config/` (since 2026-12-09): every UCI setting of the router (WiFi, WireGuard/OpenVPN, firewall, network, GL.iNet settings), about 54 files. It includes WiFi passwords and VPN private keys, so the NAS backup is sensitive. To restore one setting, copy the file back to `/etc/config/` on the router and run `/etc/init.d/<service> restart` (or reboot); for a full restore the GL.iNet web panel's Backup/Restore is the safer path.
- **Router side:** `admina`'s key on the router is restricted with `command="/etc/dropbear/auto-gate.sh"` in `/etc/dropbear/authorized_keys`. The gate only accepts Admin's IP addresses and `rsync --server --sender` (read-only pull) of `/root`, `/mnt/sda1/DCIM` and `/etc/config`; everything else is refused and logged (`logread | grep auto-gate`). It is listed in `/etc/sysupgrade.conf`, so it survives a firmware upgrade. `/etc/config` was added on 2026-12-09 (backup of the old gate: `auto-gate.sh.bak-2026-12-09` on the router). The gate script itself is not in this repo.
