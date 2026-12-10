# File Count & SSH Upload - File-Count-SSH-Upload.sh

This is the router's hourly orchestration script (cron runs it every hour; see `System/crontab.txt`): it runs the SD card and DashCam file-count scripts and the old-file cleanup script, logs their output to daily text files under `/root/File-*`. It does not upload anything: Admin (`rpi-debs-admin`) pulls the three log folders every hour at :05 with `RaspberryPi/Admin/Router/Router-File-Count-SD.sh`, `Router-File-Count-DashCam.sh` and `Router-File-Delete.sh`. The name is historical.

## How it works

1. For each of three logs (`File-Count-SD`, `File-Count-DashCam`, `File-Delete`), creates today's log file under `/root/<name>/<today>.txt` if it doesn't exist, or appends a timestamped note if it does.
2. Runs the corresponding script (`Count_Files_SD.sh`, `Count_Files_DashCam.sh`, `Delete_10Days_Old_Files.sh`) and appends its output to that day's log file.
3. No upload (v1.2). v1.1 (2026-11-13, never deployed) uploaded the folders itself with `sshpass` and `/root/Adm/pw_nas.txt`; that file does not exist on the router and Admin already pulls the folders, so v1.2 keeps the router's actual behaviour. The router's previous version, with the old upload lines commented out, is saved as [`Old/File-Count-SSH-Upload_router-2025.sh`](Old/File-Count-SSH-Upload_router-2025.md).
4. The `File-Delete` log now holds this script's header, the list of deleted files (appended by `Delete_10Days_Old_Files.sh` itself) and that script's summary output.

## Usage

Runs every hour from cron (`0 * * * *` in `System/crontab.txt`) on the GL.iNet router as the main scheduled job that ties together file counting and cleanup logging.

```shell
#!/bin/bash
# Version:      1.2
# Date:         2026-12-10
# Test Run:     2026-12-10 Mudi GL-E750
# Developper:   Nenad(a)dragic(.)com
#
# v1.2 (2026-12-10): Ingen upload til NAS'en fra routeren. Admin (rpi-debs-admin) henter selv
#                    /root/File-Count-SD, /root/File-Count-DashCam og /root/File-Delete hver time
#                    kl. :05 med RaspberryPi/Admin/Router/Router-File-*.sh. v1.1's sshpass-upload
#                    blev aldrig brugt (password-filen findes ikke på routeren).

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
```
