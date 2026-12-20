#!/usr/bin/env bash
# One-off night job (2026-12-20): OSM roads + industry for the centres still missing them, via the ohsome API
# (p1v2_fetch2.py osm_targeted), inside the free window. Resumes night after night (MAX_NIGHTS 3) until every centre
# is done. Exit 3 (PENDING: ohsome daily quota stop, or the nightly `all` run holding the osm_targeted lock) waits for
# the next window instead of retrying every 5 min. In parallel, the R packages the p1v2 engine test needs
# (metafor, clubSandwich; CRAN), so that download also stays inside the window.
# Launch detached with D:\Program Files\Git\bin\bash.exe (gotcha #116).
cd /d/ProjectCD/kandy_pm25 || exit 1
mkdir -p data/processed/p1v2/logs
RS="/d/Program Files/R/R-4.5.1/bin/Rscript.exe"
MAX_NIGHTS=1 bash scripts/night_window.sh data/processed/p1v2/logs/r_pkgs_night.log Rscript \
  "$RS" -e "install.packages(c('metafor','clubSandwich'), lib=Sys.getenv('R_LIBS_USER'), repos='https://cloud.r-project.org'); quit(status = !all(sapply(c('metafor','clubSandwich'), requireNamespace, quietly = TRUE)))" &
MAX_NIGHTS=3 NEXT_NIGHT_RCS=3 bash scripts/night_window.sh data/processed/p1v2/logs/osm_night.log p1v2_fetch2 \
  .venv/Scripts/python.exe scripts/p1v2_fetch2.py osm_targeted
wait
