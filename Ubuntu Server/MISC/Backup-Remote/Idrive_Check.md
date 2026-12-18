# Idrive_Check

Nightly check that IDrive's scheduled backup on `misc` really covered everything. It catches runs that end with **Success** while files were silently skipped – which happened on 2026-12-18 (see [Background](#background-2026-12-18)).

Three checks against the latest scheduled run:

1. **The run itself:** a scheduled run exists, is finished, has status `Success` and is not older than `MAX_AGE_H`.
2. **File count:** IDrive's *Files considered for backup* is compared with an independent `find` count of the backup set – only files that existed when the run started (ctime ≤ start), with the same excludes as IDrive. A difference above `TOLERANCE` is an alarm, with a per-folder breakdown.
3. **New files:** files that appeared or changed between the previous and the latest scheduled run must show up in an IDrive log since the previous run. Missing ones are listed as a warning.

The backup set, excludes and the hidden-files setting are read from the header of IDrive's own log, so the check follows changes to the backup set.

---

## Usage

Run as the user `misc` (the same user as the IDrive profile), **not with `sudo`**:

```bash
Idrive_Check.sh            # check the latest scheduled run (waits up to 6 h if it is still running)
Idrive_Check.sh --no-wait  # same, without waiting – for manual runs
```

Normally it runs from systemd: `idrive-check.timer` starts `idrive-check.service` every morning at 06:30. The service runs the script straight from the git clone on `misc`.

Output:

- The report goes to stdout (the journal when run by systemd: `journalctl -u idrive-check`).
- The last report is saved in `last.txt` and a one-line summary is appended to `history.log` in `/var/lib/idrive-check/` (systemd) or `~/.local/state/idrive-check/` (manual run).
- A mail is sent on `ADVARSEL`, `ALARM` and `FEJL` when `MAIL_TO` is set (also on `OK` with `MAIL_ON_OK=1`).
- A non-zero exit code marks the systemd unit as failed (`systemctl --failed`).

Prerequisites:

