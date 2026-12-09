#!/bin/bash
# Version:      1.0
# Date:         2026-03-26
# Test Run:     2026-03-29
# Developper:   Nenad(a)dragic(.)com

set -e
rsync -rtvm \
  --exclude='.*/' \
  --include='*/' \
  --include='*.csv' \
  --exclude='*' \
  -e "ssh -i /var/services/homes/ElBosso/.ssh/id_ed25519_loppe -o IdentitiesOnly=yes -o BatchMode=yes" \
  admina@192.168.1.215:./ /volume1/Dragic/Rap/Loppe/

# ls -la /volume1/Dragic/Rap/Loppe/

rsync -rtvm --include='*/' --include='*.txt' --exclude='*' -e "ssh -i /var/services/homes/ElBosso/.ssh/id_ed25519_loppe -o IdentitiesOnly=yes -o BatchMode=yes" admina@192.168.1.215:./ /volume1/Dragic/Rap/Loppe/

# cat /volume1/Dragic/Rap/Loppe/status.txt
