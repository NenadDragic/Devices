# File Count & SSH Upload - File-Count-SSH-Upload.sh

This is the router's hourly orchestration script (cron runs it every hour; see `System/crontab.txt`): it runs the SD card and DashCam file-count scripts and the old-file cleanup script, logs their output to daily text files, then uploads the resulting log folders to the NAS with `rsync` over SSH.

## How it works

1. For each of three logs (`File-Count-SD`, `File-Count-DashCam`, `File-Delete`), creates today's log file under `/root/<name>/<today>.txt` if it doesn't exist, or appends a timestamped note if it does.
2. Runs the corresponding script (`Count_Files_SD.sh`, `Count_Files_DashCam.sh`, `Delete_10Days_Old_Files.sh`) and appends its output to that day's log file.
3. Contains a commented-out block showing an earlier `sshpass`/`rsync` approach for uploading the log folders.
4. For each of the three log folders, calls the helper `nas_rsync`: it creates a named pipe at `/tmp/pw_pipe.<PID>` (unique per run, `mkfifo -m 600`), streams the NAS password (`/root/Adm/pw_nas.txt`, absolute path) into it in the background, and runs `sshpass`-authenticated `rsync -av` over SSH (as user `Debian_Backup`) to copy the folder to the NAS module `NetBackup/DashCam`, then removes the pipe. Up to v1.0 every upload script shared `/tmp/pw_pipe`, so two cron jobs running at once removed each other's pipe.
5. The `File-Delete` log now holds this script's header, the list of deleted files (appended by `Delete_10Days_Old_Files.sh` itself) and that script's summary output.

## Usage

Runs every hour from cron (`0 * * * *` in `System/crontab.txt`) on the GL.iNet router as the main scheduled job that ties together file counting, cleanup logging, and NAS upload.

```shell
#!/bin/bash
# Version:      1.1
# Date:         2026-11-13
# Test Run:
# Developper:   Nenad(a)dragic(.)com

#
# SD Card
#

# Get today's date
today=$(date +%Y-%m-%d)

# Define the filename
filename="/root/File-Count-SD/${today}.txt"

# Check if the file already exists
if [ ! -f "$filename" ]; then
    # If the file doesn't exist, create it
    echo "This is a new file created on ${today}" > "$filename"
else
    # If the file does exist, append to it
    echo "Additional data added on $(date)" >> "$filename"
fi

# Run the shell script and get its output
output=$(sh /root/Scripts/Count_Files_SD.sh)

# Append the output of the shell script to the file
echo "Output of the shell script: " >> "$filename"
echo "$output" >> "$filename"

#
# Dashcam
#

# Define the filename
filename="/root/File-Count-DashCam/${today}.txt"

# Check if the file already exists
if [ ! -f "$filename" ]; then
    # If the file doesn't exist, create it
    echo "This is a new file created on ${today}" > "$filename"
else
    # If the file does exist, append to it
    echo "Additional data added on $(date)" >> "$filename"
fi

# Run the shell script and get its output
output=$(sh /root/Scripts/Count_Files_DashCam.sh)

# Append the output of the shell script to the file
echo "Output of the shell script: " >> "$filename"
echo "$output" >> "$filename"


#
# File Delete
#

# Define the filename
filename="/root/File-Delete/${today}.txt"

# Check if the file already exists
if [ ! -f "$filename" ]; then
    # If the file doesn't exist, create it
    echo "This is a new file created on ${today}" > "$filename"
else
    # If the file does exist, append to it
    echo "Additional data added on $(date)" >> "$filename"
fi

# Run the shell script and get its output
output=$(sh /root/Scripts/Delete_10Days_Old_Files.sh)

# Append the output of the shell script to the file
echo "Output of the shell script: " >> "$filename"
echo "$output" >> "$filename"

#
# FTP files
#
#sshpass -v -f /root/Adm/pw.txt rsync -avz /root/File-Count-SD SFTP@nas.dragic.com:/volume1/Ftp/DashCam
#sshpass -v -f /root/Adm/pw.txt rsync -avz /root/File-Count-DashCam SFTP@nas.dragic.com:/volume1/Ftp/DashCam
#sshpass -v -f /root/Adm/pw.txt rsync -avz /root/File-Delete SFTP@nas.dragic.com:/volume1/Ftp/DashCam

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

nas_rsync /root/File-Count-SD nas.dragic.com::NetBackup/DashCam


nas_rsync /root/File-Count-DashCam nas.dragic.com::NetBackup/DashCam

nas_rsync /root/File-Delete nas.dragic.com::NetBackup/DashCam
```
