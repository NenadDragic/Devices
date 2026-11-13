# Router to NAS Pictures Sync - Router-NAS-Pictures.sh

This script rsyncs the locally stored DashCam photos from the router's SD card to the NAS backup share.

## How it works

1. Defines the helper `nas_rsync`, which creates a named pipe (`mkfifo -m 600`) at `/tmp/pw_pipe.<PID>` to pass the NAS password (`/root/Adm/pw_nas.txt`, absolute path) to `sshpass` without exposing it as a plain argument. The pipe name is unique per run, so several upload scripts can run at the same time, and a pipe left behind by an interrupted run can no longer block the next one.
2. Streams the password file content into the pipe in the background.
3. Runs `rsync -av` over SSH (as user `Debian_Backup`) to copy `/mnt/sda1/DCIM/Photo` to the NAS module `NetBackup/DashCam`.
4. Removes the named pipe afterwards (also via an `EXIT` trap), stops the background `cat` if `sshpass` never opened the pipe, and exits with `rsync`'s status.

## Usage

Intended to run periodically (e.g. via cron) on the GL.iNet router to back up DashCam photos to the NAS.

```shell
#!/bin/bash
# Version:      1.1
# Date:         2026-11-13
# Test Run:
# Developper:   Nenad(a)dragic(.)com

# Backup the data
#sudo rsync -av ~ -e "ssh -l Debian_Backup" nas.dragic.com::NetBackup/BackupData/Muddi-E750/$(date +%Y-%m-%d)


# Adgangskoden til NAS'en gives til sshpass gennem en navngiven pipe.
# Hver kørsel bruger sin egen pipe (/tmp/pw_pipe.<PID>): før delte alle scripts /tmp/pw_pipe,
# så to samtidige cron-job slettede hinandens pipe, og en pipe efterladt af en afbrudt kørsel
# fik mkfifo til at fejle. Stien til adgangskoden er absolut, så scriptet virker fra alle mapper.
PW_FILE="/root/Adm/pw_nas.txt"
PW_PIPE="/tmp/pw_pipe.$$"
trap 'rm -f "$PW_PIPE"' EXIT

# nas_rsync <kilde> <mål>: rsync til NAS'en med adgangskoden fra $PW_FILE
nas_rsync() {
    local rc cat_pid
    [ -r "$PW_FILE" ] || { echo "FEJL: kan ikke læse $PW_FILE"; return 1; }
    rm -f "$PW_PIPE"
    mkfifo -m 600 "$PW_PIPE" || { echo "FEJL: kunne ikke oprette $PW_PIPE"; return 1; }
    cat "$PW_FILE" > "$PW_PIPE" &
    cat_pid=$!
    sudo sshpass -f "$PW_PIPE" sudo rsync -av "$1" -e "ssh -l Debian_Backup" "$2"
    rc=$?
    kill "$cat_pid" 2>/dev/null   # hænger, hvis sshpass aldrig åbnede pipen
    rm -f "$PW_PIPE"
    return $rc
}

nas_rsync /mnt/sda1/DCIM/Photo nas.dragic.com::NetBackup/DashCam

#Exit - med rsyncs status
exit $?
```
