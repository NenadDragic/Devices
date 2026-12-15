# DashCam Router Movie Parking Download - DashCam-Router-Movie-Parking.sh

**Off by default** — downloads new video files from the DashCam's (`192.168.1.254`) web-exposed `/DCIM/Movie/Parking` listing to `/mnt/sda1/DCIM/Movie/Parking` on the router's SD card. Not in the normal crontab: [`AllRecordingsEnable.sh`](AllRecordingsEnable.md) uncomments its cron line (every 5 minutes) when all recordings are wanted, and [`AllRecordingsDisable.sh`](AllRecordingsDisable.md) turns it off again. Built on the same structure as the active [`DashCam-Router-Movie-RO.sh`](DashCam-Router-Movie-RO.md).

## How it works

1. Sets up `EXIT`/`SIGTERM`/`SIGINT` traps that always remove the PID file.
2. Uses the PID file `/var/run/DashCam-Router-Videos-Parking.pid` to make sure only one instance runs; a stale PID file (process gone, or PID reused by another program) is removed.
3. Creates `/mnt/sda1/DCIM/Movie/Parking` and the temporary folder `/mnt/sda1/.dashcam-part/Movie-Parking`, and empties the temporary folder (leftovers from a run that was cut off).
4. Checks port 21 on the DashCam with `nmap` — informational only; if `nmap` is missing the check is skipped. The download runs either way.
5. Fetches the HTML listing and extracts the filenames matching `file_pattern`: `<date>_<time>_<n>_P[RIF].MP4` (parking recordings). The same pattern is used whatever the port check said.
6. Downloads each file that is not already in `/mnt/sda1/DCIM/Movie/Parking` into the temporary folder, and moves it into place only when `wget` succeeded and the file is non-empty. A failed file is deleted and retried on the next run.

## Changes

- **1.1 (2026-12-15):** Git brought up to date with the version that was on the router (PID file, traps, Danish messages; the 1.0 version used a `ps | grep` check), and two bugs fixed: the branch used when port 21 was closed or `nmap` was missing had a different filename pattern (`[RF]`), which skipped files — for Parking it matched no files at all; and files were downloaded straight into `DCIM`, so an interrupted download left a half file that was never fetched again. Now one shared `file_pattern` and the `.dashcam-part` download from `DashCam-Router-Movie-RO.sh`. Moved from `NotInUse/` to `GliNet/` on 2026-12-15 so the folder matches `/root/Scripts` on the router.
- **1.0 (2024-01-02):** First version.

