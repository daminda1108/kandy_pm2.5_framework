# Paper 1 v2: loaders, freshness ledger, siting rule (2026-12-23)

Closes the three code items that `p1v2-spec` was waiting for (plan 12.2). Nothing is tagged or frozen. The real panel has
not been built. A test build ran on Bogota and New South Wales only, both already scored.

## 1. Loaders (`scripts/p1v2_loaders.py`)

| feed | sites with data | clock | status |
|---|---|---|---|
| AQS (US) | 1,484 | GMT, hour beginning (AQS convention) | on; replaces the OpenAQ AirNow copy in US, PR, VI, GU |
| EEA | 1,890 | fixed UTC+1, hour ending; checked | on; replaces the OpenAQ copy |
| MonitorAr (Brazil) | 132 | local, no DST; checked for Rio only | on; only CETESB and Rio are allow-listed |
| NSW | 49 | UTC+10; hour ending from the file, standard time all year assumed | on |
| RMCAB (Bogota) | 19 | UTC-5, hour ending (from the 24:00 stamps) | on |
| SIMAT (Mexico City) | 19 | UTC-6 assumed; OpenAQ disagrees by 1 h in most quarters | **off**; only 2023-24 data, so no site can qualify |

- **The OpenAQ copy of EEA data is one hour late** from about April 2024 in DE, ES, FR and NL, by 2025 in BE, and at
  mixed dates elsewhere. The proxy panel of 2026-12-17 used that copy, so its European days are cut one hour off there.
- 181 of 2,501 EEA sampling points have no coordinates in either EEA list and are left out (mostly ES and AT).
- SIATA Medellin (one year on disk) cannot meet the 50 % valid-day rule, so no reader was written.

## 2. City unit

`build` now uses the frozen unit, GHS-UCDB R2024A + 2 km, instead of the GHS-SMOD stand-in.

Upper bound from metadata and hours on record, before quality control: **177 cities in 26 networks, 74 after the cap of 6**.
**13 of these cities have no driver downloads yet**, because the download list came from the OpenAQ census: Bogota, Sydney,
Newcastle, Prague, Brno, Frankfurt, Wiesbaden/Mainz, San Diego, Algeciras area, Haarlem area, Shizuoka, Chengdu, Zibo.
Without them the networks CO-RMCAB and EEA|CZ drop out.

## 3. Freshness ledger (`scripts/p1v2_ledger.py`)

It places every stored PM2.5 statistic on the map and matches cities within 30 km. JSON, text and pickle files are not read.
Control: of 285 cities the older ledger called analysed, 278 are found; the other 7 were downloaded but no table holds a
statistic for them. Nine IDs stay unresolved: four had no qualifying days, five are Chinese cities (CNEMC is forced to D anyway).

| networks | status |
|---|---|
| 22 | hold a scored city, forced to discovery |
| EEA Finland, Greece, Slovakia | untouched, 1 city each |
| AQS | 2 of 11 cities scored (18 %), usable under the 20 % fallback, 9 cities |

**4 networks and 12 cities are fresh. Branch A needs at least 8 networks and 25 cities, so Branch B applies: the 2027
prospective year is the confirmatory test.** The final count is made at the panel freeze; reaching 8 networks is unlikely
without new networks.

The proxy panel also stored a mean PM2.5 per site. Plan 12.1 read literally counts that as scored; plan 12.2 allows quality
control. The network result is the same either way. The builder no longer writes these means.

## 4. Siting rule D6 (`scripts/p1v2_siting.py`)

Declared class first (EEA type; AQS near-road or microscale = traffic, source-oriented objective = industrial), then the
derived class from OSM roads, OSM industrial land and power plants. On the 659 sites with both, agreement is moderate:
kappa **0.42** (AQS) and **0.44** (EEA). The derived rule misses 45 of 124 declared EEA traffic sites, and calls 58 of 243
AQS background sites industrial.

## 5. For the author before the spec tag

**Items 1 and 4 and the 1-degree grid (section 7) were accepted by the author on 2026-12-23** and are recorded, with the
tuning, in Amendment 4 (`p1v2_plan/15_AMENDMENT_2026-12-23.md`).

1. The AQS class uses near-road network, scale and objective. The plan says "location setting and scale", but location
   setting only separates urban, suburban and rural.
2. The derived rule counted combustion plants only (the plan says any plant of 100 MW or more). Moot since the tuning,
   which switched the plant criterion off.
3. The derived thresholds: tuned once on 2026-12-23 at the author's decision; see section 8.
4. The 30 km match distance of the ledger is new; the plan gives none.

