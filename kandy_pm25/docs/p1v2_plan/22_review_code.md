# 22 — Hostile code review of the Paper 1 v2 data stage (2026-12-17)

**Scope.** `scripts/p1v2_panel.py`, `scripts/tests/test_p1v2_panel.py`, `scripts/p1v2_fetch.py`,
`scripts/p1v2_night_task.sh`, `scripts/p1v2_install_stan.sh`, and `scripts/night_guard.py` / `scripts/night_window.sh`
as they are used. Checked against the frozen plan `12_INTEGRATED_PLAN_v2.md` (with §16's carry-over of
`10_INTEGRATED_PLAN.md` §2.2) and `audit_2026-12-16/p1_review_data_panel.md` §9.

**State.** The tonight-path fixes (fetch, night task, night window, install) were committed by the lead in `5c2848b` and
are **frozen until 06:45 on 2026-12-18**. Anything further for those four files is listed as a proposal in §4. The panel
and its tests changed after that commit and are **not committed**.

**Verification.**
- `pytest scripts/tests/test_p1v2_panel.py`: **33 pass**. That is 23 original tests, 2 adapted to the new rules, and
  10 new regression tests.
- `p1v2_fetch.py --dry-run all` (18:26): every source resolves, rc 0 (§2.3). Re-run at 22:07 for `taiwan`, `aqs` and
  `ucdb` after the redaction change.
- `bash -n` passes on all three shell scripts. They use LF line endings.
- `night_window.sh` was exercised on a 2-minute synthetic window (§2.1).
- The GHSL export function was run with `getInfo` on Kandy, Paris and an ocean point; it works, including the
  empty-result branch.
- Cascade: legacy parity is exact; r22 changes are explained in §3.5.

---

## 1. Tonight's run (00:05 window): findings and fixes (committed in `5c2848b`)

