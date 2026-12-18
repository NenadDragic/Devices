#!/usr/bin/env bash
# Version:      1.0
# Date:         2026-12-18
# Test Run:
# Developper:   Nenad(a)dragic(.)com

# Idrive_Check.sh - natligt tjek af IDrive-backuppen på ws-ubus-misc
#
# Fanger natkørsler, der ender med "Success", men har sprunget filer over:
#   1. Seneste planlagte kørsel findes, er færdig og ikke for gammel.
#   2. IDrives "Files considered for backup" sammenlignes med et uafhængigt
#      antal fra find: filer i backupsættet, der fandtes, da kørslen startede
#      (ctime <= starttid), med de samme udelukkelser som IDrive bruger.
#   3. Filer, der er kommet til eller ændret mellem forrige og seneste
#      natkørsel, skal stå i en IDrive-log siden forrige natkørsel.
#
# Backupsæt og udelukkelser læses fra headeren i IDrives egen log, så
# tjekket følger med, hvis du ændrer backupsættet.
#
# Brug:   Idrive_Check.sh [--no-wait]
#         Køres hver morgen kl. 06:30 af idrive-check.timer (systemd).
#         Lokale indstillinger (fx MAIL_TO) står i /etc/default/idrive-check.
# Exit:   0 = OK, 1 = ADVARSEL, 2 = ALARM, 3 = tjekket kunne ikke gennemføres
#
# Indstillinger kan overskrives med miljøvariabler (fx i systemd-unit'en).

set -uo pipefail
export LC_ALL=C

IDRIVE_PROFILE="${IDRIVE_PROFILE:-/opt/IDriveForLinux/idriveIt/user_profile/misc/famdragic@gmail.com}"
BACKUP_SET="${BACKUP_SET:-DefaultBackupSet}"
TOLERANCE="${TOLERANCE:-10}"          # tilladt forskel i antal filer før ALARM
MAX_AGE_H="${MAX_AGE_H:-26}"           # seneste natkørsel må højst være så gammel
WAIT_MAX_MIN="${WAIT_MAX_MIN:-360}"    # vent op til så længe, hvis natkørslen stadig kører
WAIT_STEP_MIN="${WAIT_STEP_MIN:-15}"
MAX_LIST="${MAX_LIST:-30}"             # maks. antal filnavne i rapporten
MAIL_TO="${MAIL_TO:-}"                 # tom = ingen mail (kræver en virkende sendmail)
MAIL_ON_OK="${MAIL_ON_OK:-0}"          # 1 = send også mail, når alt er OK
STATE_DIR="${STATE_DIRECTORY:-${XDG_STATE_HOME:-$HOME/.local/state}/idrive-check}"

[[ ${1:-} == --no-wait ]] && WAIT_MAX_MIN=0
(( WAIT_STEP_MIN < 1 )) && WAIT_STEP_MIN=1

LOG_DIR="$IDRIVE_PROFILE/Backup/$BACKUP_SET/LOGS"
TRACE="$IDRIVE_PROFILE/.trace/traceLog.txt"
HOST=$(hostname -s)

level=0
report=()
say()   { report+=("$*"); }
warn()  { report+=("ADVARSEL: $*"); (( level < 1 )) && level=1; }
alarm() { report+=("ALARM: $*"); level=2; }

tmp=$(mktemp -d) || exit 3
trap 'rm -rf "$tmp"' EXIT

finish() {   # $1 = exitkode (valgfri)
    local code=${1:-$level} status
    case $code in 0) status=OK ;; 1) status=ADVARSEL ;; 2) status=ALARM ;; *) status=FEJL ;; esac

    {
        echo "IDrive-tjek på $HOST $(date '+%F %T'): $status"
        echo
        printf '%s\n' "${report[@]}"
    } > "$tmp/report"
    cat "$tmp/report"

    if mkdir -p "$STATE_DIR" 2>/dev/null; then
        cp "$tmp/report" "$STATE_DIR/last.txt"
        printf '%s %s considered=%s find=%s diff=%s nye_uden_log=%s\n' \
            "$(date '+%F %T')" "$status" "${considered:-?}" "${total:-?}" \
            "${diff:-?}" "${nmiss:-?}" >> "$STATE_DIR/history.log"
    fi

    if [[ -n $MAIL_TO ]] && { (( code > 0 )) || (( MAIL_ON_OK )); }; then
        if command -v sendmail >/dev/null; then
            {
                printf 'To: %s\nSubject: IDrive-tjek %s: %s\n' "$MAIL_TO" "$HOST" "$status"
                printf 'Content-Type: text/plain; charset=UTF-8\n\n'
                cat "$tmp/report"
            } | sendmail -t || echo "Mail kunne ikke sendes"
        else
            echo "MAIL_TO er sat, men sendmail findes ikke - ingen mail sendt"
        fi
    fi
    exit "$code"
}
fail() { alarm "$*"; finish 3; }

