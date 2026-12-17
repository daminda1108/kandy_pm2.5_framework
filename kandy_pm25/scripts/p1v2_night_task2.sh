#!/usr/bin/env bash
# Scheduled-task wrapper (P1v2_fetch2_night): the remaining Paper 1 v2 acquisitions (p1v2_fetch2.py all) inside the
# free window. night_window.sh repeats night after night until p1v2_fetch2.py exits 0 (MAX_NIGHTS 6).
# Not registered as a scheduled task here (user does that).
cd /d/ProjectCD/kandy_pm25 || exit 1
mkdir -p data/processed/p1v2/logs
[ -f scripts/p1v2_fetch2.py ] || { echo "$(date) p1v2_fetch2.py missing" >> data/processed/p1v2/logs/fetch2_night.log; exit 1; }
MAX_NIGHTS=6 bash scripts/night_window.sh data/processed/p1v2/logs/fetch2_night.log p1v2_fetch2 \
  .venv/Scripts/python.exe scripts/p1v2_fetch2.py all
