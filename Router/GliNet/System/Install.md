# OPKG Install - Install.sh

This script installs the base set of tools this project's scripts depend on (`nano-full`, `git`, SFTP server, `sshpass`, `rsync`, `nmap`, `coreutils-nohup`) on the OpenWrt/GL.iNet router, then updates and upgrades all packages.

## How it works

The script first checks that it runs as root (`id -u`), since `opkg` needs root; otherwise it prints `FEJL: Scriptet skal køres som root.` and exits with status 1.

1. Installs `nano-full`, `git`, `openssh-sftp-server`, `sshpass`, `rsync`, `nmap`, and `coreutils-nohup` via `opkg install`.
2. Refreshes the package index with `opkg update`.
3. Lists upgradable packages and upgrades them via `opkg upgrade`; `xargs -r` skips the upgrade when nothing is upgradable.
4. Includes commented-out `scp` commands for copying scripts to the router (`root@192.168.8.1:/root/Scripts/Old` and `root@192.168.1.1:/root`), left as reference/manual steps.

## Changes

- **1.1 (2026-12-15):** `nano` -> `nano-full` (the GL.iNet firmware ships `nano-full`, and the `nano` package clashes with its `/usr/bin/nano`, so `opkg install` reported an error on every run); `xargs -r`, because with nothing to upgrade `opkg upgrade` ran with no arguments, printed its usage text and the script ended with exit code 123. Tested on Mudi: exit 0.
- **1.0 (2026-10-10):** First version.

## Usage

Run once on a fresh router setup to install dependencies, or re-run to refresh and upgrade existing packages.

```shell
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
```
