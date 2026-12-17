#!/usr/bin/env bash
# Scheduled-task wrapper (P1v2_fetch_night): runs every Paper 1 v2 download inside the free window.
# night_window.sh repeats night after night until p1v2_fetch.py exits 0 (MAX_NIGHTS 4).
cd /d/ProjectCD/kandy_pm25 || exit 1
mkdir -p data/processed/p1v2/logs
[ -f scripts/p1v2_fetch.py ] || { echo "$(date) p1v2_fetch.py missing" >> data/processed/p1v2/logs/fetch_night.log; exit 1; }
# exit 3 = transient failures left: retry in the NEXT window (not 5 min later), so one bad source cannot use up MAX_NIGHTS
NEXT_NIGHT_RCS=3 MAX_NIGHTS=4 bash scripts/night_window.sh data/processed/p1v2/logs/fetch_night.log p1v2_fetch \
  .venv/Scripts/python.exe scripts/p1v2_fetch.py all
