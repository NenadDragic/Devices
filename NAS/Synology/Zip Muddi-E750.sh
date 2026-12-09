#!/bin/bash
# Version:      1.0
# Date:         2026-12-09
# Test Run:
# Developper:   Nenad(a)dragic(.)com

# Pakker hver dags router-backup i NetBackup/Muddi-E750 til <dato>.zip og sletter mappen,
# når zip-filen er testet OK (-s = --slet). Koden ligger i root-scripts/Zip-Folders.sh
bash /volume1/root-scripts/Zip-Folders.sh -s