## 6. The 13 added cities (2026-12-23)

They are a separate download set, `add13` (`scripts/p1v2_add_centres.py`), because a finished weather file holds every
city for one time block: a city added to the main list later would be missing from finished blocks without any error.
Outputs go to `drivers/ucdb_add13/` and `static/*/ucdb_add13/`; the panel build must read both `ucdb` and `ucdb_add13`.
The nightly `p1v2_fetch2.py all` run includes the set (item `supplement`). Main list and pending Earth Engine units are
unchanged. Keep the WorldPop country GeoTIFFs until `worldpop_clip` has
finished for both sets.

## 7. ERA5 pressure levels and GFAS: global bands instead of regional boxes (2026-12-23)

After four nights 9 of 476 ERA5 pressure-level and 5 of 136 GFAS requests had arrived. The CDS queues each request about
10 h and accepts about three per user for that dataset (about 3 per day); the ADS rejected all of the last 60 GFAS
submissions ("maximum number queued requests for this dataset ... request data sequentially"). Both items now ask for one
band, 48 S to 70 N, all longitudes: 14 ERA5 requests on a **1-degree** grid (was 0.25) and 7 GFAS requests at the native
0.1 degree, submitted three and one at a time. Files go to `raw/era5_pl_global/` and `raw/gfas_global/`; the earlier box
files stay on disk but are not used. The author accepted the 1-degree grid on 2026-12-23.

## 8. The one tuning of the siting thresholds (2026-12-23)

Rules committed before the run (`04fca80`, `scripts/p1v2_siting_tune.py`); 659 labelled sites in 108 cities; site types
and maps only, no PM2.5. Result in `cache/siting_tuning.json`; a second run is refused.

| | major road within | road length in 100 m | industrial share | plant within | kappa US | kappa Europe | mean |
|---|---|---|---|---|---|---|---|
| plan | 50 m | 200 m | 20 % | 3 km | 0.42 | **0.44** | 0.43 |
| tuned, same sites | 30 m | 400 m | 50 % | off | **0.76** | 0.37 | 0.57 |
| tuned, cities held out | | | | | 0.72 | 0.37 | **0.54** |

Better than the plan's thresholds in 20 of 20 held-out repeats, so adopted under the rule fixed beforehand.

**Limits, to be stated wherever the derived class is used.** The whole gain is in the US; Europe gets slightly worse.
Thresholds chosen on one network do not help the other (US to Europe 0.33 against 0.44 for the plan's; Europe to US 0.42
against 0.42). The gain is mostly fewer US background sites called industrial (58 to 5). In Europe the tuned rule now
finds 6 of 67 industrial sites (29 before) and 60 of 124 traffic sites (67 before). The derived class is used where a
site has no declared class: the 980 European sites without one and the networks that publish none (China and
others), where nothing here tests it. **Corrected 2026-12-28:** Japan and Korea do publish station types. OpenAQ does not
carry them, and this section wrongly listed Japan as publishing none. Their official lists are now read (section 14). Declared classes
are unaffected.

## 9. Hour labels of China and Brazil (checked 2026-12-25)

**China (CNEMC): the stamp marks the END of the hour. The code had it as the start; fixed and the daily data rebuilt on
2026-12-25 (author decision).**

- The platform's release notes, as copied in the README of our archive's source (HeQinWill/CNEMC), say that the 16:00 value is
  the mean of 15:00-16:00. The present page (air.cnemc.cn:18007/About) no longer has that sentence; it says data appear 20
  minutes after the full hour.
- Checked live: at 12:39 Beijing time the newest stamp was 12:00, so it cannot stand for 12:00-13:00.
- Shenzhen against Hong Kong (PM2.5 timing, 7 months) does not separate the two readings: best lag 0 or 1 h.
- The fault: every Chinese day took the last hour of the day before and lost its own last hour.
- The fix (`p1v2_panel.py`): `HOUR_ENDING["cnemc"] = True`, and the 00:00 stamp of the 1st is moved to the month before,
  because the archive is stored in monthly files. The `legacy` rules keep the old reading for their parity check.
- Size on 1,704,489 complete site-days: median change of a daily mean **1.8 %**, 95th percentile 7.3 %, above 5 % on 12.6 % of
  days; the overall mean does not move (0.006 %). The plan's "below 1 %" for a one-hour slip was too low for single days.
  Complete site-days 1,705,559 -> 1,705,502. The ozone peak now falls in the 15:00-16:00 hour.
