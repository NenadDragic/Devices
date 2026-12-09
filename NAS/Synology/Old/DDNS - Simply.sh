#!/bin/bash
# Version:      1.0
# Date:         2026-04-16
# Test Run:     2026-04-16
# Developper:   Nenad(a)dragic(.)com

# Set SIMPLY_DDNS_APIKEY in the environment before running (do not hardcode it here). Simply.com is no longer used (2026-12-09).
curl -s -L "https://api.simply.com/ddns.php?apikey=${SIMPLY_DDNS_APIKEY}&domain=dragic.com&hostname=nas"