- **IDrive for Linux** in `/opt/IDriveForLinux` with a scheduled backup for `misc`. The logs in `$IDRIVE_PROFILE/Backup/$BACKUP_SET/LOGS` must be readable by `misc`.
- The NAS shares mounted by [`Nas_Mount.sh`](Nas_Mount.md). A share that is not mounted (only `autofs`) is reported as an alarm and skipped.
- GNU `find` (`%C@`, ctime), `findmnt` (`util-linux`), `awk`, `comm`, `sort` – all part of a normal Ubuntu install.
- For mail: `msmtp-mta` and `~misc/.msmtprc` (see [Mail](#mail-msmtp)).

### Configuration

Set variables for the service in `/etc/default/idrive-check` (`KEY=value` lines, not in git). For a manual run, set them on the command line, e.g. `MAIL_TO=<address> Idrive_Check.sh --no-wait`.

| Variable | Default | Description |
| --- | --- | --- |
| `IDRIVE_PROFILE` | `/opt/IDriveForLinux/idriveIt/user_profile/misc/famdragic@gmail.com` | IDrive profile folder |
| `BACKUP_SET` | `DefaultBackupSet` | Backup set whose logs are read |
| `TOLERANCE` | `10` | Allowed difference in file count before `ALARM`. First guess – tune it from `history.log`. |
| `MAX_AGE_H` | `26` | Latest scheduled run must have started within this many hours |
| `WAIT_MAX_MIN` / `WAIT_STEP_MIN` | `360` / `15` | Wait for a run that is still `Running`, and how often to look again. `--no-wait` sets the wait to 0. |
| `MAX_LIST` | `30` | Max file names listed in the report |
| `MAIL_TO` | empty | Mail recipient. Empty = no mail. Needs a working `sendmail`. |
| `MAIL_ON_OK` | `0` | `1` = also mail when everything is OK |
| `STATE_DIR` | `$STATE_DIRECTORY`, else `~/.local/state/idrive-check` | `last.txt` and `history.log` |

### Install on `misc`

The units live next to the script in this folder.

```bash
cd ~/git/Devices && git pull
cd "Ubuntu Server/MISC/Backup-Remote"
echo 'MAIL_TO=<address>' | sudo tee /etc/default/idrive-check
sudo install -m 644 idrive-check.service idrive-check.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now idrive-check.timer
systemctl list-timers --no-pager idrive-check.timer
```

Test: `MAIL_TO=<address> bash Idrive_Check.sh --no-wait` (10–30 minutes because of the `find` over SMB).

### Mail (msmtp)

`misc` sends mail through Gmail with its own app password (one app password per machine, so one can be revoked alone):

1. `sudo apt install msmtp-mta` (provides `sendmail`). The package asks about AppArmor support. With it enabled, msmtp may only use the paths its profile allows; if sending fails with *Permission denied*, drop the `logfile` line or turn AppArmor off with `sudo dpkg-reconfigure msmtp`.
2. `~misc/.msmtprc` with `host smtp.gmail.com`, `port 587`, `auth on`, `tls on`, `from`/`user` = the Gmail address, `password` = the app password, `logfile ~/.msmtp.log`.
3. `chmod 600 ~/.msmtprc` – msmtp refuses the file otherwise (exit 78).
4. Test: `printf 'Subject: Test fra misc\n\nVirker.\n' | msmtp <address>`

Only programs running as `misc` can send. Root and cron jobs for other users cannot.

---

## What the Script Does

### 1. Latest scheduled run

IDrive names its logs `<epoch>_<Status>_<Scheduled|Manual>`. The script takes the newest `*_Scheduled` log. If it is `Running`, it waits (see `WAIT_MAX_MIN`). Status `Success` is OK, `Success*` is a warning, anything else (`Failure`, `Canceled`, `Skipped`) is an alarm. A run older than `MAX_AGE_H` is an alarm (the scheduler may have stopped). From the log's `[SUMMARY:]` it reads *Files considered*, *backed up now*, *already present* and *failed*; failed files > 0 is a warning.

### 2. Independent file count

For each folder in the backup set (from the log header, `[Directories]`/`[Files]`):

- Triggers the automount with `ls` and checks with `findmnt` that the folder is really mounted.
- Runs one `find` with the same excludes as IDrive: user and propagated excludes (full paths as `-path`, partial names as `-path '*name*'`) and hidden files if IDrive excludes them.
- Counts regular files with ctime ≤ the run's start time. Files changed after the start are left out, so files added during the day do not cause false alarms.
- Shows IDrive's own per-folder number from `traceLog.txt` (`sync files under dir '…': N`) next to the `find` count, if the trace log is readable. **Treat it as a hint, not a count.** It is written at the start of a run, before new files are found and uploaded, and what it counts is not known. For `NetBackup` it matched the 2026-12-18 fault exactly (15 vs 167 files). For `DashCam` it stayed at 126 on the evening of 2026-12-18, while the same run found and uploaded three new files.

`find` count − IDrive count > `TOLERANCE` is an alarm. IDrive counting more than `find` (by more than `TOLERANCE`) is a warning – usually an exclude that was not read correctly.

### 3. New files must appear in a log

The same `find` collects files with ctime between the previous and the latest scheduled run's start. Each must appear as `[path]` in some IDrive log (any type) since the previous run. Missing files are listed (up to `MAX_LIST`).

### Exit codes

| Code | Status | Meaning |
| --- | --- | --- |
| `0` | `OK` | All checks passed |
| `1` | `ADVARSEL` | Warning: run still running, `Success*`, failed files, IDrive counted more than `find`, or new files without a log entry |
| `2` | `ALARM` | Run too old or not `Success`, IDrive skipped files, a share not mounted |
| `3` | `FEJL` | The check could not run: logs unreadable, no scheduled runs, or the log format was not recognised |

---

## Background: 2026-12-18

- **Symptom:** `lap-debd-daily-lap/2026-12-17.gz` (27 GB) was not in IDrive, although every run ended with `Success` and `Files failed: 0`.
- **Finding:** from the scheduled run at 00:01 on 2026-12-18 at the latest, IDrive (3.17.3) no longer scanned `NetBackup/Log/` and `NetBackup/lap-debd-daily-lap/`. `traceLog.txt` said `sync files under dir '/mnt/nas/NetBackup': 15` while the folder held 167 files (148 in `Log`, 4 in `lap-debd-daily-lap`). `find` counted 429,789 files in the backup set, IDrive 429,635. New files in those two folders were never uploaded. The last upload from `NetBackup` was on 2026-12-14.
- **Fix:** `/mnt/nas/NetBackup/` was removed from the backup set (`idrive -e`), saved, and added again. The next run considered 429,789 files and uploaded the six missing files, including `2026-12-17.gz`.
- **Cause:** unknown. Ruled out by tests: permissions, the mount (all shares mounted the same way), file size and the file's timestamp (a `touch` did not help). No state left behind by the run cancelled on 2026-12-17 was found. The two skipped folders are the ones the laptop backup writes to; on 2026-12-17 it created and then deleted a directory with ~356,000 objects in `lap-debd-daily-lap` (rsync, then archived to `.gz`). That is a suspicion, not proven.
- **If it happens again:** this check raises an alarm the next morning. Same fix: remove the folder from the backup set (`idrive -e`), save, add it again, save, and run `idrive -b`. Only the missing files are uploaded; files already in IDrive are not sent again (seen for `NetBackup`: 6 files uploaded out of ~218 GB).
- **DashCam:** new files in `DashCam` subfolders (`File-Count-*/2026-12-18.txt`, created 10:00) were not picked up by the manual runs during the day. In the evening `/mnt/nas/DashCam/` was removed from and added to the backup set the same way, and the next run uploaded them. After that IDrive considered 429,789 files – the expected count once the three test files from the day were deleted.
- **Check verified:** run by hand on the evening of 2026-12-18 against the scheduled run at 00:01, `Idrive_Check.sh` gave `ALARM`: 150 files fewer than `find`, with `NetBackup` at 164 (`find`) against 15 (IDrive trace).

---

## Notes

- `TOLERANCE` is a first guess. `history.log` records the difference every night – adjust after a few nights.
- Check 3 can give false warnings: IDrive has uploaded files without a log line (`2026-12-09.gz` and `2026-12-10.gz` in `lap-debd-daily-lap` are in IDrive but in no log), and files whose metadata changed but not their content are not uploaded.
- The script depends on IDrive's log format (header sections and `[SUMMARY:]`). If IDrive changes it, the result is `FEJL` (exit 3), not a silent OK.
- `find` over SMB takes 10–30 minutes for ~430,000 files.
- Comments and console output are in Danish.
