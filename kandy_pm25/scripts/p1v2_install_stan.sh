#!/usr/bin/env bash
# One-off (P1v2_install_stan task, 00:10, night window): cmdstanpy + C++ toolchain + CmdStan for the Paper 1 v2 curve
# model, and R + metafor/clubSandwich/wildmeta for the confirmatory meta-analysis (plan §8). Everything lands on D:
# (C: is nearly full). Reviewed 2026-12-17 (docs/p1v2_plan/22_review_code.md):
#   * versions pinned (gotcha #93g); pip resolves dependencies only if needed and the freeze is diffed in the log;
#   * toolchain + CmdStan via install_cmdstan(dir=..., compiler=True) (cmdstanpy 2.0 API, keyword-only), NOT
#     install_cxx_toolchain.main({...}) (that submodule is not imported by `import cmdstanpy`, and its dict keys
#     changed across versions); later code must set CMDSTAN and CMDSTAN_TOOLCHAIN (written to stan_paths.env);
#   * exit codes captured explicitly ("$(date) $?" reports date's status, not the step's);
#   * R: winget (no user-scope installer in the manifest, so it may need elevation) with a timeout, then a direct
#     per-user Inno install (/CURRENTUSER) as fallback; Rscript looked up in every place either can put it.
cd /d/ProjectCD/kandy_pm25 || exit 1
log=data/processed/p1v2/logs/install_stan.log
mkdir -p data/processed/p1v2/logs /d/Programs/tmp /d/Programs/cmdstan /d/Programs/R/library
export TMP='D:\Programs\tmp' TEMP='D:\Programs\tmp' PIP_CACHE_DIR='E:\caches\pip'
PY=.venv/Scripts/python.exe
CMDSTAN_DIR='D:/Programs/cmdstan'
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
{
  echo "=== $(date) R start"
  RV=4.6.2
  find_rs() { ls -d "/d/Programs/R/R-$RV/bin/Rscript.exe" "$(cygpath -u "$LOCALAPPDATA")/Programs/R/R-$RV/bin/Rscript.exe" \
                    "/c/Program Files/R/R-$RV/bin/Rscript.exe" 2>/dev/null | head -1; }
  RS=$(find_rs)
  if [ -z "$RS" ]; then
    timeout 1800 winget install --id RProject.R --version $RV --silent --disable-interactivity \
      --accept-package-agreements --accept-source-agreements --location "D:\\Programs\\R\\R-$RV"
    echo "winget rc=$?"
    RS=$(find_rs)
  fi
  if [ -z "$RS" ]; then                 # per-user Inno install, no elevation
    inst=/d/Programs/tmp/R-$RV-win.exe
    curl -fsSL --retry 3 -o "$inst" "https://cloud.r-project.org/bin/windows/base/old/$RV/R-$RV-win.exe"
    echo "b0b0053baa1963b6d8a28c9642d50107ef9ce2f41c8b9a90e952846c8918b38a  $inst" | sha256sum -c - && \
      timeout 1800 "$inst" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /CURRENTUSER "/DIR=D:\\Programs\\R\\R-$RV"
    echo "inno rc=$?"
    RS=$(find_rs)
  fi
  echo "Rscript: ${RS:-NOT FOUND}"
  if [ -n "$RS" ]; then
    R_LIBS_USER='D:/Programs/R/library' "$RS" -e "install.packages(c('metafor','clubSandwich','wildmeta','jsonlite','arrow'), lib='D:/Programs/R/library', repos='https://cloud.r-project.org'); for (p in c('metafor','clubSandwich','wildmeta')) library(p, lib.loc='D:/Programs/R/library', character.only=TRUE); print(sapply(c('metafor','clubSandwich','wildmeta','jsonlite','arrow'), function(p) as.character(packageVersion(p, lib.loc='D:/Programs/R/library')))); cat('R packages OK\n')"
    rc=$?
  else
    rc=1
  fi
  echo "=== $(date) R exit $rc"
} >> "$log" 2>&1
