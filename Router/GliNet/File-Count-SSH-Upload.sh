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
