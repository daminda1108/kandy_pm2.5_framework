#!/usr/bin/env bash
# One-off (P1v2_install_stan task, night window): cmdstanpy + C++ toolchain + CmdStan for the Paper 1 v2 curve model.
cd /d/ProjectCD/kandy_pm25 || exit 1
log=data/processed/p1v2/logs/install_stan.log
{
  echo "=== $(date) start"
  .venv/Scripts/python.exe -m pip install --upgrade cmdstanpy arviz
  .venv/Scripts/python.exe -c "import cmdstanpy; cmdstanpy.install_cxx_toolchain.main({'version': None, 'dir': None, 'silent': True, 'no_make': False, 'verbose': True})" || echo "toolchain step returned non-zero"
  .venv/Scripts/python.exe -c "import cmdstanpy; cmdstanpy.install_cmdstan(cores=3, progress=False, verbose=True)"
  .venv/Scripts/python.exe -c "import cmdstanpy; print('cmdstan path', cmdstanpy.cmdstan_path())"
  echo "=== $(date) exit $?"
} >> "$log" 2>&1
# R + metafor/clubSandwich for the confirmatory three-level meta-analysis (Paper 1 v2 plan §8), into D:\Programs\R
{
  echo "=== $(date) R start"
  winget install --id RProject.R --version 4.6.2 --silent --accept-package-agreements --accept-source-agreements --location 'D:\Programs\R\R-4.6.2'
  RS=$(ls -d /d/Programs/R/R-4.6.2/bin/Rscript.exe "/c/Program Files/R/R-4.6.2/bin/Rscript.exe" 2>/dev/null | head -1)
  echo "Rscript: $RS"
  mkdir -p /d/Programs/R/library
  R_LIBS_USER='D:/Programs/R/library' "$RS" -e "install.packages(c('metafor','clubSandwich','jsonlite','arrow'), lib='D:/Programs/R/library', repos='https://cloud.r-project.org'); library(metafor, lib.loc='D:/Programs/R/library'); library(clubSandwich, lib.loc='D:/Programs/R/library'); cat('R packages OK\n')"
  echo "=== $(date) R exit $?"
} >> "$log" 2>&1
