# net-watchdog.sh

Brings the network back when a Raspberry Pi loses its WiFi connection and NetworkManager gives up.

## Why

On 2026-12-09 every access point rejected `rpi-debs-fr24` from 11:29. NetworkManager kept retrying for an hour, then failed the connection with `reason 'no-secrets'` and never tried again. The Pi itself ran fine (so the hardware watchdog did nothing), but it had no network for four hours until the power was cycled.

## How it works

`net-watchdog.timer` runs `net-watchdog.service` (as root) 5 minutes after boot and then every 5 minutes. Each run:

1. Finds the target: `TARGET` if set, otherwise the default gateway on `IFACE`. The gateway is saved in `$STATE_DIR/gateway`, so it is still known when the route has gone. If no target is known at all, it logs a message and does nothing.
2. Pings the target 3 times (2 s timeout each) through `IFACE`.
3. **Reply:** if the network was down, logs how long it was gone and removes `$STATE_DIR/down-since`. Done.
4. **No reply:** writes `$STATE_DIR/down-since` on the first failure and escalates by how long the network has been gone:

| Down for | Action |
|---|---|
| less than `RESTART_AFTER` | `nmcli device connect IFACE`. This also clears NetworkManager's block, so it starts retrying |
| `RESTART_AFTER` or more | `systemctl restart NetworkManager`, wait 10 s, then `nmcli device connect IFACE` |
| `REBOOT_AFTER` or more | `systemctl reboot`, at most once per `REBOOT_MIN_GAP` (time kept in `$STATE_DIR/last-reboot`). Inside the gap it falls back to the NetworkManager restart |

`down-since` survives a reboot, so a Pi that comes up without network does not reboot again until `REBOOT_MIN_GAP` has passed. If the router is simply off, the Pi reboots at most every 6 hours and keeps trying to reconnect every 5 minutes in between.

Everything is logged to the journal with the tag `net-watchdog`.

## Settings

Defaults are in the script. Override them in `/etc/default/net-watchdog` (optional, read by the service):

| Variable | Default | Meaning |
|---|---|---|
| `IFACE` | `wlan0` | Interface to watch |
| `TARGET` | gateway on `IFACE` | Address to ping. Set it on a Pi whose default route is not on `IFACE` |
| `RESTART_AFTER` | `5` | Minutes without network before NetworkManager is restarted |
| `REBOOT_AFTER` | `15` | Minutes without network before the Pi reboots |
| `REBOOT_MIN_GAP` | `360` | Minimum minutes between two reboots |
| `STATE_DIR` | `/var/lib/net-watchdog` | Where `gateway`, `down-since` and `last-reboot` are kept |
| `DRY_RUN` | `0` | `1` logs the actions without running them |

## Install

The unit points at `/home/pi/...`; the `sed` replaces that with the home of the user who runs the commands, so the same lines work on Pis with the user `admina`.

```bash
cd ~/git/Devices/RaspberryPi/shared
sed "s#/home/pi#$HOME#" net-watchdog.service | sudo tee /etc/systemd/system/net-watchdog.service >/dev/null
sudo cp net-watchdog.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now net-watchdog.timer
```

## Test

Dry run that pretends the network is down (`192.0.2.1` is a documentation address that never answers):

```bash
sudo DRY_RUN=1 STATE_DIR=/tmp/nwtest TARGET=192.0.2.1 bash ~/git/Devices/RaspberryPi/shared/net-watchdog.sh
sudo rm -rf /tmp/nwtest
```

Status and log:

```bash
systemctl list-timers net-watchdog.timer
journalctl -t net-watchdog -n 20
```

## Used on

| Pi | Since |
|---|---|
| `rpi-debs-fr24` | 2026-12-09 |
| `rpi-debs-tfa` | 2026-12-09 |
