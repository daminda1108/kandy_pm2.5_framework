# Inventory of the assumptions, facts and claims the programme rests on (2026-12-15)

Input to the external fact-check and the hostile review. Each item has an ID. **Status** gives what the project
currently says: *external* = taken from outside sources; *assumed* = a modelling choice; *measured* = our own result.

## K. Kandy and Sri Lanka facts (external)

| ID | claim | status |
|---|---|---|
| K1 | Kandy municipal population 98,828 (2012 census); ~389,000 weekday commuters (World Bank 2020) | external |
| K2 | Kandy is a valley/basin city; relief ~850 m in the domain; Hantana ridge S/SSW of the core | external/measured |
| K3 | Kandy has no biomass-burning season; the Mar–Apr peak is inter-monsoon stability plus transboundary transport | external + assumed |
| K4 | Regional/transboundary transport is a large, seasonal share of PM2.5 in Sri Lanka (World Bank 2022: >50 % transboundary in South Asia) | external |
| K5 | Kandy PMF source apportionment (Seneviratne 2017, Katugastota): traffic 7.6 %, biomass burning 14.1 %, regional-dominated | external |
| K6 | KOALA/NIFS 2019 annual mean ≈ 24.5 µg/m³ (Senarathna et al. 2024, CJS 53(2):197–206), a valley-floor point | external |
| K7 | NBRO Kandy daily PM2.5 2021–22 (Nirmani 2025, digitised); Aug–Sep 2021 COVID curfew | external |
| K8 | CEA Kandy AAQMS (Bogambara 7.2906 N, 80.6337 E), hourly 2019→, gap 2021-07→2022-10 (no funds), restart Oct 2022 | external |
| K9 | Sri Lanka 2022 economic crisis: fuel shortages, reduced traffic, power cuts (relevant to the 2022–23 level) | external |
| K10 | Sri Lanka national ambient PM2.5 standard 25 (annual) / 50 (24 h) µg/m³ | external |
| K11 | Kandy valley nights: drainage flows / inversions trap pollution on the floor | assumed |
| K12 | Colombo US Embassy BAM (OpenAQ 7802) is a reference-grade instrument, collocated with PurpleAir 29677 | external |
| K13 | FECT sensors: Akurana ~460 m 7.366 N 80.618 E; Hantana ~738 m 7.265 N 80.625 E (PurpleAir) | measured (SRTM) |

## I. Instruments and calibration (external)

| ID | claim | status |
|---|---|---|
| I1 | PurpleAir PA-II over-reads PM2.5 by ~30–40 %; Barkjohn 2021 US-wide correction 0.524·cf1 − 0.0862·RH + 5.75 | external |
| I2 | Low-cost optical sensors over-read at high RH from hygroscopic growth; κ-Köhler form; κ for ambient aerosol 0.1–0.9 | external |
| I3 | A correction fitted at one site (Colombo) transfers to another (Kandy) in shape | assumed (level shown NOT to transfer, F.178) |
| I4 | BAM-1020 is a reliable hourly reference; known BAM artefacts (RH, negative values, hourly noise) are small for daily means | external |
| I5 | Nighttime over-read by low-cost sensors relative to reference is a known artefact | external |
| I6 | The CEA AAQMS instrument (type unknown to us) is a regulatory-grade PM2.5 monitor | external, **unverified**; examiner says CEA data unreliable |

## D. Data products (external)

| ID | claim | status |
|---|---|---|
| D1 | van Donkelaar V6.GL02.04 / V6.GL.03 PM2.5 is accurate at annual scale in South Asia; our finding: +23…+34 % high at Kandy | external + measured |
| D2 | CAMS EAC4 reanalysis PM2.5 has known biases in South Asia; usable as a daily shape | external |
| D3 | GEOS-CF v1 PM2.5 (ended 2025; v2 from 2025-08-04, not back-processed) | external (verified 2026-12-15) |
| D4 | MAIAC AOD 1 km; MODIS Terra/Aqua near end of mission | external |
| D5 | ERA5 2 m RH and BLH at 0.25° are adequate for Kandy; ERA5 smooths valley-floor saturation | assumed |
| D6 | IMERG V07 rainfall is gauge-consistent at Kandy (0.98× Katugastota), ERA5-Land 2.1× | measured |
| D7 | GHAP (Wei et al.) 1 km PM2.5 is methodologically independent of van Donkelaar | external |
| D8 | EDGAR v8.1 PM2.5 emissions grid for Kandy ≈ 28.7 g/s | external |
| D9 | OpenAQ station metadata (reference vs low-cost class) is reliable | external |

## M. Methods (external literature + our choices)

| ID | claim | status |
|---|---|---|
| M1 | Additive background + local increment decomposition (Lenschow 2001 "urban increment") is a standard approach | external |
| M2 | A lag-free gradient-boosted quantile model on reanalysis drivers can estimate hourly PM2.5 at a point | assumed |
| M3 | Split-conformal intervals keep coverage when the instrument and site change | assumed (questioned, F.178) |
| M4 | Leave-one-year-out with a 14-day buffer controls temporal leakage | assumed |
| M5 | Level-free daily error (squared log anomaly) is an appropriate primary metric | our choice |
| M6 | Month-block bootstrap gives honest intervals for paired daily differences | our choice |
| M7 | Station-count value-of-information: one station read daily −30 %, two −46 %, recalibration 11–15 %, on 86 dense reference networks | measured |
| M8 | Residual coherence (ρ ≈ 0.86) predicts a station's value | measured |
| M9 | Spatial pattern within a 15 km city is information-limited (six nulls; ρ ≈ 0.2–0.28) | measured |
| M10 | Local fraction f ≈ 0.505 is a decomposition property, consistent with measured 0.36–0.53 | measured |
| M11 | In-vehicle exposure factor 1.5 (Apte 2011; Adikaram 2025) | external |
| M12 | WHO 2021 AQG annual 5, 24 h 15; IT-1 75, IT-2 50 | external |
| M13 | Pre-registration on OSF of every confirmatory test; frozen code; parity checks | process |
| M14 | Box-model ventilation (BLH·u) does not describe the valley floor (F.144) | measured |
| M15 | GraPhy-type GNNs lose to IDW below ~0.16 sensors/mi² (Kandy 0.023) | external |

## V. Headline results to stress-test (measured)

| ID | result |
|---|---|
| V1 | V5/V6-H at CEA 2019–23 (out of sample): daily r 0.66, within-month 0.63; beats CAMS −0.048 [−0.081, −0.018]; ties after the restart; ties a CAMS×GEOS-CF blend after the restart |
| V2 | Out-of-time 2024-10→2025-08 (83 days): ties CAMS, beats GEOS-CF |
| V3 | Level bracket 15.5–19.1 µg/m³ (2019–23 mean), ≥ 3× WHO AQG |
| V4 | V5 label reads 1.40× CEA at Akurana; restart step also in Akurana/CEA (flat ratio) |
| V5 | Nights: V6-H 1.00 vs CEA 0.77; remaining gap a site difference |
| V6 | Paper 1 station-count curve (M7) and its claim "a station's value lies in its same-day reading" |
