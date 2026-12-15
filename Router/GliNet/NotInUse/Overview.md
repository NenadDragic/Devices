# GliNet NotInUse Scripts Overview

An index of the scripts in this folder and their documentation. Each script has a matching `.md` file (same base name) describing how it works, with a copy of the script itself. These GL.iNet router scripts work but are not wired into the active pipeline in the parent [`GliNet`](../Overview.md) folder; they are kept for potential future use.

---

## DashCam Download

| Script | Doc | Summary |
| --- | --- | --- |
| `DashCam-Router-Movie.sh` | [DashCam-Router-Movie.md](DashCam-Router-Movie.md) | Downloads the files directly in the DashCam's `/DCIM/Movie` listing (not those in the `RO`/`Parking` subfolders), with the same PID-file lock and `.dashcam-part` download as the active `DashCam-Router-Movie-RO.sh`. Turned on by `AllRecordingsEnable.sh`. |
| `DashCam-Router-Movie-Parking.sh` | [DashCam-Router-Movie-Parking.md](DashCam-Router-Movie-Parking.md) | Downloads the parking recordings from the DashCam's `/DCIM/Movie/Parking` listing, with the same PID-file lock and `.dashcam-part` download as the active `DashCam-Router-Movie-RO.sh`. Turned on by `AllRecordingsEnable.sh`. |

## Upload to NAS

| Script | Doc | Summary |
| --- | --- | --- |
| `Router-NAS-Movie.sh` | [Router-NAS-Movie.md](Router-NAS-Movie.md) | Revised variant of `Old/Router-NAS-Movie_Old.sh` that passes the NAS password through a named pipe over SSH instead of a plaintext `sshpass -f` file. |
| `Router-NAS-Movie-Parking.sh` | [Router-NAS-Movie-Parking.md](Router-NAS-Movie-Parking.md) | Revised variant of `Old/Router-NAS-Movie-Parking_Old.sh` that passes the NAS password through a named pipe over SSH instead of a plaintext `sshpass -f` file. |
| `Backup_IP.sh` | [Backup_IP.md](Backup_IP.md) | Revised variant of `Old/Backup_IP_Old.sh` that targets the NAS module path `NetBackup/Muddi-E750/...`; the active `Backup.sh` addresses the NAS by hostname instead. |
| `Router-NAS-Movie-RO.sh` | [Router-NAS-Movie-RO.md](Router-NAS-Movie-RO.md) | Not run on the router since Admin pulls the files (`RaspberryPi/Admin/Router/Router-NAS-*.sh`, `Backup_Router.sh`); moved here 2026-12-10. Rsyncs the locally stored "RO" DashCam video files from the router's SD card to the NAS backup share. |
| `Router-NAS-Pictures.sh` | [Router-NAS-Pictures.md](Router-NAS-Pictures.md) | Not run on the router since Admin pulls the files (`RaspberryPi/Admin/Router/Router-NAS-*.sh`, `Backup_Router.sh`); moved here 2026-12-10. Rsyncs the locally stored DashCam photos from the router's SD card to the NAS backup share. |
| `Backup.sh` | [Backup.md](Backup.md) | Not run on the router since Admin pulls the files (`RaspberryPi/Admin/Router/Router-NAS-*.sh`, `Backup_Router.sh`); moved here 2026-12-10. Rsyncs the router's home directory to a date-stamped folder on the NAS backup share. |

---

## Notes

- **Root:** written to run as `root` on the router. None has its own root check; `Backup_IP.sh`, `Backup.sh` and all `Router-NAS-*.sh` call `sudo` for `sshpass`/`rsync`.
- The two download scripts can overlap with themselves less safely than the active ones: their duplicate-run check greps `ps` output instead of using a PID file.
