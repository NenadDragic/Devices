# Zip-Folders

Makes one zip file per subfolder of a folder, named after the subfolder, tests it, and optionally deletes the folder afterwards. On the NAS it packs the weekly GL.iNet Mudi (GL-E750) router backups that `rpi-debs-admin` writes to `NetBackup/Muddi-E750/<YYYY-MM-DD>/`:

```text
/volume1/NetBackup/Muddi-E750/2026-11-29/   ->   /volume1/NetBackup/Muddi-E750/2026-11-29.zip
```

This is the file that lives at `/volume1/root-scripts/Zip-Folders.sh` on the NAS. It is called by [`../Zip Muddi-E750.sh`](../Zip%20Muddi-E750.md), the DSM task command. (The comment at the top of the script still calls it `zip-mapper.sh`, its working name.)

---

## Usage

```bash
bash /volume1/root-scripts/Zip-Folders.sh [options] [FOLDER]
```

Without `FOLDER` it uses `/volume1/NetBackup/Muddi-E750`.

| Option | Description |
| --- | --- |
| `-n`, `--proeve` | Dry run: show what would happen, change nothing |
| `-s`, `--slet` | Delete the folder once its zip file has been made and tested OK |
| `-a`, `--min-alder M` | Skip folders where anything changed within the last `M` minutes (default `60`, `0` turns it off) |
| `-h`, `--hjaelp` | Show the help |

The DSM task runs it with `-s`, so folders are zipped **and deleted**.

## Rules

- Only folders directly in `FOLDER` (not deeper). Hidden folders, `@eaDir`, `#recycle` and symlinks are skipped. `@eaDir` inside the folders (Synology index data) is not put in the zip.
- If `<name>.zip` already exists, neither the folder nor the zip file is touched.
- Empty folders are skipped.
- Folders changed within `--min-alder` minutes are skipped, so a backup that is still being written is not packed half-way. It uses `ctime`, because `rsync -a` keeps the source `mtime`.
- The zip is first written as a hidden temporary file (`.<name>.tmp<pid>.zip`), tested with `unzip -tqq` (or `7z t`), and only then renamed to `<name>.zip`. An interrupted run never leaves a half `<name>.zip`.
- The folder is deleted only with `--slet`, and only after the zip tested OK.
- When run as root, the zip gets the folder's owner.
- Uses `zip`/`unzip` and falls back to `7z`.

## Lock and exit codes

- Lock directory `/tmp/zip-mapper.lock` (not used in dry runs). If a run is killed the lock can stay; delete it when no run is going.
- `0` - all OK. `1` - at least one folder failed, or another run holds the lock (DSM can mail on failure). `2` - bad option, missing tool or folder that cannot be opened.

## Notes

- **Destructive:** with `-s` the original folder is gone after the run; the zip is the only copy on the NAS.
- **Deploying:** after changing the script here, copy it to `/volume1/root-scripts/` on the NAS. The DSM task runs the copy on the NAS.
- On the NAS the file has mode `600` and is run with `bash`, so it does not need the executable bit.
