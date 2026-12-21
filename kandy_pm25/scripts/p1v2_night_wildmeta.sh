#!/usr/bin/env bash
# One-off night job (2026-12-20): install wildmeta from CRAN inside the free window, after p1v2_night_osm.sh has
# installed metafor and clubSandwich at 00:05 (starts 00:30 so the two installs never lock the same library).
# Launch detached with D:\Program Files\Git\bin\bash.exe (gotcha #116).
cd /d/ProjectCD/kandy_pm25 || exit 1
mkdir -p data/processed/p1v2/logs
RS="/d/Program Files/R/R-4.5.1/bin/Rscript.exe"
NIGHT_START=00:30 MAX_NIGHTS=1 bash scripts/night_window.sh data/processed/p1v2/logs/r_wildmeta_night.log Rscript \
  "$RS" -e "pk <- c('metafor','clubSandwich','wildmeta'); miss <- pk[!sapply(pk, requireNamespace, quietly = TRUE)]; if (length(miss)) install.packages(miss, lib=Sys.getenv('R_LIBS_USER'), repos='https://cloud.r-project.org'); print(sapply(pk, function(p) as.character(packageVersion(p)))); quit(status = !all(sapply(pk, requireNamespace, quietly = TRUE)))"
