#!/bin/bash

# Definer den mappe, scriptet skal arbejde i
LOG_DIR="/var/log"

# Skift til log-mappen
cd "$LOG_DIR" || { echo "Fejl: Kunne ikke skifte til mappen $LOG_DIR. Scriptet afsluttes."; exit 1; }

echo "Skifter til mappen: $PWD"
echo "Kører kommandoen: sudo truncate -s 0 R*.*"

# Udfør kommandoen
# truncate -s 0 R*.* nulstiller størrelsen på filer, der starter med 'R', til nul bytes.
# Da kommandoen skal køre med root-privilegier i /var/log, er 'sudo' inkluderet.
sudo truncate -s 0 R*.*

# Tjek om kommandoen lykkedes
if [ $? -eq 0 ]; then
    echo "Kommandoen 'sudo truncate -s 0 R*.*' blev udført uden fejl."
else
    echo "Der opstod en fejl under udførelsen af kommandoen."
fi

echo "Scriptet færdigt."
