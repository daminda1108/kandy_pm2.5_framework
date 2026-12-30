#!/usr/bin/env bash
# Scheduled-task wrapper (Kandy_P1v2_ACAG_night): five global satellite files (2.2 GB) inside the free window only, then the city
# values (local, no download).
cd /d/ProjectCD/kandy_pm25 || exit 1
D=data/processed/p1v2/logs; mkdir -p "$D"; export PYTHONUTF8=1
NEXT_NIGHT_RCS=3 MAX_NIGHTS=4 bash scripts/night_window.sh "$D/acag_night.log" p1v2_acag .venv/Scripts/python.exe scripts/p1v2_acag.py fetch || exit 1
.venv/Scripts/python.exe scripts/p1v2_acag.py build >> "$D/acag_night.log" 2>&1
