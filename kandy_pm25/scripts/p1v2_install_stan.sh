#!/usr/bin/env bash
# One-off (P1v2_install_stan task, 00:10, night window): cmdstanpy + C++ toolchain + CmdStan for the Paper 1 v2 curve
# model, and R + metafor/clubSandwich/wildmeta for the confirmatory meta-analysis (plan §8). Everything lands on D:
# (C: is nearly full). Reviewed 2026-12-17 (docs/p1v2_plan/22_review_code.md):
#   * versions pinned (gotcha #93g); pip resolves dependencies only if needed and the freeze is diffed in the log;
#   * toolchain + CmdStan via install_cmdstan(dir=..., compiler=True) (cmdstanpy 2.0 API, keyword-only), NOT
#     install_cxx_toolchain.main({...}) (that submodule is not imported by `import cmdstanpy`, and its dict keys
#     changed across versions); later code must set CMDSTAN and CMDSTAN_TOOLCHAIN (written to stan_paths.env);
#   * exit codes captured explicitly ("$(date) $?" reports date's status, not the step's);
#   * R (P8, 2026-12-18): the 00:31 run failed (winget tried to "upgrade" the machine-wide R 4.5.1, which needs
#     admin; the Inno fallback returned 2). Now: use the EXISTING R 4.5.x (registry InstallPath, then the usual
#     roots), never winget, never upgrade; packages into D:/Programs/R/library. Downstream R code must set
#     R_LIBS_USER=D:/Programs/R/library.
#   * CmdStan finished 2026-12-18 00:31 (stan_paths.env written): that block is skipped on a re-run.
cd /d/ProjectCD/kandy_pm25 || exit 1
log=data/processed/p1v2/logs/install_stan.log
mkdir -p data/processed/p1v2/logs /d/Programs/tmp /d/Programs/cmdstan /d/Programs/R/library
export TMP='D:\Programs\tmp' TEMP='D:\Programs\tmp' PIP_CACHE_DIR='E:\caches\pip'
PY=.venv/Scripts/python.exe
CMDSTAN_DIR='D:/Programs/cmdstan'
if [ -s data/processed/p1v2/stan_paths.env ]; then
  echo "=== $(date) cmdstan already installed ($(tr '\n' ' ' < data/processed/p1v2/stan_paths.env)); skipped" >> "$log"
else
{
  echo "=== $(date) start"
  $PY -m pip freeze > data/processed/p1v2/logs/pip_freeze_before_stan.txt
  $PY -m pip install --upgrade-strategy only-if-needed "cmdstanpy==2.0.0" "arviz==0.23.4"; rc=$?
  echo "pip rc=$rc"
  $PY -m pip freeze > data/processed/p1v2/logs/pip_freeze_after_stan.txt
  echo "--- pip freeze diff (before -> after):"
  diff data/processed/p1v2/logs/pip_freeze_before_stan.txt data/processed/p1v2/logs/pip_freeze_after_stan.txt
  $PY -c "
import cmdstanpy, sys
print('cmdstanpy', cmdstanpy.__version__)
ok = cmdstanpy.install_cmdstan(dir='$CMDSTAN_DIR', compiler=True, cores=3, progress=False, verbose=True)
print('install_cmdstan returned', ok)
p = cmdstanpy.cmdstan_path(); print('cmdstan path', p)
try:
    from cmdstanpy.utils import cxx_toolchain_path
    print('toolchain', cxx_toolchain_path(None, '$CMDSTAN_DIR'))
except Exception as e:
    print('toolchain lookup failed:', type(e).__name__, e)
open('data/processed/p1v2/stan_paths.env', 'w').write(f'CMDSTAN={p}\nCMDSTAN_TOOLCHAIN_DIR=$CMDSTAN_DIR\n')
sys.exit(0 if ok else 1)
"; rc=$?
  echo "=== $(date) cmdstan exit $rc"
} >> "$log" 2>&1
fi
{
  echo "=== $(date) R start"
  # existing R first: registry InstallPath, then the usual roots; never upgrade (machine-wide 4.5.1 needs admin)
  reg=$(powershell -NoProfile -Command "(Get-ItemProperty 'HKLM:\Software\R-core\R','HKCU:\Software\R-core\R' -ErrorAction SilentlyContinue | Select-Object -First 1).InstallPath" | tr -d '\r')
  RS=""
  for c in "${reg:+$(cygpath -u "$reg")/bin/Rscript.exe}" /d/Program\ Files/R/R-4.5*/bin/Rscript.exe \
           /c/Program\ Files/R/R-4.5*/bin/Rscript.exe /d/Programs/R/R-4.5*/bin/Rscript.exe; do
    [ -n "$c" ] && [ -x "$c" ] && { RS="$c"; break; }
  done
  echo "Rscript: ${RS:-NOT FOUND}"
  if [ -z "$RS" ]; then echo "no R 4.5.x found: install by hand (admin), do not automate"; rc=1
  else
    "$RS" --version
    R_LIBS_USER='D:/Programs/R/library' "$RS" -e "install.packages(c('metafor','clubSandwich','wildmeta','arrow'), lib='D:/Programs/R/library', repos='https://cloud.r-project.org', type='binary'); for (p in c('metafor','clubSandwich','wildmeta','jsonlite','arrow')) library(p, lib.loc=c('D:/Programs/R/library', .libPaths()), character.only=TRUE); print(sapply(c('metafor','clubSandwich','wildmeta','arrow'), function(p) as.character(packageVersion(p, lib.loc='D:/Programs/R/library'))))"
    rc=$?
  fi
  echo "=== $(date) R exit $rc"
} >> "$log" 2>&1
