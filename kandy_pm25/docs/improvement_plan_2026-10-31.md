# Improvement plan, 2026-10-31 — everything still worth doing under our limits

Limits assumed: no new sensors or money; the CEA agreement is being signed (user); the thesis is frozen (changes go
to `CHANGELOG_thesis.md` and the papers); every model change is tested with rules written down before the run, and
adopted only if it passes on data it was not fitted to. Builds on the parallel session's forward audit
(`docs/model_audit_forward_2026-10-29.md`) and does not repeat its closed items.

## 0. What the evidence now says (what the plan is built on)

| axis | state | source |
|---|---|---|
| where in the valley | **closed** without local measurement: transfer, activity layers, learned patterns, embeddings, LUR, dynamic transport, the CEA–Hantana pair all fail | F.61, F.111, F.124, F.158–F.161 |
| level after 2023 | satellite says 2024 is ordinary; the CEA station steps up ~1.36× after its late-2022 restart | F.164 |
| day-to-day after mid-2025 | **fixed**: island network, held-out daily r 0.52 → 0.73 | F.165 |
| day-to-day 2019–2023 | about as good as scaled reanalysis, no skill beyond season by squared error | F.139 |
| season | **the largest remaining error**: field swing 3.3× vs CEA 1.8–3.1×. Mechanism found: the low-cost label inflates the seasonal swing ×2.25 (Colombo BAM) and the same shape appears at Kandy; the season is sharpened to that label | F.152–F.155, F.162, F.163 |
| intervals | 87 % held out overall but 0.77 above 35 µg/m³ and 0.71 in JJA; 2025–26 widening was fitted before the network timing | F.137, F.140, F.165 |
| weekly cycle | measured at CEA (Sunday mornings −21 %); the field carries about half | F.157 |
| episodes | frequency fixed in the extension; timing not | F.37/F.39 |

The single highest-value move is therefore **the season**: fix it at its cause (the label), not by another patch.

## 1. Moves, in order

### Phase 0 — obligations (no test needed)
- **0a Ledger hygiene.** Done 2026-10-31: renumbered F.164/F.165 (parallel-session clash). From now on, read the
  ledger tail immediately before writing a new F number.
- **0b Propagation (gotcha #55, four targets).** Release repo: check whether it builds the 2024–26 extension; if it
  does, port `extension_network_timing.py` and re-run its parity check; either way sync its ledger copy and README
  (V6.GL.03 note, network timing, station restart). Model reference + COMBINED, PROJECT.md, public README.
- **0c Thesis changelog.** Record F.158–F.165 as post-freeze findings with the thesis sentences they touch.

### Phase 1 — quick, unblocked, each with rules fixed before the run
- **1a Re-fit the 2025–26 interval after the network timing.** Coverage of the shipped 90 % band at CEA on held-out
  days, before vs after F.165; if coverage now exceeds 0.92 or falls below 0.85, refit the extension's widening
  factor on fit-period days only. *Gain:* honest bands for the newest years. *Cost:* an hour.
- **1b Level- and season-binned interval widening (F.140).** Fit k separately for (level band × season) on the CEA
  fit period (2019 → mid-2021), score coverage on 2022–23. Adopt if held-out coverage in the two bad cells (> 35 µg/m³,
  JJA) rises to ≥ 0.85 without pushing any cell above 0.95. *Gain:* the intervals stop failing exactly when people
  look (episodes). *Cost:* half a day; rebuild of v2/v3 + export.
- **1c Weekly cycle in the local increment (F.157).** Day-of-week factor on the increment `max(T−B,0)` (not on B:
  regional air has no week), fitted on CEA 2019 → mid-2021, mean-preserving within each week. Adopt if held-out
  (2022–23) day-of-week profile error falls and daily squared error does not rise. *Gain:* a measured human signal
  the map currently halves. *Cost:* half a day + rebuild.
- **1d Same-day stacking for 2019–2023 day-to-day (audit §2.2).** The field and scaled CAMS make partly independent
  errors (F.139). Test a two-weight blend of the field's daily anomaly with CAMS's (weights fitted on the CEA fit
  period, level-free), scored on held-out days. Adopt only if paired squared error improves with the interval
  excluding 0. *Gain:* the first day-to-day skill beyond season for the anchored years. *Cost:* half a day.

### Phase 2 — after the Earth Engine reset (1 Nov)
- **2a Episode term for the background.** FIRMS fire counts (MODIS, history from 2000; VIIRS NRT for recent days) in
  the upwind sector (South India, Sri Lanka) × HYSPLIT/GEOS-CF transport, as a predictor of B's daily anomaly. Test:
  does B with a fire term track the CEA station's episode days (top decile) better on held-out years? *Gain:* episode
  timing, the one thing the tail correction cannot fix. *Note:* GEOS-CF on GEE currently ends 2026-01-02.
- **2b Tracer split (physics item 4).** GEOS-CF CO/NO2 (and species already pulled 2019–23) to split B from the local
  increment hour by hour; check against CEA CO/NO2 once the gas units are confirmed by CEA. *Gain:* an independent
  handle on f by hour. Blocked partly on CEA units.

### Phase 3 — the root-cause rebuild ("anchor v4"), registered
- **3a Reference-equivalent labels.** Fit an instrument correction for the PurpleAir label against the collocated BAM
  (Colombo, 667 days; F.162): level, RH and concentration dependence, hour of day — fitted on Colombo only, never on
  Kandy CEA. Apply to the FECT records → corrected labels.
- **3b Retrain T on corrected labels; season carried by B (F.155); no FECT seasonal sharpening.** One registered
  rebuild of the whole chain (gotcha #53), confirmed on CEA days the model has never seen (the F.155 pre-registration
  extended with 3a). Primary endpoint: held-out seasonal swing error and daily squared error at CEA.
  *Gain:* removes the largest error at its cause; makes the level, season and night ordering consistent with the
  reference instrument. *Blocked by:* the user's read of the pre-registration + CEA agreement. Draft the amended
  registration now; run nothing on held-out CEA days until it is lodged.

### Phase 4 — needs a key or a reply (user)
- CEA API key → Now tier network timing goes live (code is live and idle).
- PurpleAir API key → search 7.1–7.5 N, 80.4–80.9 E for unknown sensors (the only free route to a second in-basin point).
- KOALA 2019 multi-site archive (outreach drafted) → the first test of the map itself.
- CEA answers: instrument, gas units, the October 2022 restart (F.164).

### Not doing (closed, with reasons in the ledger)
Ranking towns, activity-based spatial variance, learned/transferred patterns, dispersion overlays, GEMS/Himawari,
re-levelling 2024 to V6.GL.03 (−1.6 %, not worth a rebuild), anchoring 2025–26 to the post-restart station.

## 2. Webapp and paper follow-through (after each adopted change)
Re-export + QA gate; tier notes and About text; the evidence numbers on the Data tab; release port; Paper 1 untouched
(its registered pipeline is independent of the Kandy field).

## 3. Proposed execution order
0a ✓ → 0b, 0c → 1a → 1b → 1c → 1d → (1 Nov) 2a → 3a draft + amended registration (for the user's read) → 2b when
CEA units arrive → 3b after lodging.
