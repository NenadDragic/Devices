#!/bin/bash
# Version:      1.1
# Date:         2026-12-09
# Test Run:
# Developper:   Nenad(a)dragic(.)com

# DSM-opgave USB_Copy_Clean_Delete_Dryrun. Koden ligger i root-scripts/USB_Copy_Clean_Delete.sh
export MODE=Dryrun
export KEEP=3
export LOG_DAYS=0
export NOPRUNE=""
bash /volume1/root-scripts/USB_Copy_Clean_Delete.sh