# Lognavne ser ud som <epoch>_<Status>_<Scheduled|Manual>, sorteret efter tid
list_logs() {   # $1 = regex for kørselstype
    find "$LOG_DIR" -maxdepth 1 -type f -printf '%f\n' 2>/dev/null \
        | grep -E "^[0-9]+_.+_${1}\$" | sort -n
}
# shellcheck disable=SC2001
glob_escape() { sed 's/[][*?\\]/\\&/g' <<<"$1"; }

[[ -d $LOG_DIR && -r $LOG_DIR ]] \
    || fail "kan ikke læse IDrive-loggene i $LOG_DIR (kør som den bruger, IDrive kører som, eller som root)"

# --- 1. Find seneste natkørsel, og vent hvis den stadig kører -------------
waited=0
while :; do
    mapfile -t sched < <(list_logs Scheduled)
    (( ${#sched[@]} )) || fail "ingen planlagte kørsler i $LOG_DIR"
    latest=${sched[-1]}
    start=${latest%%_*}
    rest=${latest#*_}
    jobstatus=${rest%_*}
    if [[ $jobstatus == Running ]] && (( $(date +%s) - start < MAX_AGE_H * 3600 )) \
        && (( waited < WAIT_MAX_MIN )); then
        sleep $(( WAIT_STEP_MIN * 60 ))
        waited=$(( waited + WAIT_STEP_MIN ))
        continue
    fi
    break
done

log="$LOG_DIR/$latest"
[[ -r $log ]] || fail "kan ikke læse $log"
age=$(( $(date +%s) - start ))
say "Seneste natkørsel: $(date -d "@$start" '+%F %T')  status: $jobstatus  (log: $latest)"

(( age > MAX_AGE_H * 3600 )) \
    && alarm "seneste natkørsel startede for $(( age / 3600 )) timer siden - er den planlagte kørsel holdt op?"
case $jobstatus in
    Success) ;;
    Running) warn "natkørslen kører stadig efter $waited minutters ventetid - tallene er ikke endelige" ;;
    Success*) warn "natkørslen har status '$jobstatus' - ikke en ren Success" ;;
    *) alarm "natkørslen endte med status '$jobstatus'" ;;
esac

num() { grep -aoE "$1 *: *[0-9]+" "$log" | tail -1 | grep -oE '[0-9]+$'; }
considered=$(num 'Files considered for backup')
backed=$(num 'Files backed up now')
present=$(num 'Files already present in your account')
failedn=$(num 'Files failed to backup')
say "IDrive: considered=${considered:-?} backed_up=${backed:-?} already_present=${present:-?} failed=${failedn:-?}"
[[ -n $failedn ]] && (( failedn > 0 )) && warn "$failedn filer fejlede i natkørslen"

