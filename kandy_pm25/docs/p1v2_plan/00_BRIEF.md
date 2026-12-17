# Paper 1 v2 — expert planning brief (2026-12-17)

## The author's direction (binding)

> "we need to do the test starting from zero sensors and incrementing the number of stations. we need to re plan the
> entire test to check for all variables and parameters … accounting for geographic locations, temporal variations,
> human activities, climatology and meteorology and every other significant factor."

The study is therefore a **station-count curve**: the error of a city's daily PM2.5 estimate at k = 0 (no local
station, best free estimate only), then k = 1, 2, 3, … stations. It must explain how the curve depends on every
significant factor.

## What is settled and must be respected

From `docs/p1v2_DECISION_2026-12-17.md`, amendment 1, and the reviews in `docs/audit_2026-12-16/`:

**Free estimate (k = 0)**
- k = 0 is the best free estimate trained **leave-one-network-out**: CAMS NRT, ERA5 and static geography; MAIAC and
  GEOS-CF as sensitivity only. It must never be the weak "Bud0" of the old work.

**Truth and targets**
- The truth must be **disjoint** from the input stations: no input station is ever scored against itself or a
  near-duplicate (≤ 2 km block).
- The old target (the network mean of the other stations) was circular. The proposed target is a population-weighted
  daily mean over held-out sites. You may challenge it, with reasons.

**Panel and statistics**
- No privileged k. The k grid is pre-committed. The "jump at two" in the old work was the jump from zero to any
  station.
- Reference-grade instruments only. City = GHSL urban centre. Network = provider × country, with ISO labels asserted.
- The unit of inference is the **network**.
- Discovery uses ~40 % of the networks. Confirmation uses held-out networks plus a prospective arm (2027).
- Every rule is frozen before scoring. The author lodges the registration after reading it.

**Window and data**
- The window is 2023-07-01 → 2026-06-30, chosen to avoid the CAMS Cy48R1 break and the OpenAQ gaps.
- Expected data after the night downloads:
  - ~80–95 reference cities, ~20+ networks, of which only ~16–25 cities are tropical;
  - mostly Japan, Korea, Europe, the US, China and India;
  - added sources: Brazil, Mexico City, Bogotá, Taiwan, NSW, CPCB.
- Station counts per city vary. A curve to large k needs cities with many sites, and the truth needs held-out sites,
  so k_max trades against panel size. Quantify this from
  `C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\p1_data\out\` (`rules_survivors_ref.csv`,
  `stations_*.csv`, `census_feasibility.csv`).

## Known failures of the old work, which any plan must make impossible

- Arms that used different information or timing: calibration vs same-day reading.
- Extra stations used in fitting but not counted in k.
- Recalibration fitted on the scored days.
- A target whose composition changed from day to day.
- Single-link "cities" up to 500 km wide.
- Country labels that mixed ISO codes and names.
- "Fresh" cities that had already been scored.
- UTC days.
- MSE ratios biased toward 1 by noise in the truth.
- Single split or seed draws.
- Differences of medians quoted as effects (pair within unit).
- Spec, registration and code disagreeing.

## Where to put your output

`docs/p1v2_plan/<NN>_<role>.md`. It must contain:
1. The factors in your domain that can change the curve. For each: the mechanism, the expected direction and size
   with literature support, and how to measure it from free global data (named dataset, resolution, availability
   2023–2027).
2. Exactly how each factor enters the design: stratification, covariate or moderator, sensitivity, or excluded with a
   reason. Say whether it is confirmatory or exploratory.
3. Threats and confounds from your domain, and how to block them.
4. What you need from the other experts, and where you disagree with the settled points.

Keep it concrete: numbers, datasets, rules. Mark literature you only saw as a snippet.

Rules:
- Use `D:\ProjectCD\kandy_pm25\.venv\Scripts\python.exe` read-only.
- Write scratch work only under `C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\p1v2_plan\`.
- No downloads beyond small metadata requests.
- No personal names or emails in web requests.
- Edit no repo file except your own report.
