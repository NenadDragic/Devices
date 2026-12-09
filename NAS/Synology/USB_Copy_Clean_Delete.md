# USB_Copy_Clean_Delete (_Dryrun / _Run)

Wrappers for the two DSM tasks that run `/volume1/root-scripts/USB_Copy_Clean_Delete.sh` on the NAS. They set the parameters as environment variables and calls the real script. The real script is in [`root-scripts/USB_Copy_Clean_Delete.sh`](root-scripts/USB_Copy_Clean_Delete.md).

There are two files, one per DSM task: `USB_Copy_Clean_Delete_Dryrun.sh` (`MODE=Dryrun`) and `USB_Copy_Clean_Delete_Run.sh` (`MODE=Run`). Until 2026-12-09 both blocks were in one file, `USB_Copy_Clean_Delete.sh`; run as-is, that file did a dry run and then immediately a real run.

## Command

```bash
export MODE=Dryrun      # or Run
export KEEP=3
export LOG_DAYS=0
export NOPRUNE=""
bash /volume1/root-scripts/USB_Copy_Clean_Delete.sh
```

## Parameters

| Variable | Value | Description |
| --- | --- | --- |
| `MODE` | `Dryrun` / `Run` | `Dryrun` only shows what would happen; `Run` does it |
| `KEEP` | `3` | Backups to keep in each `NetBackup` folder |
| `LOG_DAYS` | `0` | Delete files in `NetBackup/Log` older than this many days; `0` turns it off |
| `NOPRUNE` | *(empty)* | Space-separated `NetBackup` folders that are never cleaned up |

## What the called script does

1. Moves every folder from the USB disk (`/volumeUSB1/usbshare`) to `/volume1/NetBackup` (copy first, then delete from USB only what is identical in NetBackup).
2. Keeps the newest `KEEP` date-named `.zip`/`.gz` backups in each `NetBackup` folder and deletes the older ones, after testing the newest.
3. Deletes old log files if `LOG_DAYS` > 0.
4. Prints disk usage for `NetBackup`.

See [root-scripts/USB_Copy_Clean_Delete.md](root-scripts/USB_Copy_Clean_Delete.md) for details, prerequisites (root, marker file `.netbackup-usb` on the USB disk) and exit codes. Note that a dry run exits with `3`, which DSM reports as a failure.

## Usage

Run as `root` from DSM Task Scheduler (User-defined script).
