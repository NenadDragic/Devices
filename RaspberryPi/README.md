# RaspberryPi

My small projects running on Raspberry Pi's. Moved here from the separate `RaspberryPi` repo in December 2026; that repo holds the earlier history.

---

## Structure

Organized **by device**, not by project or language. Each Raspberry Pi gets its own folder containing everything that runs on that device — bash/python scripts, config files, systemd units, whatever it needs. This mirrors how each Pi is actually deployed and maintained: clone the `Devices` repo to `~/git/Devices` on the Pi and run the code from its device folder, rather than assembling its setup from scripts scattered across the language-specific repos (`Bash`, `Python`, etc.).

Current devices:

| Folder | Hostname | OS, user | What runs there |
|---|---|---|---|
| [Admin](Admin/) | `rpi-debs-admin` | Debian 12, `admina` | Dash-cam router sync, DNS health check, Eloverblik, Børneloppen, web statistics |
| [Flight](Flight/) | `rpi-debs-fr24` | Raspberry Pi OS Lite 64-bit (Debian 13), `pi` | FlightRadar24 dashboard and map |
| [GPS](GPS/) | `rpi-debs-gps` | Raspberry Pi OS (Debian 12), `admina` | GPS spoofing/jamming monitor |
| [TFA](TFA/) | `rpi-debs-tfa` | Debian 13, `admina` | weewx with a TFA KlimaLogg station, graph upload |

Hostnames follow `<hardware>-<os>-<role>`: hardware `rpi` (Raspberry Pi), `lap` (laptop), `ws` (workstation) or `vm`; OS `debs`/`debd` (Debian server/desktop) or `ubus`/`ubud` (Ubuntu server/desktop). All Pis boot to the console (`multi-user.target`); the desktop packages are still installed on `admin`, `gps` and `tfa`. The old short names (`admin`, `gps`, `tfa`, `flight24`) still work as SSH aliases.

If a script is reused across more than one device, it belongs in the [shared](shared/) folder instead of being duplicated per device — reference or symlink it from the device folders that use it. Today it holds [net-watchdog.sh](shared/net-watchdog.md), which brings WiFi back when NetworkManager gives up.

### Per-device folder

Each device folder has its own `README.md` describing what actually runs on it (services, crontab, where code and data live). Scripts follow the same documentation convention as the other script repos (see `Linux-Scripts/Templates/Shell/Template.md`): one `.md` file per script, same base name, describing usage, configuration, and step-by-step behavior — read from the actual code, not the intended behavior. Folders with many near-identical scripts (such as `Admin/Router`) are described in one `Overview.md` instead.

### Code, data and secrets

- **Code** runs from the Git clone (`~/git/Devices/RaspberryPi/<Device>/`). Crontabs and systemd units point there.
- **Data** (CSV, HTML output, logs) stays in folders in the home directory or under `/var`, so a `git pull` never touches it.
- **Secrets** never go in this repo, which is public. FTP access is read from `~/.config/ftp-upload/<account>.conf` (mode 600); every folder that needs one has a `ftp-upload.conf.example` with placeholders.
- Several scripts use the shared `lib/require_tools.sh`. They find it by walking up from their own folder, so `~/git/lib` (a clone of the `lib` repo) must exist next to `~/git/Devices`.
