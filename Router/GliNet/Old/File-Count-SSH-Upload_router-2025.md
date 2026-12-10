# File-Count-SSH-Upload_router-2025

The version of `File-Count-SSH-Upload.sh` that ran on the router until 2026-12-10 (every hour from cron). It was never in git. Its NAS upload lines (first `sshpass` to `SFTP@nas.dragic.com`, later `sshpass -f /tmp/pw_pipe ... nas.dragic.com::NetBackup/DashCam`) were already commented out, because Admin pulls the `/root/File-*` folders itself.

Git had a v1.1 (2026-11-13) that turned the upload back on with a per-run password pipe. It was never deployed: the password file `/root/Adm/pw_nas.txt` does not exist on the router. v1.2 (2026-12-10) in the parent folder is this version's code with the dead upload lines removed.

See [`../File-Count-SSH-Upload.md`](../File-Count-SSH-Upload.md) for what the script does.