| # | file | finding | severity | fix |
|---|---|---|---|---|
| N1 | `night_window.sh` | **Every non-zero exit re-ran after 300 s inside the same window, and each re-run counted as a "night".** If `night_guard` returned 75 at 06:30 (the 15-min margin), the job re-ran at 06:35 and 06:40, both exiting 75 at once, so one night used up **3 of `MAX_NIGHTS=4`**. If any source stayed pending (exit 3: for example, EEA metadata returning 503, which it did today), the whole `all` run looped every ~5 min plus its run time, and could exhaust all 4 nights in the first window. | **high** | 75 now always waits for the next window. Codes in the new optional `NEXT_NIGHT_RCS` do too; `p1v2_night_task.sh` sets `NEXT_NIGHT_RCS=3`. Other codes keep the old 300 s re-run. Tested: 75 → "next window"; 5 → re-run. |
| N1b | `night_window.sh` | Header comment said STOP 03:50; the code says 06:45. | doc | corrected |
| F1 | `p1v2_fetch.py` | Credential leak path: `main()` logged `str(e)[:200]`, and a `requests` connection error quotes the full URL, including `?api_key=…` (Taiwan MOENV dry-run probe). | medium | `redact()` strips `?/&` key/token/password values from every logged line (verified on a synthetic message). |
| F2 | `p1v2_fetch.py` | Nothing checked the deadline before a source started, so the metadata calls of every source ran after the window closed. | low | `guard()` runs before each source (not in a dry run). |
| F3 | `p1v2_fetch.py` | `download()` retried 401/403/404/410 four times with back-off, and an unpublished AQS year left the run pending forever (exit 3 every night). | low | Permanent HTTP codes are not retried; AQS 404 = "not published, skip". |
| F4 | `p1v2_fetch.py` | Taiwan: after `COMPLETE`, a re-run re-requested the page past the end. | low (no key yet) | returns early on `COMPLETE` |
| F5 | `p1v2_fetch.py` | No provenance: the data-freeze manifest had no URL, size, sha256 or download time per unit, and partial-year files (2026 AQS, MonitorAr) are frozen at whatever the night fetched. | medium | `raw/provenance.jsonl`: one line per finished unit (query string stripped). |
| F6 | `p1v2_fetch.py` | **The frozen plan's city unit is GHS-UCDB R2024A** (v2 §16, v1 D19), but no fetch source existed for it. | **high** (spec) | New `ucdb` source: V1-2 zip, HEAD 200, 276,662,440 B, size-checked after download, placed before `eea`. |
| F7 | `p1v2_fetch.py` (GHSL export) | The SMOD export vectorised inside a **30 km** buffer, so every urban centre was clipped to a disc ≤ 60 km across, which is exactly the R7 cap: large metros could never fail R7. | **high** (for the SMOD stand-in) | Region is 75 km. The nearest patch must still be ≤ 30 km from the candidate (§9). The panel flags polygons that reach the region edge (§3). |
| I1 | `p1v2_install_stan.sh` | `import cmdstanpy; cmdstanpy.install_cxx_toolchain.main({...})`: `import cmdstanpy` does not import that submodule (an AttributeError at best), and the dict keys are internal. Verified against the cmdstanpy source (2.0.0 is the PyPI release). | **high** | `install_cmdstan(dir='D:/Programs/cmdstan', compiler=True, cores=3, ...)`. In 2.0 these are keyword-only; `compiler=True` installs RTools into `dir` on Windows. Paths are written to `data/processed/p1v2/stan_paths.env`. |
| I2 | install | `pip install --upgrade cmdstanpy arviz` was unpinned (gotcha #93g). | medium | `cmdstanpy==2.0.0`, `arviz==0.23.4`, `--upgrade-strategy only-if-needed`; the `pip freeze` diff is logged. |
| I3 | install | `echo "=== $(date) exit $?"` reports **date's** status (verified: prints 0 after `false`). | low | exit codes are captured explicitly |
| I4 | install | **R:** the winget manifest for `RProject.R` has **no user-scope installer** (`winget show --scope user` → "No applicable installer"). The task runs with **Limited** rights, so winget may stop at a UAC prompt with nobody to answer it. Rscript was looked for in only two places. | **high** | `timeout 1800` on winget, plus `--disable-interactivity`. Fallback: the R 4.6.2 Inno installer from CRAN, sha256 checked against the winget manifest, `/VERYSILENT /CURRENTUSER /DIR=D:\Programs\R\R-4.6.2`. Rscript is searched in D:, `%LOCALAPPDATA%\Programs\R` and Program Files. The packages metafor, clubSandwich and wildmeta are each loaded and their versions printed. |
| I5 | install | C: has 9 GB free; the cmdstan default is `~/.cmdstan` on C:, and so is TEMP. | medium | `TMP`/`TEMP` = `D:\Programs\tmp`; CmdStan and RTools go to `D:\Programs\cmdstan`; the pip cache is already `E:\caches\pip`. |
| T1 | `p1v2_night_task.sh` | The log directory was assumed to exist. | low | `mkdir -p` |

**Checked and found correct:**
- The scheduled tasks use `D:\Program Files\Git\bin\bash.exe` (gotcha #116), the working directory is the repo, and
  scripts are called with absolute `/d/...` paths.
- The fetch has an execution limit of P5D, which covers 4 nights; the install has PT6H. Both have
  `StartWhenAvailable` on.
- The window logic handles a 23:58 start: it waits until tomorrow 00:05.
- The backstop kill matches `p1v2_fetch` and `python.exe` only.
- Every unit is written atomically (`.part` + `os.replace`, gotcha #81).
- RMCAB requests are ≥ 2 s apart; NSW 0.5 s.
- No personal e-mail is in the User-Agent. The `API.txt` key is read, never printed.
- D: has 29 GB free against ~7–13 GB planned.
- OpenAQ cache freshness: all 6,232 cached p1v2 units for 2023–26 were fetched in 2026-10, after the window end, so
  none is a truncated partial year.

**Backward compatibility of `night_window.sh` (shared).** The only other live user is ENSO `ENSO_Catchup_night_2026-12`
(`MAX_NIGHTS=1`, a new launch each night at 00:03). Under the old code, exit 75 slept 300 s and then gave up (exit 1).
Now it sleeps to 06:46 and then gives up. The outcome is the same and the process lives longer; nothing re-launches
early. Exit 0, other non-zero codes, the timing and the backstop are unchanged, and `NEXT_NIGHT_RCS` defaults to
empty.

## 2. Remaining tonight-path issues: PROPOSALS (files frozen until 06:45)

| # | file | issue | proposal |
|---|---|---|---|
| P1 | fetch | `monitorar`/`simat` years that are not yet published return "done", so `all` exits 0 and never re-checks them. The 2025 SIMAT file and the 2026 MonitorAr file would then be missing from the panel without any trace. | Return PENDING only while the year's end + 90 days is in the past; or record the skip in `provenance.jsonl` and have the freeze manifest refuse while any window year is unpublished. |
| P2 | fetch | Partial-year files (AQS 2026 = 16.4 MB, MonitorAr 2025/26, OpenAQ 2026) are cached forever once fetched. | Before the panel freeze, re-fetch any file whose provenance `utc` is earlier than its period end + the provider's lag. Put the refreshed files in a new path; never overwrite a file a frozen result used (gotcha #102). |
| P3 | fetch | EEA E1a and E2a overlap in time. Downloading both is right, but the panel needs "E1a then E2a" de-duplication (v2 §16). | in the EEA loader (not yet written) |
| P4 | fetch | `eea()` lists the URLs for a country once and caches the list forever. A later E2a publication is not picked up. | refresh lists older than 30 days |
| P5 | fetch | Taiwan pages by offset over a live dataset with no date filter: it fetches the whole history, and the offsets can shift while it pages. | add a date filter / sort key once a key is obtained |
| P6 | fetch | NSW posts for all 140 sites, including the non-PM2.5 ones (1,680 requests). | filter `get_SiteDetails` by parameter, or accept the cost (~30 min) |
| **P8** | install | **R did not install (log of 2026-12-18 00:31–00:35).** R 4.5.1 is **already installed machine-wide** at `D:\Program Files\R\R-4.5.1` (HKLM `Software\R-core\R`, InstallPath), next to Rtools 4.5. (1) winget saw the existing `RProject.R` and treated 4.6.2 as an upgrade. Its first step uninstalls the machine-scope 4.5.1, which needs admin, so it failed under the Limited task: "Uninstall failed with exit code 1", winget rc 48. (2) The Inno fallback (sha256 OK) returned **2**, which Inno uses for "cancelled before installation started". Run non-elevated with a machine-wide install present, the most likely cause is its elevation or existing-installation prompt being declined, but there was no `/LOG`, so this cannot be confirmed. (3) `find_rs` never looked in `D:\Program Files\R`. Checked read-only: `Rscript 4.5.1 --version` works, and `D:/Programs/R/library` is writable and empty. | Use the existing R 4.5.1 (the download list says "R 4.5.x"); **no upgrade, no winget**. The patch is below. The package install is a CRAN download (~60 MB), so it runs in the night window. |
| P7 | install | A later cmdstanpy compile finds the toolchain only via `CMDSTAN_TOOLCHAIN` or `~/.cmdstan`. | Downstream scripts must source `stan_paths.env` and set `CMDSTAN` and `CMDSTAN_TOOLCHAIN=<dir>/RTools40` (or the version installed). |

**CmdStan result (2026-12-18 00:31).** cmdstanpy 2.0.0 installed **CmdStan 2.40.0** and RTools45 under
`D:\Programs\cmdstan`, and the test model compiled. `stan_paths.env` was written. This step is done.

**Proposed patch for P8** (replaces the R block of `p1v2_install_stan.sh`; to be applied after 06:45 and run as a
one-off in the next window):

```bash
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
```

Also add `/LOG="D:\Programs\tmp\r_inno.log"` to any future Inno call. Downstream R code must set
`R_LIBS_USER=D:/Programs/R/library`, because otherwise `.libPaths()` puts `C:/Users/levi08/AppData/Local/R/win-library/4.5`
first.

## 3. Panel (`p1v2_panel.py`): spec-vs-code review and changes (NOT committed)

### 3.1 Real bugs (fixed)

| # | finding | evidence | fix |
|---|---|---|---|
| B1 | **OpenAQ archive stamps are period END, but the code treated them as hour-beginning.** Every local day took the previous day's 23–24 h and lost its own. Rules §9 say "floor to hour beginning; declare hour-ending providers". | All 21 provider families checked: the 2025 unit files run from `…-01T01:00` to `2026-01-01T00:00` local; CPCB 15-min stamps run :45 → 23:45. | `HOUR_ENDING={"openaq": True}`: 1 s is taken off before flooring, which is correct for any period ≤ 1 h. CNEMC is left as stored (**unverified**; the O3 peak at stored 15–16 h is consistent with hour-ending; to check). |
| B2 | Hours were cut in naive local time and the DST fall-back hour was merged. | — | Hours are cut in local time but keyed by their UTC start. A 25-h day keeps 25 hours. |
| B3 | **Minority-provider sites stayed in a city.** That contradicts "one network = one cluster" / "one network per UC". The merge keeper was chosen by completeness alone, so a second provider's copy could displace the majority network's site. | — | Majority network per city (by sites; ties broken alphabetically). The merge priority is majority first, then completeness. Minority sites left after the merge are dropped with the reason `minority_network_in_city`. |
| B4 | A site with no complete day was dropped at R4 as `level_outside_third_to_3x` (NaN ratio), not at R5. | — | The level rule applies only where the ratio exists. |
| B5 | CNEMC skipped all flat-run and long-run QC: its daily values were built outside `hourly_to_daily`. | — | CNEMC runs the same chain per month (integer network → 24 h runs). The cache is keyed on the QC parameters and rebuilt on a mismatch, never reused (gotcha #109). |
| B6 | GHSL: one urban centre exported for several candidates arrives clipped differently. The wkb-hash de-duplication missed these, so one metro became overlapping "cities" and a site went to whichever came first. | — | Overlapping polygons are unioned into one city. A polygon reaching the export edge gets `clipped=True` and diameter = inf (fails R7). Where buffers of two centres overlap, the nearest polygon wins. |
| B7 | A `mg/m³` unit string would pass the `"g/m"` filter (×1000). | not present in the cache today | excluded explicitly |

### 3.2 Frozen-plan rules not implemented before (now implemented; default `--rules r22`)

| rule (plan) | before | now |
|---|---|---|
| hourly bound (D20) | ≤ 0 → NaN | keep ≥ −5; a day whose mean is < −1 is dropped |
| sentinels (v1 §2.2) | ≥ 1000 only | −9999, −999, 9999, 999.9; a value ≥ 500 repeated in > 0.5 % of a site's hours |
| zero-clip flag | — | `zero_clip`: share(=0) > 1 %, no negatives, in a network that reports negatives (flag only) |
| site-day | ≥ 18 h | ≥ 75 % of the local day's hours: 18/24, 18/23, 19/25 (DST-aware, midnight transitions handled) |
| site eligibility | ≥ 180 complete days | ≥ 50 % valid days in 2023-07-01 → 2026-05-11 (`--site-share`; `--min-site-days` is an optional floor) |
| flat runs (§9) | integer networks skipped | integer ≥ 24 h, decimal ≥ 8 h; the ≥ 72 h > 1 % exclusion applies to every network |
| level band (v2 R7) | [1/3, 3] | [1/5, 5] |
| city buffer | 1 km | 2 km |

`--rules legacy` reproduces the pre-review rules exactly. It is kept only as a parity check and writes
`panel_proxy_legacy/`.

### 3.3 Still NOT implemented (they need inputs that do not exist yet)

| rule | blocker |
|---|---|
| City unit = **GHS-UCDB R2024A** + 2 km | the GPKG arrives tonight (`ucdb`). The SMOD export stays the stand-in until a `ucdb_cities()` loader is written and tested on the real file. |
| Malfunction screen (r_others < 0.3 AND r_CAMS < 0.2) | needs CAMS per city (drivers step) |
| Station-relative high rule (> max(500, 20 × median) unless ≥ 2 other sites > 5 × median) | needs a city-hour cross-site join; not implemented to avoid deleting real episodes |
| R8 `scored_days` relative to the fixed truth (≥ 80 % truth weight) | needs `p1v2_truth.py` |
| Site-break split; version flag; sealing of Cn (`p1v2_io.load_pm`) | later steps (plan §14.2 steps 7–9) |
| AQS / EEA / MonitorAr / NSW / SIMAT / RMCAB loaders | raw files arrive tonight; their time conventions must be verified first (README) |
| CNEMC stamp convention | unverified; see B1 |

**Checked and correct:**
- Complete linkage everywhere: the proxy cities, the 100 m merge, the duplicate-feed groups (all pairs, ≤ 1 km
  guard). No single linkage remains.
- ISO assertion: one ISO per city, and minority-ISO sites are dropped, not relabelled.
- CNEMC clock: CST stored as UTC, converted, with exact duplicates dropped.
- The network cap is a seeded sha256 draw, size-blind and deterministic.
- `scored_days` excludes the input site itself.
- Every output is atomic, and the manifest carries sha256 checksums.

**Residual risks (not fixed):**
- In the proxy unit, city names come from member-site centroids, so the cap draw can reshuffle when upstream sites
  change. GHSL/UCDB names are stable.
- The duplicate-feed bias `mean_a/mean_b − 1` is asymmetric. That is immaterial at 5 %.

### 3.4 Cascade (proxy unit)

Before the review (stored `panel_proxy/rules_cascade.csv`, 17:07):

| step | sites | cities | networks |
|---|---|---|---|
| R0 | 5,517 | | |
| R1 | 4,582 | | 50 |
| R2 | 4,582 | 912 | 50 |
| R3 | 4,289 | 900 | 49 |
| R4 | 4,239 | 896 | 49 |
| R5 | 3,913 | 857 | 41 |
| R6 | 2,619 | 290 | 28 |
| R7 | 2,619 | 290 | 28 |
| R8 | 2,609 | 288 | 28 |
| R9 (primary) | 820 | 82 | 28 |

### 3.5 Results of the two builds

**Parity (`--rules legacy`, 47 min).** It reproduces the pre-review build exactly:
- every cascade row is identical;
- `cities.csv` is identical (city, n_sites, scored_days, fail, primary, diameter);
- all 5,517 site rows match on status, reason, merged_into and complete_days;
- all 288 daily files match on rows, site and completeness, with max |Δ pm25| = **0**.

So none of the refactoring changed anything by accident. Every cascade difference below comes from the rules.

**Default `r22` build (54 min):**

| step | before (legacy) | r22 | main reason |
|---|---|---|---|
| R0 | 5,517 | 5,517 | — |
| R1 | 4,582 / 50 nets | 4,582 / 50 | — |
| R2 | 4,582 / 912 cities | 4,582 / 912 | — |
| R3 | 4,289 / 900 / 49 | 4,288 / 900 / **46** | one network per city: 7 minority-provider sites dropped; 3 networks existed only as minorities |
| R4 | 4,239 / 896 / 49 | 4,231 / 897 / 46 | level band [1/5, 5] keeps more; the ≥ 72 h rule now also covers integer networks (57 sites) |
| R5 | 3,913 / 857 / 41 | **3,258 / 782 / 30** | **≥ 50 % valid days in 2023-07-01 → 2026-05-11** drops 973 sites; 624 of them had ≥ 180 complete days |
| R6 | 2,619 / 290 / 28 | 2,039 / 237 / 19 | — |
| R7 | 2,619 / 290 / 28 | 2,039 / 237 / 19 | — |
| R8 | 2,609 / 288 / 28 | 2,039 / 237 / 19 | — |
| R9 primary | **820 sites / 82 cities / 28 networks**, Kish 19.2 | **549 / 59 / 19**, Kish 14.4 | 58 of the 59 were primary before |

**Networks lost from the primary set:**
- **CPCB|IN** (6 → 0): 147 sites fail; median valid-day share 0.35, median 405 complete days;
- **SINAICA|MX** (3 → 0): 50 sites; median share 0.22;
- EEA PL/FR/IE/RO/SE, BR-SMAC-Rio and CO-SIATA (each 1–2 → 0).

**For the author:** the R5 rule is the frozen plan's, but its effect is mostly **archive coverage**, not station
failure. For example, the OpenAQ CPCB units for 2025 start on 2025-02-19.

This matters because India was the largest tropical reference supply (rules §10). The deferred CPCB CCR gap pull
(fetch `cpcb`) and SIATA/RMCAB/SIMAT direct records could restore these networks. Decide that **before the panel
freeze**, because the 50 % rule interacts with which feed is used.

Other counts:
- The zero-clip flag marks 67 panel sites.
- **B8 (found during the build).** `build` never removed daily files left by an earlier build. The old panel already
  held an orphan `px_SG_+001.36_+0103.82.parquet`, outside its manifest. After the r22 build, `daily/` held 289 files
  for 237 cities. That is the gotcha #108 pattern: anything globbing `daily/` would read 52 retired cities.
  - **Fixed:** `build` deletes daily files it did not write.
  - **Cleaned:** the 52 stale files, checked against `manifest.json`.

**Tests.**
- `test_p1v2_panel.py`: 33 pass.
- The full `scripts/tests` suite passes (exit 0).
- B8 has no unit test, because it needs a full build. It was verified by the manifest check above.

## 4. Change log

| file | change | committed |
|---|---|---|
| `night_window.sh` | exit 75 and `NEXT_NIGHT_RCS` codes wait for the next window; header STOP corrected | `5c2848b` |
| `p1v2_night_task.sh` | `NEXT_NIGHT_RCS=3`; `mkdir -p` of the log directory | `5c2848b` |
| `p1v2_install_stan.sh` | rewritten: pinned pip, `install_cmdstan(dir, compiler=True)`, D:-only temp/install, explicit exit codes, R winget with timeout + per-user Inno fallback with sha256, Rscript search, package version print | `5c2848b` |
| `p1v2_fetch.py` | `redact()`, `provenance.jsonl`, no retry on permanent HTTP codes, AQS 404 skip, Taiwan `COMPLETE`, per-source guard, `ucdb` source, GHSL export region 75 km + d ≤ 30 km filter | `5c2848b` (the redaction regex was narrowed after the dry run; also in `5c2848b`) |
| `p1v2_panel.py` | B1–B8, §3.2 rules, `--rules legacy` (exact parity), CNEMC cache keyed on rules, manifest parameters, stale daily files removed | **no** |
| `data/processed/p1v2/panel_proxy/` | rebuilt under r22; 52 stale daily files removed; `panel_proxy_legacy/` = parity build; CNEMC caches `cache/*_legacy.parquet` + rebuilt r22 cache | (data) |
| `tests/test_p1v2_panel.py` | 2 tests adapted (QC bounds; non-flat data in the 18 h test); 10 new: DST days, fall-back hour, +05:30 cut, hour-ending shift, repeated highs, day mean < −1, integer 24 h flat runs, long-run share for integer networks, merge priority, GHSL union + clipping | **no** |
| `docs/p1v2_data_stage_README.md` | build parameters (`--site-share`, `--rules`) | **no** (docs/ gitignored) |