- Our copy ends on 2026-05-22 at 15:00, before the window's end (2026-06-30). The source archive (HeQinWill) was not
  collecting from 23 May to 5 July 2026 except 29-31 May, and also lacks 10-13 November 2023. quotsoft.net copies the same
  platform and has those days: 45 day files, plus 3 days we already hold, are queued for the night of 25-26 December
  (`p1v2_fetch.py cnemc_gap`).
- **Merged on 2026-12-27 (author decision; Amendment 6).** The clocks agree (lag 0). Values: 9 November 2023 is 100 %
  identical; 20-22 May 2026 is identical on 89-91 % of station-hours, and where they differ the median gap is 2 ug/m3 and
  the 95th percentile 3, with no direction. The cause is not known. No station code was reassigned.
- Rule: only station-hours with **no record** in our archive are taken. Our value always stays, also a blank one. Each
  site-day carries `n_fill`, the number of hours from the second copy. Stations we never held are left out (no position);
  about 260 of our stations are absent from the second copy, so they stay missing on those days.
- Result: complete site-days 1,705,502 -> 1,768,597 (+63,095). No day without the mark changed. 64,304 site-days carry the
  mark; 5,660 of them mix both copies. One station crosses the 1 % flat-run screen. Ozone is not filled.
- **Correction:** 20 and 21 May 2026 were not held in full before; no station was complete on either day.
- Still thin in our archive, found by counting complete stations per day: 13 more days (0 complete stations on 14 Nov
  2023, 15 Jun, 6 and 7 Nov 2025, 12 and 15-18 May 2026; fewer than usual on 28 Aug 2023, 27 Mar 2024, 10 Jun 2025 and
  8 May 2026). 22 day files are queued for the night of 27-28 December. The China cache rebuilds itself when they arrive.

**Brazil (MonitorAr): Rio is hour-ending, UTC-3; the code is right.** Clear-sky solar radiation at 6 of 8 Rio stations fits the
sun's position best with the hour centred 0.25-0.75 h before the stamp, in every year held; one station (381) drifts to
1.0 h in 2025, and one (401) fits badly and is not used. No written statement was found in the MonitorAr dictionary.

- The label is **not national**: the Maranhao stations fit an hour centred about 0.5 h after the stamp. They are not allow-listed.
- **Sao Paulo (CETESB) has no PM2.5 concentrations in the national files** (338,877 rows in 2023-25, index only, all blank),
  so its label cannot be tested here and does not matter: it brings no data.
- No Brazilian city is in the candidate lists, so Brazil does not enter the panel as things stand.

## 10. Truth split, assignment and guarded loader (written 2026-12-27, before any panel build)

The panel freeze needed three scripts that did not exist. They are written and tested. **They have not been run on the
real panel, which is not built.** No PM2.5 value was read. The dry run used site positions of 8 cities in 5 networks that
are already scored, with made-up daily values.

| script | does | writes |
|---|---|---|
| `p1v2_truth.py build` | 5 held-out truth sets per city, weights, k per city, background-truth rule | `partitions.json`, `membership.csv` |
| `p1v2_assign.py build`, then `seal` | discovery or confirmation per network, branch, count rules; then moves every non-discovery file to `panel/sealed/` | `assignment.json` (once) |
| `p1v2_io.load_pm()` | only door to panel PM2.5; closed before the assignment, for confirmation cities before registration, and for 2027 days until after 2028-06-30 | - |

A panel that has been assigned can no longer be rebuilt in the same folder.

**Found on the way.** `p1v2_siting.py` stopped with an error once the water-corrected city set of 24 December existed, so
the freeze would have failed there. Fixed, with a test.

**Readings where the plan is silent. All accepted by the author on 2026-12-27: Amendment 9.**

1. Population terciles use the cells of all the city's sites, cut at the terciles of the sites that may be truth. The
   synthetic gate already worked this way, and the new code gives the same draws as the gate.
2. A small city may draw the same truth set twice. This is counted (`distinct_truths`), not forbidden.
3. The set with 5 truth sites takes the terciles in turn (1, 2, 3, 1, 2) and gets its own k.
4. The city polygon is the urban centre plus 2 km, the same one that decides which sites belong to the city.
5. The 20 % limit for scored cities counts all qualifying cities of a network. All other counts are after the cap of 6.
6. Balance passes if each category in the confirmation set is within one network, or within 10 percentage points, of its
   share in all networks.
7. Regions are World Bank regions, from the same file as the income groups. The plan names UN regions for another use.
8. A city whose mean position falls on water in the climate map takes the nearest land cell (Boston, Dalian).

**To watch at the freeze.** In 4 of the 8 dry-run cities the truth sites cover less than half of the population within
5 km. The sensitivity that drops such cities (plan 3.4) may therefore remove a large part of the panel.

