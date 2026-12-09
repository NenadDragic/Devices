# Zip Muddi-E750

Command for the DSM task that packs the GL.iNet Mudi (GL-E750) router backups. `rpi-debs-admin` copies the router's `/root/` and `/etc/config/` to `NetBackup/Muddi-E750/<YYYY-MM-DD>/` every Sunday (`RaspberryPi/Admin/Router/Backup_Router.sh`); this task turns each such folder into `<YYYY-MM-DD>.zip` and deletes the folder.

The script itself is documented in [root-scripts/Zip-Folders.md](root-scripts/Zip-Folders.md).

## Command

```bash
bash /volume1/root-scripts/Zip-Folders.sh -s
```

`-s` = `--slet`: delete each folder after its zip file has been made and tested OK. For a dry run use `-n` instead.

## DSM task

| Setting | Value |
| --- | --- |
| User | `root` |
| Schedule | Daily 09:00 |
| Status | Enabled |

Folders changed within the last 60 minutes are skipped, so a backup that is still being copied is packed the next day.

## Notes

- Until 2026-12-09 the comment in the DSM task said `-s` was a dry run ("prøvekørsel"). That was wrong: `-s` deletes. The task has always zipped and deleted; only the comment was misleading.
- The NAS keeps one zip per week and never deletes old zips. They are about 170 KB each.
