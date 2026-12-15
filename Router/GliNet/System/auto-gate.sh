#!/bin/sh
# Version:      1.0
# Date:         2026-12-15
# Test Run:     2026-12-15 Mudi GL-E750
# Developper:   Nenad(a)dragic(.)com

# auto-gate: eneste indgang for admina@admin-auto-202609 (admin -> mudi, rsync-pull).
# Kaldes via command= i /etc/dropbear/authorized_keys. Afvisninger: logread | grep auto-gate
deny() { logger -p authpriv.warn -t auto-gate "AFVIST ($1) fra ${ip:-?}: $SSH_ORIGINAL_COMMAND"; exit 1; }

ip=${SSH_CLIENT%% *}
case "$ip" in 10.0.0.214|10.0.0.215) ;; *) deny kilde ;; esac

set -f
set -- $SSH_ORIGINAL_COMMAND
[ "$1 $2 $3" = "rsync --server --sender" ] || deny kommando
shift 3
for a in "$@"; do
  case "$a" in
    --*|*..*) deny "option/sti $a" ;;
    -*|.) ;;
    /root|/root/*|/mnt/sda1/DCIM|/mnt/sda1/DCIM/*|/etc/config|/etc/config/*) ;;
    *) deny "sti $a" ;;
  esac
done
exec rsync --server --sender "$@"