```shell
#!/bin/bash
# Version:      1.1
# Date:         2026-12-15
# Test Run:     2026-12-15 Mudi GL-E750
# Developper:   Nenad(a)dragic(.)com

# === Konfiguration ===
# IP-adresse eller værtsnavn for enheden, hvorfra filer skal downloades
target_ip="192.168.1.254"

# Basis URL-sti til videoerne på enheden
video_path="/DCIM/Movie/Parking"

# Fuld URL til HTML-siden, der lister videoerne
html_url="http://${target_ip}${video_path}"

# Lokal mappe, hvor videoerne skal gemmes
download_dir="/mnt/sda1/DCIM/Movie/Parking" # Sørg for, at denne mappe findes!

# Sti til PID-filen. Bruges til at sikre, at kun én instans af scriptet kører.
# VIGTIGT: Brug et unikt navn for dette video-script for at undgå konflikt med foto-scriptet.
pid_file="/var/run/DashCam-Router-Videos-Parking.pid"   # egen fil, så den ikke konflikter med de andre DashCam-scripts
# Filnavne der hentes (ERE). Bruges ens uanset om port 21 er åben,
# så ingen filer springes over (tidligere brugte den ene gren et andet mønster).
file_pattern='[0-9]+_[0-9]+_[0-9]+_[P]+[RIF]\.MP4'
# Scriptets eget filnavn (til brug i PID-tjek)
script_filename=$(basename "$0")
# === Konfiguration Slut ===

# --- Start af Trap logik for oprydning ---
_pid_file_cleaned_up=0 # Flag for at undgå multipel oprydning

# Funktion til at fjerne PID-fil
cleanup_pid_file() {
    if [ "$_pid_file_cleaned_up" -eq 0 ]; then
        echo "Rydder op: Fjerner PID-fil ($pid_file)..."
        rm -f "$pid_file"
        if [ $? -eq 0 ]; then
            echo "PID-fil fjernet."
        else
            echo "Advarsel: Kunne ikke fjerne PID-fil ($pid_file)."
        fi
        _pid_file_cleaned_up=1
    fi
}

# Håndtering af EXIT (normal afslutning eller 'exit' kommando)
handle_exit() {
    exit_code=$? # Gem den faktiske exit kode
    # Denne besked vises kun hvis SIGINT/SIGTERM ikke allerede har vist en afslutningsbesked
    if [ "$_pid_file_cleaned_up" -eq 0 ]; then
        echo "" # Ny linje for pænhed
        echo "Scriptet afslutter (EXIT trap)."
    fi
    cleanup_pid_file
    echo "Script endeligt afsluttet: $(date) med status $exit_code"
    # Scriptet vil exite med den oprindelige $exit_code
}

# Håndtering af SIGTERM (typisk pæn anmodning om at afslutte)
handle_sigterm() {
    echo "" # Ny linje
    echo "SIGTERM modtaget! Starter oprydning..."
    cleanup_pid_file
    echo "Dræber scriptet hårdt." # Lidt anderledes end den oprindelige besked, men formålet er det samme
    trap - SIGTERM # Nulstil SIGTERM trap for at undgå rekursion
    kill -KILL $$
}

# Håndtering af SIGINT (Ctrl+C)
handle_sigint() {
    echo "" # Ny linje
    echo "SIGINT (Ctrl+C) modtaget! Starter oprydning..."
    cleanup_pid_file
    echo "Script afbrudt af bruger. Afslutter med status 130."
    trap - SIGINT # Nulstil SIGINT trap
    exit 130 # Standard exit kode for Ctrl+C
}

# Opsæt traps
trap handle_exit EXIT
trap handle_sigterm SIGTERM
trap handle_sigint SIGINT
# --- Slut på Trap logik ---

echo "Starter script: $(date) (PID: $$)" # Tilføjet PID for nemmere identifikation

# --- Start af PID-fil logik ---
if [ -e "$pid_file" ]; then
    old_pid=$(cat "$pid_file")
    # Tjek om processen med old_pid stadig kører
    if ps -p "$old_pid" > /dev/null 2>&1; then
        # Processen kører. Tjek om det er *dette* script.
        cmd_line_content=$(tr -d '\0' < /proc/$old_pid/cmdline 2>/dev/null)
        if echo "$cmd_line_content" | grep -Fq -- "$script_filename"; then
            echo "En anden instans af scriptet ('$script_filename') ser ud til at køre med PID $old_pid."
            echo "Kommando for PID $old_pid: $cmd_line_content"
            echo "Fundet i PID-fil: $pid_file."
            echo "Springer denne kørsel over."
            exit 1 # Afslut, da en anden instans kører
        else
            echo "Advarsel: PID $old_pid (fra $pid_file) kører, men ser ikke ud til at være dette script ('$script_filename')."
            echo "Kommando for PID $old_pid: $cmd_line_content"
            echo "Fjerner forældet PID-fil, da den sandsynligvis ikke tilhører dette script."
            rm -f "$pid_file"
            if [ $? -ne 0 ]; then
                echo "Fejl: Kunne ikke fjerne forældet PID-fil '$pid_file'. Kontroller rettigheder. Afslutter."
                exit 1
            fi
        fi
    else
        # Processen kører ikke længere, men PID-filen findes. Forældet fil.
        echo "Forældet PID-fil fundet ($pid_file) for en ikke-kørende PID $old_pid. Fjerner den."
        rm -f "$pid_file"
        if [ $? -ne 0 ]; then
            echo "Fejl: Kunne ikke fjerne forældet PID-fil '$pid_file'. Kontroller rettigheder. Afslutter."
            exit 1
        fi
    fi
fi

# Opret ny PID-fil med den aktuelle proces' ID
echo $$ > "$pid_file"
if [ $? -ne 0 ]; then
    echo "Fejl: Kunne ikke oprette PID-filen '$pid_file'. Kontroller skriverettigheder. Afslutter."
    exit 1 # Afslut, da PID-fil ikke kunne oprettes
fi
# --- Slut på PID-fil logik ---

echo "PID-fil tjek bestået. Scriptet fortsætter."

# Opret download-mappen, hvis den ikke findes (-p ignorerer fejl hvis den eksisterer, og opretter forældre-mapper)
mkdir -p "$download_dir"
if [ $? -ne 0 ]; then
    echo "Fejl: Kunne ikke oprette download-mappen '$download_dir'. Afslutter."
    exit 1 # EXIT trap vil håndtere cleanup af PID-fil
fi

# Midlertidig mappe til igangværende downloads. Ligger på samme SD-kort som $download_dir
# (så mv er en ren omdøbning), men UDEN FOR DCIM, så halve filer aldrig sendes til NAS'en.
part_dir="/mnt/sda1/.dashcam-part/Movie-Parking"
mkdir -p "$part_dir"
if [ $? -ne 0 ]; then
    echo "Fejl: Kunne ikke oprette den midlertidige mappe '$part_dir'. Afslutter."
    exit 1
fi
# Rester fra en kørsel, der blev afbrudt midt i en fil (kameraet/routeren slukkede)
rm -f "$part_dir"/*

# Henter de filer på listen ($1, én pr. linje), som ikke allerede findes i $download_dir.
# Hver fil hentes til $part_dir og flyttes først til $download_dir, når wget er lykkedes.
# Tidligere blev der hentet direkte til $download_dir: blev wget afbrudt, lå der en halv fil,
# som næste kørsel sprang over ("findes allerede"), og som blev sendt videre til NAS'en.
download_files() {
    local list=$1 name
    local IFS=$'\n'
    for name in $list; do
        name=$(echo "$name" | tr -d '\r')   # fjern evt. carriage return
        [[ -z "$name" ]] && continue
        [ -e "$download_dir/$name" ] && continue   # allerede hentet helt
        echo "Downloader: $name ..."
        rm -f "$part_dir/$name"
        if wget -nv -P "$part_dir" "${html_url}/${name}" && [ -s "$part_dir/$name" ] \
           && mv "$part_dir/$name" "$download_dir/$name"; then
            :
        else
            echo "Advarsel: Kunne ikke downloade $name fra ${html_url}/${name} - prøves igen ved næste kørsel"
            rm -f "$part_dir/$name"
        fi
    done
    echo "Download-loop afsluttet."
}

# Tjek om port 21 er åben - kun informativt; filerne hentes via HTTP uanset resultatet.
# Bemærk: nmap skal være installeret på systemet (se System/Install.sh).
if command -v nmap >/dev/null 2>&1; then
    echo "Kontrollerer om port 21 (FTP) er åben på $target_ip..."
    if nmap -PN -p 21 "$target_ip" | grep -q "21/tcp open"; then # -PN for at undgå host discovery hvis ICMP er blokeret
        echo "Port 21 er åben på $target_ip."
    else
        echo "Port 21 er ikke åben på $target_ip. Fortsætter alligevel med HTTP download (tjekket er kun informativt)."
    fi
else
    echo "Advarsel: 'nmap' blev ikke fundet. Springer port 21-tjek over og fortsætter med HTTP download."
fi

echo "Forsøger at hente filliste fra: $html_url"

# Hent HTML-indholdet og udtræk MP4-filnavne
mp4_files=$(wget -qO- "$html_url" | \
            grep -oE "href=\"${video_path}/${file_pattern}\"" | \
            sed -E "s|href=\"${video_path}/(.*)\"|\1|")

# Tjek om der blev fundet nogen filnavne
if [[ -z "$mp4_files" ]]; then
    echo "Ingen MP4-filer fundet på siden, eller siden/filnavne kunne ikke udtrækkes korrekt."
else
    echo "Fundne MP4-filer:"
    echo "$mp4_files"
    echo "---"
    echo "Starter download til: $download_dir"
    download_files "$mp4_files"
fi

echo "Script arbejde udført. Forbereder normal afslutning."
# Den sidste "Script afsluttet: $(date)" vil blive håndteret af EXIT trap'en.
exit 0
```
