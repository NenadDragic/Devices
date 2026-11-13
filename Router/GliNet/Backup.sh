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

nas_rsync ~ "nas.dragic.com::NetBackup/Muddi-E750/$(date +%Y-%m-%d)"

#Exit - med rsyncs status
exit $?
