# auto-gate.sh - SSH forced command for Admin's key on the router

Restricts the SSH key `admina@admin-auto-202609` (on `rpi-debs-admin`) to read-only `rsync` pulls from the router. Admin's copy jobs (`RaspberryPi/Admin/Router/*.sh`) use this key; nothing else can be done with it.

Lives on the router as `/etc/dropbear/auto-gate.sh` (root, mode `700`) and is listed in `/etc/sysupgrade.conf`, so it survives a firmware upgrade and is included in the daily `sysupgrade -b` backup. This copy is identical to the router's (2026-12-15).

## How it is hooked in

The key's line in `/etc/dropbear/authorized_keys` starts with a forced command, so dropbear runs the gate instead of whatever the client asked for:

```text
command="/etc/dropbear/auto-gate.sh",no-pty,no-port-forwarding,no-agent-forwarding,no-X11-forwarding ssh-ed25519 <key> admina@admin-auto-202609
```

The other keys in that file (Debian laptop, iPhone, `lap-ubud-dev`) have no restriction.

## What it allows

1. **Source address:** only `10.0.0.214` and `10.0.0.215` (Admin's two interfaces). Anything else: `deny kilde`.
2. **Command:** must start with `rsync --server --sender`, i.e. the server side of an `rsync` *pull* from the router. Pushing to the router or any other command: `deny kommando`.
3. **Arguments:** short options (`-avz...`) and `.` are allowed. Long options (`--...`, e.g. `--remove-source-files`) and any path containing `..` are refused.
4. **Paths:** only `/root`, `/mnt/sda1/DCIM` and `/etc/config` (and below). `/etc/config` was added on 2026-12-09 for `Backup_Router.sh`. Anything else: `deny sti`.
5. Then it runs `rsync --server --sender` with the checked arguments.

Every refusal is logged to syslog: `logread | grep auto-gate` on the router.

## Changing it

Edit the file here, copy it to the router and keep a backup:

```sh
ssh mudi 'cp -p /etc/dropbear/auto-gate.sh /etc/dropbear/auto-gate.sh.bak-$(date +%F) && cat > /etc/dropbear/auto-gate.sh && sh -n /etc/dropbear/auto-gate.sh' < auto-gate.sh
```

Test from Admin that an allowed path works and a forbidden one is refused, e.g. `rsync -az root@192.168.3.4:/etc/config/system /tmp/` (works) and `rsync -az --dry-run root@192.168.3.4:/etc/dropbear/ /tmp/x/` (refused, logged).

## Notes

- `set -- $SSH_ORIGINAL_COMMAND` is unquoted on purpose (shellcheck SC2086): the command must be split into words. `set -f` before it turns off globbing, so `*` or `?` in the command are not expanded.
- If Admin gets a new IP address, the `case "$ip"` line must be updated, or all of Admin's router jobs fail with `deny kilde`.

## Script

```sh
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
```
