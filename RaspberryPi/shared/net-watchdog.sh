#!/bin/bash
# Version:      1.0
# Date:         2026-12-09
# Test Run:     2026-12-09 rpi-debs-fr24 (DRY_RUN)
# Developper:   Nenad(a)dragic(.)com
#
# net-watchdog.sh — genopretter netværket, når en Pi mister WiFi-forbindelsen.
#
# Køres som root hvert 5. minut af net-watchdog.timer. Pinger gatewayen på
# IFACE. Svarer den ikke, eskaleres efter hvor længe nettet har været væk:
#   1. første fejl            nmcli device connect IFACE (ophæver NetworkManagers
#                             blokering, så den prøver igen)
#   2. efter RESTART_AFTER    systemctl restart NetworkManager + connect
#   3. efter REBOOT_AFTER     genstart – højst én gang pr. REBOOT_MIN_GAP
#
# Baggrund: 2026-12-09 afviste alle access points rpi-debs-fr24 i en time.
# NetworkManager gav derefter op ("no-secrets") og prøvede aldrig igen, så
# Pi'en var uden net i 4 timer, indtil strømmen blev afbrudt.
#
# Indstillinger kan overskrives i /etc/default/net-watchdog (se net-watchdog.md).
# DRY_RUN=1 logger handlingerne uden at udføre dem.

set -u

IFACE="${IFACE:-wlan0}"
TARGET="${TARGET:-}"                     # tom = gatewayen på IFACE
RESTART_AFTER="${RESTART_AFTER:-5}"      # minutter uden net før NetworkManager genstartes
REBOOT_AFTER="${REBOOT_AFTER:-15}"       # minutter uden net før Pi'en genstartes
REBOOT_MIN_GAP="${REBOOT_MIN_GAP:-360}"  # mindst så mange minutter mellem to genstarter
DRY_RUN="${DRY_RUN:-0}"
STATE_DIR="${STATE_DIR:-/var/lib/net-watchdog}"

log() { logger -t net-watchdog -- "$*"; echo "$*"; }
act() {
    if [ "$DRY_RUN" = 1 ]; then log "DRY_RUN: ville køre: $*"; return 0; fi
    "$@"
}

mkdir -p "$STATE_DIR"
now=$(date +%s)

# --- Mål: gatewayen på IFACE (huskes, så den kendes, når ruten er væk) -------
gw=$(ip -4 route show default dev "$IFACE" 2>/dev/null | awk '{print $3; exit}')
[ -n "$gw" ] && [ -z "$TARGET" ] && echo "$gw" > "$STATE_DIR/gateway"
target="${TARGET:-${gw:-$(cat "$STATE_DIR/gateway" 2>/dev/null)}}"

if [ -z "$target" ]; then
    log "Kender ikke gatewayen på $IFACE endnu – sæt TARGET i /etc/default/net-watchdog. Gør intet."
    exit 0
fi

# --- Er nettet oppe? --------------------------------------------------------
if ping -c 3 -W 2 -I "$IFACE" "$target" >/dev/null 2>&1; then
    if [ -f "$STATE_DIR/down-since" ]; then
        mins=$(( (now - $(cat "$STATE_DIR/down-since")) / 60 ))
        log "Nettet er tilbage på $IFACE ($target) efter ca. ${mins} min."
        rm -f "$STATE_DIR/down-since"
    fi
    exit 0
fi

# --- Nettet er væk ----------------------------------------------------------
[ -f "$STATE_DIR/down-since" ] || echo "$now" > "$STATE_DIR/down-since"
down=$(( (now - $(cat "$STATE_DIR/down-since")) / 60 ))
last_reboot=$(cat "$STATE_DIR/last-reboot" 2>/dev/null || echo 0)
since_reboot=$(( (now - last_reboot) / 60 ))

log "Intet svar fra $target på $IFACE (væk i ca. ${down} min)."

if [ "$down" -ge "$REBOOT_AFTER" ]; then
    if [ "$since_reboot" -ge "$REBOOT_MIN_GAP" ]; then
        log "Genstarter Pi'en, fordi nettet har været væk i ${down} min."
        [ "$DRY_RUN" = 1 ] || echo "$now" > "$STATE_DIR/last-reboot"
        act systemctl reboot
        exit 0
    fi
    log "Genstart springes over: sidste genstart var for ${since_reboot} min siden (grænse ${REBOOT_MIN_GAP})."
fi

if [ "$down" -ge "$RESTART_AFTER" ]; then
    log "Genstarter NetworkManager."
    act systemctl restart NetworkManager
    sleep 10
fi

log "Forbinder $IFACE igen."
act timeout 90 nmcli device connect "$IFACE" \
    || log "nmcli device connect $IFACE fejlede."
exit 0
