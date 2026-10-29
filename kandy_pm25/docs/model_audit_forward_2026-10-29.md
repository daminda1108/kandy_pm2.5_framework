# Forward audit of the Kandy PM2.5 model (2026-10-29)

The four questions: (1) can we add other pollutants, and do they need separate models; (2) how can the current model
improve; (3) what extra data can we get without any agreement; (4) can the model cover more places reliably. Sources:
`CONTEXT.md`, the ledger (F.139–F.161), `improvement_plan_2026-10-20.md`, `physics_chemistry_plan_2026-10-26.md`,
a scan of the data on disk, live checks of the WAQI, OpenAQ, IQAir and aq.cea.lk endpoints (2026-10-29), and a web
survey. This is exploratory planning: nothing here is a result.

---

## 0. Where the model stands (the facts that set the priorities)

- On the 250 held-out days at the CEA station, the field tracks the station **about as well as scaled CAMS**
  (r 0.54 vs 0.57). It beats neither CAMS nor climatology by squared error (F.139).
- The held-out error is mostly the **seasonal swing**. The field's monthly max/min ratio is fixed at 3.3–3.4×; CEA's is
  3.1× in 2019 and 1.8–2.0× from 2022 (F.152–F.154).
- **Season carried by B** (V3, nothing fitted to CEA) beats the delivered field in 6 of 6 periods, and on held-out days
  it beats scaled CAMS: +11.3 [+3.0, +19.2] (F.155). This is the **only lever with a held-out gain**, but every CEA
  year it used had already been seen. Its pre-registration is still a draft.
- The **spatial pattern is assumed**. It adds nothing at the station (F.140). Six independent nulls exist, and the
  latest three (F.158–F.160) show that within-city ordering does not transfer from data-rich cities.
- The physics refinements tried so far gave nothing: ventilation (F.144), washout (F.145), κ-Köhler and stability
  classes (F.153), HYSPLIT air-mass class (F.156).

---

## 1. Multi-pollutant: possible, but not as a new deliverable before the thesis

### Data in hand
| species | Kandy record | other sources on disk |
|---|---|---|
| PM10 | CEA hourly; best years 2019 (6.1k h), 2020 (7.4k h), 2023 (5.5k h) | CAMS/GEOS-CF not pulled for PM10 |
| NO2, O3, CO, SO2 | CEA hourly, same years | TROPOMI NO2/CO monthly 2019–25; daily Kandy NO2 2018–25; `tropomi_no2` is already a T feature |
| PM2.5 species | — | GEOS-CF daily speciation 2019–23 (sulphate, nitrate, OC, BC, SOA, dust, sea salt) |

**Blockers:** the units of CEA's gas channels are **not documented** (medians O3 7.3, CO 652, NO2 10.6, SO2 1.2; the
question is with CEA). The "manipulation" clause in CEA's conditions also covers these data. And no gas record in
Kandy is independent of CEA: the station would be both training data and check, so only a time split is possible.

### Do the other pollutants need separate models?
**Same framework, separate anchors, different structure per species:**

| species | form | why |
|---|---|---|
| **PM10** | same decomposition; T trained on CEA PM10 (or PM2.5 × a hourly PM2.5/PM10 ratio model) | primary plus regional, like PM2.5. Cheapest addition. Coarse dust and resuspension make P differ (road dust rather than combustion). |
| **CO, NO2** | same B + increment form, own T | mostly local and primary, so f is much higher (NO2 is near-local; its lifetime is hours). Their value to the **PM2.5** model is as **tracers of the local increment**; F.134 already used CO this way (intercept 0.53). |
| **O3** | **not** the additive form | secondary and titrated by local NO: the local "increment" is negative. Model **Ox = O3 + NO2** as background (F.145 found Ox tracks B) and split it by NO2. A separate model in all but name. |
| **SO2** | not worth it | low level (median 1.2), point sources, weak signal. |

**Recommendation:** do not add pollutants to the thesis deliverable. **After** the CEA agreement (and the units
answer), the order is: (1) use NO2/CO as tracers to test f and the local timing; this improves PM2.5 and needs no new
product; (2) PM10 as a second product; (3) Ox only if a paper needs it.

---

## 2. Improving the current model

Ordered by expected gain per effort. Everything below "do not reopen" has a recorded reason.