# Backupsæt og udelukkelser fra logheaderen
mapfile -t items < <(awk '
    /^\[(Directories|Files)\]/ { f = 1; next }
    /^\[/ || /^[[:space:]]*$/  { f = 0 }
    f { sub(/^[[:space:]]+/, ""); sub(/[[:space:]]+$/, ""); if ($0 != "") print }' "$log")
mapfile -t excl < <(awk '
    /^\[(Propagated exclude|User excluded) items:\]/ { f = 1; next }
    /^\[/ || /^[[:space:]]*$/ { f = 0 }
    f { sub(/^[[:space:]]+/, ""); sub(/[[:space:]]+$/, "")
        if ($0 != "" && $0 != "No item.") print }' "$log")
hidden=0
grep -aq 'Exclude hidden files/folders: Enabled' "$log" && hidden=1

if (( ${#items[@]} == 0 )); then
    [[ $jobstatus == Running ]] && finish
    fail "kunne ikke læse backupsættet fra loggen - har IDrive ændret logformatet?"
fi

prune=()
for x in "${excl[@]}"; do
    (( ${#prune[@]} )) && prune+=(-o)
    if [[ $x == /* ]]; then
        prune+=(-path "$(glob_escape "${x%/}")")
    else
        prune+=(-path "*$(glob_escape "$x")*")
    fi
done
if (( hidden )); then
    (( ${#prune[@]} )) && prune+=(-o)
    prune+=(-name '.*')
fi
say "Udelukket: ${excl[*]:-(intet)}$( (( hidden )) && echo ' + skjulte filer')"

# --- 2. Uafhaengig optælling (et enkelt find pr. mappe) --------------------
prev_start=0
(( ${#sched[@]} >= 2 )) && prev_start=${sched[-2]%%_*}
: > "$tmp/new"
total=0
say ""
say "Filer, der fandtes ved kørslens start:"
for it in "${items[@]}"; do
    if [[ -d $it ]]; then
        ls -A "$it" >/dev/null 2>&1      # udløs automount
        fstype=$(findmnt -n -o FSTYPE -T "$it" 2>/dev/null | tail -1)
        if [[ -z $fstype || $fstype == autofs ]]; then
            alarm "$it er ikke monteret - optællingen springes over for den mappe"
            continue
        fi
    elif [[ ! -e $it ]]; then
        alarm "$it findes ikke"
        continue
    fi

    if (( ${#prune[@]} )); then
        find "$it" \( "${prune[@]}" \) -prune -o -type f -printf '%C@\t%p\n' 2>"$tmp/err"
    else
        find "$it" -type f -printf '%C@\t%p\n' 2>"$tmp/err"
    fi | awk -F'\t' -v s="$start" -v p="$prev_start" -v out="$tmp/new" '
            $1 <= s { n++ }
            p > 0 && $1 > p && $1 <= s { print $2 >> out }
            END { print n + 0 }' > "$tmp/count"
    n=$(<"$tmp/count")
    total=$(( total + n ))

    errs=$(wc -l < "$tmp/err")
    (( errs > 0 )) && warn "find fik $errs fejl i $it, fx: $(head -1 "$tmp/err")"

    trace_n=""
    if [[ -r $TRACE ]]; then
        trace_n=$(grep -aF "sync files under dir '${it%/}'" "$TRACE" | tail -1 | grep -oE '[0-9]+$')
    fi
    say "  $(printf '%-30s %9d' "$it" "$n")${trace_n:+   (IDrive-trace: $trace_n)}"
done
say "  $(printf '%-30s %9d' "I alt" "$total")"

if [[ -n $considered ]]; then
    diff=$(( total - considered ))
    if (( diff > TOLERANCE )); then
        alarm "IDrive tog $diff filer FÆRRE med end find ser (tolerance $TOLERANCE). Se fordelingen pr. mappe ovenfor."
    elif (( diff < -TOLERANCE )); then
        warn "IDrive talte $(( -diff )) filer flere end find - læses udelukkelserne rigtigt?"
    else
        say "Forskel find - IDrive: $diff (inden for tolerancen $TOLERANCE)"
    fi
elif [[ $jobstatus != Running ]]; then
    alarm "fandt ikke 'Files considered for backup' i loggen"
fi

# --- 3. Nye/ændrede filer siden forrige natkørsel skal stå i en log -------
if (( prev_start > 0 )); then
    sort -u "$tmp/new" > "$tmp/new.s"
    nnew=$(wc -l < "$tmp/new.s")
    nmiss=0
    if (( nnew > 0 )); then
        logs=()
        while IFS= read -r f; do
            (( ${f%%_*} >= prev_start )) && logs+=("$LOG_DIR/$f")
        done < <(list_logs '[A-Za-z]+')
        sed 's/.*/[&]/' "$tmp/new.s" > "$tmp/pat"
        grep -ahoF -f "$tmp/pat" "${logs[@]}" 2>/dev/null \
            | sed 's/^\[//; s/\]$//' | sort -u > "$tmp/found"
        comm -23 "$tmp/new.s" "$tmp/found" > "$tmp/missing"
        nmiss=$(wc -l < "$tmp/missing")
    fi
    say ""
    say "Nye/ændrede filer siden forrige natkørsel ($(date -d "@$prev_start" '+%F %T')): $nnew, heraf $nmiss uden spor i IDrives logs"
    if (( nmiss > 0 )); then
        warn "$nmiss nye/ændrede filer står ikke i nogen IDrive-log siden forrige natkørsel:"
        while IFS= read -r f; do say "    $f"; done < <(head -n "$MAX_LIST" "$tmp/missing")
        (( nmiss > MAX_LIST )) && say "    ... og $(( nmiss - MAX_LIST )) mere"
    fi
fi

finish
