#!/usr/bin/env bash
#
# geoip-update.sh -- henter/opdaterer DB-IP Lite GeoIP2-databaserne
# (by + ASN) som GoAccess bruger til land/udbyder-data.
#
# Brug:
#   ./geoip-update.sh              # hent denne maaneds udgave hvis nyere
#   ./geoip-update.sh --check      # vis kun tilgaengelig maaned, hent ikke
#   ./geoip-update.sh --force      # hent igen selv om filerne er friske
#
# DB-IP Lite udgives af db-ip.com omkring den 1. i hver maaned og
# kraever ikke login. Licens: Creative Commons Attribution 4.0
# (https://db-ip.com/db/lite.php)
#
# goaccess.conf peger paa FASTE filnavne (dbip-city-lite.mmdb og
# dbip-asn-lite.mmdb), saa goaccess.conf skal aldrig rettes -- dette
# script henter den nye maaneds fil, verificerer den, og udskifter
# derefter indholdet under de samme faste navne.
#
# Kraever sudo, fordi /usr/local/share/GeoIP ejes af root (samme mappe
# goaccess-build.sh installerer til). Koeres scriptet fra cron, skal
# sudo kunne koeres uden password for denne kommando (visudo).
#
set -euo pipefail

GEOIP_DIR="${GEOIP_DIR:-/usr/local/share/GeoIP}"
CHECK_ONLY="no"
FORCE="no"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --check)   CHECK_ONLY="yes"; shift ;;
    --force)   FORCE="yes"; shift ;;
    -h|--help) sed -n '2,17p' "$0"; exit 0 ;;
    *) echo "Ukendt flag: $1" >&2; exit 1 ;;
  esac
done

say() { printf '\n\033[1m== %s\033[0m\n' "$*"; }

THIS_MONTH="$(date +%Y-%m)"
LAST_MONTH="$(date -d 'last month' +%Y-%m)"

STAMP_FILE="$GEOIP_DIR/.dbip-lite-version"

CURRENT="ingen"
if [[ -f "$STAMP_FILE" ]]; then
  CURRENT="$(cat "$STAMP_FILE")"
fi

say "Version"
echo "  Installeret : $CURRENT"
echo "  Denne maaned: $THIS_MONTH"

if [[ "$CHECK_ONLY" == "yes" ]]; then
  exit 0
fi

if [[ "$CURRENT" == "$THIS_MONTH" && "$FORCE" != "yes" ]]; then
  echo
  echo "Allerede paa $THIS_MONTH. Brug --force for at hente igen."
  exit 0
fi

WORK_DIR="$(mktemp -d)"
trap 'rm -rf "$WORK_DIR"' EXIT

# DB-IP udgiver den nye maaneds fil omkring den 1. -- hvis denne
# maaneds fil endnu ikke findes (lige skiftet dato), proeves forrige
# maaned i stedet, saa scriptet ikke fejler unoedvendigt i overgangen.
fetch_one() {
  local kind="$1" month url dest
  for month in "$THIS_MONTH" "$LAST_MONTH"; do
    dest="$WORK_DIR/dbip-${kind}-lite.mmdb"
    url="https://download.db-ip.com/free/dbip-${kind}-lite-${month}.mmdb.gz"
    say "Henter dbip-${kind}-lite (${month})"
    if curl -fSL --retry 3 --max-time 60 -o "${dest}.gz" "$url"; then
      if ! gzip -t "${dest}.gz" 2>/dev/null; then
        echo "FEJL: defekt arkiv for ${kind}-${month}" >&2
        return 1
      fi
      gunzip -f "${dest}.gz"
      echo "$month" > "$WORK_DIR/.month-${kind}"
      return 0
    fi
    echo "  ikke fundet for $month, proever tidligere maaned..." >&2
  done
  echo "FEJL: kunne ikke hente dbip-${kind}-lite for hverken $THIS_MONTH eller $LAST_MONTH" >&2
  return 1
}

fetch_one city
fetch_one asn

# Begge hentet og verificeret -- byt dem ind under de faste navne
# goaccess.conf peger paa. mv inden for samme maalmappe er atomisk.
say "Installerer til $GEOIP_DIR"
sudo mkdir -p "$GEOIP_DIR"
sudo mv -f "$WORK_DIR/dbip-city-lite.mmdb" "$GEOIP_DIR/dbip-city-lite.mmdb"
sudo mv -f "$WORK_DIR/dbip-asn-lite.mmdb"  "$GEOIP_DIR/dbip-asn-lite.mmdb"

INSTALLED_MONTH="$(cat "$WORK_DIR/.month-city" 2>/dev/null || echo "$THIS_MONTH")"
echo "$INSTALLED_MONTH" | sudo tee "$STAMP_FILE" >/dev/null

echo
echo "Faerdig. dbip-city-lite.mmdb og dbip-asn-lite.mmdb opdateret til $INSTALLED_MONTH."
echo "Genbyg rapporterne for at se det:  ~/bin/sync-logs.sh --force"
