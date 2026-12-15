#!/bin/bash
# Version:      1.1
# Date:         2026-12-15
# Test Run:     2026-12-15 Mudi GL-E750
# Developper:   Nenad(a)dragic(.)com

# opkg kræver root
if [ "$(id -u)" -ne 0 ]; then
    echo "FEJL: Scriptet skal køres som root." >&2
    exit 1
fi

# nano-full: GL.iNet-firmwaren har nano-full, som giver samme /usr/bin/nano (pakken nano kan ikke installeres oven i)
opkg install nano-full git openssh-sftp-server sshpass rsync nmap coreutils-nohup
opkg update
opkg list-upgradable | cut -f 1 -d ' ' | xargs -r opkg upgrade   # -r: kør ikke opkg upgrade uden pakker

#scp *  root@192.168.8.1:/root/Scripts/Old

#scp -r * root@192.168.1.1:/root 
