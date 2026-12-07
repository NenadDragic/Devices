#!/bin/bash
# Version:      1.1
# Date:         2026-12-07
# Test Run:
# Developper:   Nenad(a)dragic(.)com
#
# DatoSortFiles.sh — flytter Loppe-CSV'er i /home/admina/Loppe til
# datomapper og beholder den ældste fil pr. dato i roden. Kræver bash.

cd /home/admina/Loppe || exit 1

# Move all root CSVs to date folders, keeping the oldest per date in root
shopt -s nullglob
declare -A seen=()
for csv in ./[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]_*.csv; do
  date="${csv:2:10}"
  [[ -n "${seen[$date]:-}" ]] && continue
  seen[$date]=1
  files=(./"${date}"_*.csv)   # globs are already sorted
  # Keep the first (oldest) in root, move the rest
  for f in "${files[@]:1}"; do
    mkdir -p "./$date"
    mv -n "$f" "./$date/"
    [[ -e "$f" ]] && echo "Skipped: '$f' (already exists in ./$date/)" >&2
  done
done