1. **F.155: season carried by B.** Lodge the pre-registration (after the author's read and the CEA agreement), run the
   frozen `scripts/confirm_background_season.py` on the full CEA record, then do one rebuild from the chain head
   without FECT seasonal sharpening (gotcha #109). This is the only improvement backed by a held-out gain, and it
   targets the dominant error.
2. **Use the remaining same-day information in T's day-to-day term.** The field and scaled CAMS make similar errors
   (r 0.54 vs 0.57), so a pre-registered test of a CAMS/GEOS-CF **anomaly** term against the current T is the next
   question. T already has `cams_pm25_raw` as a feature, so ask what the lag-free GBM fails to take from it, rather
   than adding a duplicate.
3. **Intervals on episodes and JJA.** Coverage is 0.77 above 35 µg/m³ and 0.71 in JJA (F.140). Widen by level band and
   season (Mondrian by bin) and fit on the input years only. Cheap; it addresses a documented failure.
4. **Housekeeping at the next rebuild:** the Barkjohn coefficients (F.147); conformal hour bands in local time
   (F.149b). Also check that `calibrate_fect.py:99` still carries Hantana at 7.356 N, which conflicts with gotcha #49
   (7.265 N). It is said to be corrected downstream in `build_dataset_v3_hourly.py`; confirm before the rebuild.
5. **Local check of the low-cost-sensor correction.** PurpleAir 29677 "Gregorys_Road" (on disk, hourly 2020–24,
   ~30k h) sits at **6.909 N, 79.875 E, the coordinates of the AirNow Colombo reference monitor** (OpenAQ 7802,
   2019–25). That makes a free collocation in Sri Lankan humidity: fit Barkjohn-type coefficients locally and compare
   them with the ones FECT uses. F.131 already shows corrected Akurana −5 % against CEA, so expect a confirmation
   rather than a change. It costs an afternoon.
   **Done the same day (F.162):** the reference turned out to be the US Embassy BAM (AirNow re-publishes it). Daily
   r 0.97. The label reads **0.60** of the BAM, and its seasonal swing is **2.25× [1.61, 3.14]** too large because clean
   SW-monsoon months are crushed. Nights are over-read (+0.22). The level does not transfer to Kandy (F.131 says −5 %
   at CEA), but the swing and night distortions give a mechanism for the seasonal defect and strengthen item 1.
   **Kandy check (F.163):** the FECT/CEA ratio also falls in Jun–Sep (Akurana 0.66 [0.59, 0.83] of its Nov–Mar value;
   Hantana 0.21), with a monthly shape matching Colombo (r 0.82/0.90). Not collocated, seen days: supporting only.

**Do not reopen:** spatial-pattern learning without new data (six nulls; F.158–F.160); κ / confinement; hourly-RH
label (F.143); washout (F.145); box ventilation (F.144); HYSPLIT class (F.156); a downscaling or deep model for P.
A better spatial pattern needs spatial **observations** (KOALA multi-site archive; the collocate-then-spread campaign),
not more modelling.

---

## 3. Data available without institutional overhead

### Checked and closed (2026-10-29)
| source | finding |
|---|---|
| IQAir Kandy | "data provided by a satellite-derived model": no station. Scraping is also against their terms. |
| WAQI Kandy | the feed is CEA AirShare (the station we have). The ~10 extra "Kandy" entries all have the **same address** (Department of Education, Bogambara = the AAQMS site): duplicate feeds of one station, no recent data. |
| aq.cea.lk locations | 31 locations; **only one in the Kandy area** (id 4). Already pulled (network daily 2024–26, F.134). |
| OpenAQ | 4 Sri Lankan sites (Colombo AirNow + embassy, Jaffna, Kotte); none in Kandy. |
| Sensor.Community | no Sri Lankan sensors. |
| PurpleAir on disk | Kandy TR7 (21923): ~46 h in total, useless. Gregory's Road is in Colombo (see §2.5). |

### Worth getting (free, a key at most)
| source | use | value |
|---|---|---|
| **PurpleAir API key** (1 M free points; hourly history for 5 sensors over 5 years ≈ 0.2 M rows) | search 7.1–7.5 N, 80.4–80.9 E for sensors we do not know about | high **if** any exist; it is the only free route to a second point inside the basin |
| **US Embassy Colombo + AirNow Colombo** (OpenAQ S3, 2017–25) | the §2.5 collocation; a reference check on B's day-to-day | medium |
| **IGRA2 Colombo radiosonde** (43466, through 2026) | check ERA5 BLH over the island (not the valley) | medium-low: F.144 already shows reanalysis ventilation fails at the floor |
| **FIRMS fire counts** (VIIRS 375 m) | episode term for B (South India and Sri Lanka burning) | medium; would target the episode under-coverage |
| **CAMS global forecasts (ADS)**, hourly 0.4°, 2015– | a second hourly prior; species | medium; same account as EAC4 |
| **GEOS-CF `aqc`** gases (NO2, O3, CO, SO2), hourly 0.25° | B/E split by tracer; O3/Ox | medium; physics item 4 already plans it after 1 Nov |
| Gridded surface NO2 (Anenberg 2022 annual 1 km; Cooper 2022 TROPOMI-based) | static check of the emission shape | low: F.159/F.160 say activity layers do not rank places |
| Himawari AHI aerosol | — | **low**: Kandy sits 0.6° inside the disk edge, viewing angle ≈ 68° |
| FY-4 AGRI AOD (viewing angle ≈ 29°) | hourly daytime AOD | unverified access (NSMC registration); MAIAC already gave no BLH signal (F.146) |

**Not obtainable without overhead:** the full CEA record with met (agreement), NBRO history (request), KOALA
multi-site 2019–20 (request; the one existing spatial test of P), CEA passive NO2 2013–17 (asked 2026-08-12, not
supplied), MOSDAC INSAT AOD (approval pending).

**Bottom line:** no free source closes the CEA 2021-07 → 2022-10 gap or gives a second Kandy reference point. The only
free lead that could add spatial information is a PurpleAir area search.

---

## 4. Wider geographic scope

### What the evidence supports
| property | evidence | transfers reliably? |
|---|---|---|
| level (daily, cross-city) | confirmed on 72 fresh cities (F.117) | **yes**, given one local reference station for the level. Without one, Kandy's satellite level was +23…+34 % high (F.131); the scorecard's level errors run −4 to +30 %. |
| season | ten-city seasonal r 0.94–0.996 | **yes** |
| diurnal shape | 0.60–0.98 in nine of ten cities; Yichang −0.33; transfers only in the deep tropics (F.55) | **mostly**, with checks |
| day-to-day | Colombo: level −2 to −4 %, season 0.93–0.95, **no skill beyond climatology** (sea breeze, F.86/F.87) | **no** for coastal cities; ≈ reanalysis inland |
| 1 km spatial pattern | ρ −0.06 to 0.78 across ten cities; ceiling ≈ 0.2–0.28; ordering a coin flip (F.159) | **no** — a stated prior, never a result |

### What a reliable expansion looks like
- **Product:** basin-mean hourly/daily PM2.5 with calibrated intervals, per city, **with the level set by a local
  reference station** (one station, same-day reading, was worth ≈ +58 % in F.124). Maps carry the assumed-pattern
  label.
- **Sri Lanka:** the AirShare network has 31 locations (regulatory + IQAir + NBRO sensors) with daily records
  2024–26 already on disk. Scoring each inland town against its own monitor would extend the evidence without new
  data access. Coastal cities (Colombo, Jaffna, Trincomalee) need a sea-breeze term before any day-to-day claim.
- **Region:** India CPCB CAAQMS (hourly; open, if clumsy, through the portal; mirrors exist) and Bangladesh DoE
  2012–25 (Mendeley) give tropical South Asian analogues. They are the panel's missing tropical lowland/coastal
  cities.
- **Rule constraint:** the HARD RULES say "single target: Kandy". Expansion is a programme decision (Paper 1
  already covers the cross-city question); do it after the thesis.

---

## 5. Recommended order

| # | action | who | blocked by |
|---|---|---|---|
| 1 | read and lodge the F.155 pre-registration, confirm on the full CEA record, rebuild without FECT seasonal sharpening | user then model | CEA agreement |
| 2 | Gregory's Road ↔ AirNow Colombo collocation (local LCS correction check) | model | nothing |
| 3 | free PurpleAir key, area search around Kandy | user (key) then model | nothing |
| 4 | level- and season-binned interval widening, fitted on input years | model | nothing (spec first) |
| 5 | FIRMS + GEOS-CF `aqc` for B episodes and tracers | model | EE reset 1 Nov |
| 6 | NO2/CO as local-increment tracers; then PM10 | model | CEA units + agreement |
| 7 | AirShare inland-town scorecard (Sri Lankan expansion, level and season) | model | after the thesis |

Every scored item gets a committed spec before it is run (project rule).