## 11. City background table for the free estimate (written 2026-12-27)

`scripts/p1v2_static.py build` makes the 22 fixed inputs per city that the plan lists (5.1): emissions, population and
urban form, terrain, coast, climate and income. Nothing in it comes from a monitoring site. A trial table covers all 369
cities with maps, and each city's population agrees with the Earth Engine total within 5 %. No PM2.5 was read.

**A gap found.** Two inputs in the frozen list, `closure` (how far hills enclose a city) and `pop_25km`, had no data source
on disk and were in no download list. A small night export (`terrain_pop`) now delivers both. It is queued from the night
of 27 December. The final table is refused until it has arrived.

**Known gap.** The World Bank gives no GDP for Taiwan. The value stays missing in this table and is
declared; section 13 says what the free estimate uses.

**Readings where the plan is silent. All accepted by the author on 2026-12-27: Amendment 9.**

1. Number of centres: population on 1 km cells, smoothed with a 2 km Gaussian; peaks of at least 10 % of the highest and
   more than 5 km apart. Los Angeles then has 35 and Tokyo 22; 204 of the 369 cities have one.
2. Major roads are motorway, trunk, primary and secondary, without link ramps. Both sides of a divided road count.
3. `closure` compares the highest terrain on each of 16 lines of 20 km with the mean height within 500 m of the
   population centre.
4. Climate class (A to E) and income group (low to high) enter as the numbers 1 to 5 and 1 to 4.
5. Climate, latitude and coast distance use the population centre, not the mean site position used for the balance check
   in section 10. The free estimate must not depend on where monitors stand.

## 12. Daily weather, CAMS, fire and calendar table (written 2026-12-27)

`scripts/p1v2_drivers.py build` makes the daily inputs of the free estimate: one row per city and local day, 1 July 2023
to 30 June 2026. With section 11 it covers the whole frozen list. No station and no PM2.5 observation is read. A trial
table exists. The final one is refused while exports are missing: 90 cities, among them the coastal cities whose
population weights were corrected, have no weather or CAMS yet, CAMS and ERA5 end on 31 March 2026 for most others, and
fire data end on 31 December 2023.

**Faults found**

1. **A faulty CAMS week.** Every CAMS run from 17 February 2024 00 UTC to 23 February 2024 12 UTC is almost free of
   particles worldwide. The median city falls from 13.8 to 0.9 ug/m3 in one step and returns to 9.2 in one step. GEOS-CF,
   MERRA-2 and MAIAC show no such fall. These steps are now missing (`p1v2_free.CAMS_BLANK`), and the build stops if a
   similar fall appears in data still to come. No official notice was found: the ECMWF known-issues page and the CAMS
   validation report for that winter could not be read by script. **To check by hand and cite.**
2. **Urumqi's clock.** The nightly daily files used Urumqi time, the PM2.5 days use Beijing time. Both now use the
   panel's rule; the nightly files are rebuilt in the next night run.
3. **Wind speed.** The nightly files hold only the daily mean of each wind component. A speed from those is 16 % too low
   on average. The new table averages hourly speeds.

The nightly CAMS files keep the faulty week. Any sensitivity test that reads them directly must apply `CAMS_BLANK`.

**Readings where the plan is silent. All accepted by the author on 2026-12-27: no. 1 in Amendment 7, the others in Amendment 9.**

1. **The faulty week has no raw CAMS estimate.** Those local days (7 to 9 per city) are left out of the scoring for every
   method alike. **Accepted by the author on 2026-12-27: Amendment 7.**
2. A day needs 75 % of its hourly or 3-hourly values, the same rule as for PM2.5.
3. Rain and radiation are booked to the hour before the time stamp, because ERA5 stamps the end of the hour.
4. The 3-day and 30-day CAMS means include the day itself and need 1 and 20 days (the 3-day mean
   needed 2 until later the same day; with 2, the first days after the faulty week had none).
5. Fire is in tonnes per UTC day of the same date, for grid cells whose centre lies inside the circle.
6. Holidays are national only. Weekends follow each country's list, minus make-up working days in China and Taiwan. The
   list counts only Sunday as weekend in Hong Kong.

## 13. Joining the tables, the curve model and the power calculation (written 2026-12-27)

No panel exists yet, so all three ran on made-up cities only.

**`scripts/p1v2_frame.py`: joins the city table (section 11), the daily table (section 12) and PM2.5 to the panel.** PM2.5 is
read only through the guarded loader, so a sealed city stops the run. The tests plant the leaks of plan 12.5 that live at this
step (truth site in the pool, a label from the target network, an input made from PM2.5, a sealed read) and check that the
training label equals the scorer's own city average.

