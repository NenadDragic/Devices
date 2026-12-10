# GliNet System Scripts Overview

An index of the scripts in this folder and their documentation. Each script has a matching `.md` file (same base name) describing usage, configuration, step-by-step behavior, and notable gotchas. These are OpenWrt/GL.iNet router system-maintenance scripts.

---

## Package Management

| Script | Doc | Summary |
| --- | --- | --- |
| `Install.sh` | [Install.md](Install.md) | Installs the base set of tools (`nano`, `git`, SFTP server, `sshpass`, `rsync`, `nmap`, `coreutils-nohup`) via `opkg`, then updates and upgrades all packages. |
| `Update.sh` | [Update.md](Update.md) | Refreshes the router's `opkg` package index (`opkg update`). |

## Backup

| Script | Doc | Summary |
| --- | --- | --- |
| `Crontab_Backup.sh` | [Crontab_Backup.md](Crontab_Backup.md) | POSIX `sh` script that saves each user's crontab to a timestamped file under `/root/Scripts/Crontab` (configurable), with options to target specific users, include system cron, prune old backups, and dry-run. |

## Access

| Script | Doc | Summary |
| --- | --- | --- |
| `auto-gate.sh` | [auto-gate.md](auto-gate.md) | SSH forced command for Admin's key (`/etc/dropbear/auto-gate.sh`): only read-only `rsync` pulls of `/root`, `/mnt/sda1/DCIM` and `/etc/config` from Admin's IP addresses; everything else is refused and logged. |

SSH is **key only** since 2026-12-10: `uci set dropbear.@dropbear[0].PasswordAuth=off` and `RootPasswordAuth=off` in `/etc/config/dropbear` (backup of the old file: `/etc/config/dropbear.bak-2026-12-10`). The keys in `/etc/dropbear/authorized_keys` are the Debian laptop, the iPhone, `lap-ubud-dev` and Admin's restricted `admin-auto` key. A new machine therefore needs its public key added by someone who already has access. If all keys are lost, turn password login back on in the web panel (LuCI → System → Administration → SSH Access → Password authentication) or with:

```sh
uci set dropbear.@dropbear[0].PasswordAuth=on; uci set dropbear.@dropbear[0].RootPasswordAuth=on; uci commit dropbear; /etc/init.d/dropbear restart
```

## Crontab

`crontab.txt` is a copy of the router's `/etc/crontabs/root` (updated 2026-12-09). Active jobs: `DashCam-Router-Pictures.sh` every 5 min, `DashCam-Router-Movie-RO.sh` every 10 min, `File-Count-SSH-Upload.sh` hourly (it also runs `Delete_10Days_Old_Files.sh`), and `sysupgrade -b /root/Backup/mudi-config.tar.gz` daily 11:50. `DashCam-Router-Movie.sh` and `DashCam-Router-Movie-Parking.sh` are kept as commented-out lines, to enable when needed. After editing the router's crontab, copy it here; to install this file on the router, copy it to `/etc/crontabs/root` and run `/etc/init.d/cron restart`.

---

## Notes

- **Root:** `Install.sh` and `Update.sh` check for root (`id -u`) and exit with `FEJL: Scriptet skal køres som root.` otherwise, since `opkg` needs it. `Crontab_Backup.sh` runs without root too, but then prints a warning (`ADVARSEL: kører ikke som root …`) to stderr, restricts itself to the current user's own crontab and skips system cron even if `-s` is passed.
- `Install.sh` contains commented-out `scp` commands referencing two different router IPs (`192.168.8.1` and `192.168.1.1`) as manual/reference steps — not executed by the script itself.