**`scripts/p1v2_curve.stan`, `p1v2_curve.py`: the curve of plan 10.2**, with its rival form, the choice between them, the
one-point check against the main engine and the calibration run. The scorer now also returns the covariance of the error
ratios across numbers of stations, which this model needs. Calibration on 200 made-up data sets drawn from the prior: all
eight parameters pass (smallest p 0.15; the 90 % ranges hold the truth in 87 to 93 % of the sets). In 39 of the 200 the
sampler reported divergences, which a real fit does not accept.

**`scripts/p1v2_power.py`: power from the discovery results.** It gives power for each test at the level the test really
faces, and applies the rule that decides whether the ventilation test (H-M1) stays in the confirmatory family. It reproduces the exact
answer for balanced sets, which also reproduces the plan's old H-M1 table.

**Fault found in the test engine (`p1v2_meta.R`).** When its first optimiser did not converge, the engine tried "another" one
that was in fact the same one, so the test returned no p-value. This happened in 2 of 42 made-up sets in which networks
hardly differ. The second attempt now uses Nelder-Mead, which agrees with the first to six decimals where both work. Sets that
converged before are unchanged. The final synthetic gate must be run with this version.

**Readings where the plan is silent. All nine accepted by the author on 2026-12-27: Amendment 8.**

1. 30 June 2025 (241 cities) and 29 June 2025 (8 cities) also have no CAMS value, because four time steps are missing in the
   archive. They are treated like the faulty week: not scored for any method.
2. The training label stops on 11 May 2026, so the free estimate never learns from the out-of-era days.
3. A site's monthly means use every day of the data window, burn-in and out-of-era days included, as in the synthetic gate.
4. The Taiwanese cities take the median GDP of the high-income economies. With a missing value they could not be predicted,
   because every training city has one. This replaces "stays missing" in section 11.
5. High and low ventilation: terciles over the scored days of log(mixing height x wind speed) minus the city's median for
   that calendar month.
6. A city with several population centres uses the highest one as its centre for the operator's choice of site.
7. In Branch B the variance between days for one year comes from the discovery cities scored on 1 April 2025 to 31 March 2026.
8. The choice between the two curve forms leaves out one city at a time and integrates over that city's own effects. Without
   that step the method is unreliable, because every city has effects of its own. Cities for which the shortcut still fails
   its own check (Pareto k above 0.7) are refitted exactly; in small made-up sets that was up to half of them.
9. The one-point check against the main engine (within 0.02) is made with the prior on the mean taken out. On 14 made-up
   networks the raw gap was 0.023 and 0.0065 without the prior, so the prior alone could fail a correct model.

## 14. Changes after the code review (written 2026-12-28, Amendment 10)

- **Station types.** Japan and Korea: official lists on disk are joined before the class is set (`p1v2_screens.py`).
- **Order of the quality rules.** Bad stations now leave before stations are merged, so a bad record cannot become part of
  a good one. New rules: malfunction, step, high value that no neighbour shares, periods between documented changes.
- **China.** The archive comes in monthly files. The rule against repeated high placeholders and the rule that compares
  neighbours now read the whole record first, so the build reads the archive twice.
- **Rio.** All stations of the Brazilian feed for Rio carry one coordinate. Stations without a position of their own leave.
- **India** leaves by rule.
- **City size** is measured between stations. The outline's diameter is only reported.
- **Truth split** (`p1v2_truth.py`): every truth set needs 180 valid days, read from completeness only. A second set of
  partitions has all input stations at least 5 km from the truth.
- **Assignment** (`p1v2_assign.py`): stops if the ledger or the truth split is older than the panel, or if readable tables
  of an earlier trial panel are still on disk.
- **Opening sealed cities** needs a registration record with a real OSF id, a real commit and the hash of the closed choice file.
- **Clocks at the join.** The daily inputs now carry their time zone, and the join stops if it differs from the panel's.
- **Extra inputs** (`p1v2_drivers.py extras`): CAMS at the centroid, MAIAC aerosol (ends 2025-03-31) and GEOS-CF
  (nothing between 2025-04-01 and 2025-08-04), for the F0-centroid and F1+ arms only.
- **The run** (`p1v2_run.py`): discovery, curve, close, confirm. Each step refuses to run twice; the confirmation needs the
  registration, unchanged files and unchanged code.
- **The direct-feed caches must be made again** before the panel is built, because the US cache now stores method and position changes.
