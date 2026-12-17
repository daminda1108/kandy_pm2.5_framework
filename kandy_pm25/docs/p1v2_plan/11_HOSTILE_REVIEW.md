# 11 — Hostile referee review of the integrated plan (2026-12-17)

**Reviewer stance:** senior referee, environmental statistics and atmospheric measurement. I tried to break
`10_INTEGRATED_PLAN.md` before any number is scored. I read the plan, the brief, experts 01–05, the decision record
with amendment 1, and the two-sensor forensics.

**Checks run** (read-only, project venv; scratch at
`C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\p1v2_plan\hostile\`):
- `h3_hm1.py`: H3 power under perfect calibration; H-M1 power at the Holm step it will actually face.
- `noise.py`: the direction of the σ²_T correction when σ̂²_T is too large, or when input and truth errors covary.
- Inline checks:
  - one station vs scaled CAMS on the old 69-city diagnostic (`k0_diag_percity.csv`);
  - which census networks lie outside the old frames (`p1_data/out/census_ref_D30.csv` against `stations_all.csv`).

Every number below comes from those runs or from the planning files. All of them are planning evidence from the
retired frame, not findings.

---

## Verdict

**Not lodge-able as written. Lodge-able after the fixes below, on one condition:** the metadata-only confirmation
census (fix to R1) must show a usable confirmation set. If it does not, the in-window confirmation cannot carry the
confirmatory claim, and the 2027 prospective arm must become primary.

Severity counts:
- **2 fatal.** Both are fixable before `p1v2-spec`.
- **11 major.**
- **10 minor.**

The plan is far better than the old work:
- one clock for all arms;
- truth fixed before k is chosen;
- `InfoSet` with planted-leak tests;
- network as the unit of inference;
- spec read by code.

Most of the remaining risk comes from three things:
1. **Freshness.** Who is left to confirm on.
2. **What the truth can mean.** The truth is the same network's own sites.
3. **Statistical machinery** tuned to more networks than will exist.

---

## Fatal

### R1 (fatal). Network-level freshness leaves almost no confirmation set, and the "fallback" is the real design

**Evidence.** Cities with ≥ 5 merged reference sites in the census span 44 networks (278 cities). Compare them with
the networks already present in the old 86-city/CNEMC frame (`stations_all.csv`; this check does **not** yet include
the 72 confirmation cities or the 93-city frozen panel, which can only remove more):
- **Only 16 networks, holding 19 cities, are untouched.** Most are single cities: GR, FI, MT, MK, IS, PT, SK, SI, SE
  and XK in EEA, plus HU, ZA, UK-AURN, ID, CO-city and AirNow-MX.
- Every large network is forced to D:
  - JP (70 cities), KR (43), US (27), ES (17), DE (15), IN-CPCB (14), MX-Sinaica (8);
  - IT, FR, TH, BE, CL, TW, AU, AT.
- The new sources do not rescue this:
  - MOENV is Taiwan, NSW is AU and CPCB is IN, all already touched;
  - SIMAT is probably the old Sinaica Mexico City;
  - RMCAB is in the same country as the old Medellín network.
  Only the Brazilian state agencies are clearly new.

**Consequences.**
- §12.1 step 3 (the fallback) will certainly fire.
- Under the "≤ 20 % previously scored" rule, JP (4/70) and KR (1/43) re-enter. Cn then becomes roughly JP + KR + the
  Brazilian states + RMCAB + singletons.
- Re-randomisation "balanced on region" is infeasible when D holds all of Europe and North America.
- The power table, H3 and every family-1 statement assume 10–15 representative Cn networks. None of those assumptions
  has been checked against the ledger.
- JP and KR cities may also have had census PM summaries computed (the forensics found this for CNEMC:
  `spatial_signal`, mean, P90). The plan does not say whether a census summary counts as "previously scored".

**Fix.**
1. Before `p1v2-spec`, run the freshness ledger now, on metadata plus file scans only:
   - every frame (86, 72, 93, `validation_ladder.csv`, `panel_census.csv`, the census summaries);
   - the 2026-12-17 scratch scripts.
2. Then simulate the §12.1 assignment and print the realised Cn: networks, cities, region and tropical shares.
3. Count any city with a computed PM2.5 summary as "previously scored".
4. Pre-commit a metadata rule now:
   - **if Cn < 8 networks or < 25 P1 cities, or the balance criteria fail:** the 2027 prospective arm becomes the
     **confirmatory** test, Holm-controlled on all networks, and the in-window Cn becomes a registered replication;
   - **otherwise** keep the default.

   Make this author decision A1, with this rule as the default (see §D below).

### R2 (fatal). Confirmation PM2.5 enters the discovery phase through F1 and λ_k training

**Evidence.** §5.1 says F1 is "trained leave-one-network-out on every other network's cities". §5.2 says λ_k is
"fitted LONO on other networks". Neither restricts training to D. So in the discovery run:
- the F1 used for D cities is trained on Cn labels;
- F\* is chosen on a model that has seen Cn;
- the analyst loads Cn PM2.5 before `REGISTERED.json` exists.

The scorer's refusal guards *scoring*, not *loading*. This is the same class of failure as the old census summaries.

**Fix.**
1. During discovery, F1, F1-linear and λ_k are trained on D networks only (LONO within D). The data loader refuses Cn
   PM2.5 files until `REGISTERED.json` exists. This is a test in `test_p1v2_infoset.py`.
2. Pre-register which F1 scores Cn:
   - **(a)** the frozen D-trained F1 and λ_k. **Recommended:** the registered object is then exactly what was chosen.
   - **(b)** a retrain by frozen code on D ∪ (Cn minus the target network) after registration.

   Option (a) keeps F\* fixed. Option (b) changes F\*'s skill after selection.
3. Hash the D-only model files into `p1v2-discovery`.

---

## Major

### R3 (major). LONO excludes the target *network*, not the target *city* or region: same-city leakage through a second provider

**Evidence.** The plan defines network = provider × ISO. The same urban centre can carry sites from two providers.
Examples:
- US-embassy AirNow × IN beside CPCB × IN;
- AirNow × MX beside SIMAT or Sinaica;
- the OpenAQ Taiwan copy beside MOENV direct;
- CO-city beside RMCAB.

F1 trained "on every other network's cities" then learns the target city's own daily PM2.5 from the other provider's
label. Coverage assertion (c) checks network only.

There is also a softer leak. LightGBM sees day-of-year, |lat|, coast distance and CAMS. From those it can recognise
region-date episodes in neighbouring networks' same-day labels: EEA countries share synoptic episodes, and so do JP
and KR. That inflates in-window F1 relative to the 2027 F1, which cannot see same-date labels.

**Fix.**
1. Assign each urban centre to exactly one network. Other providers' sites are merged as duplicates or dropped, and the
   drops are listed.
2. F1 training excludes:
   - the target network;
   - **every city within 300 km of any target-network city**, in any network. The radius is a sensitivity at
     100/300/600 km.
3. Report F1 skill in-window against F1 skill on the out-of-era June weeks, both computed with the frozen model, as an
   optimism check.
4. Add a planted-leak test: same UC, different provider.

### R4 (major). H1 is a foregone conclusion and spends a Holm slot

**Evidence.** On the old 69-city diagnostic:
- one site read raw beats *scaled* CAMS in **90 %** of cities;
- the median MSE ratio is **0.31** (θ ≈ −1.2).

A LONO LightGBM will narrow this but not reverse it. A reviewer will ask why the confirmatory family leads with a
result known in advance. The forensics already called the analogous old H3 "guaranteed in sign".

**Fix.**
1. Make H1 a **gate** (fixed sequence at α = 0.05), followed by Holm over the remaining tests at full α. This is a valid
   FWER-controlling gatekeeping procedure.
2. Re-cast H1 against an informative margin fixed now from planning evidence, e.g. θ̄(1) < log 0.5. Say so in the
   text.
3. The scientific weight belongs to the size and between-network spread of θ(1) (H3) and to fusion (H2).

### R5 (major). The truth is the network's own sites: shared calibration and siting bias give M_k a free advantage and cap the curve at self-consistency

**Evidence.**
- Truth and inputs come from one provider. They share:
  - instrument type and method (BAM, TEOM-FDMS, T640, β-gauge);
  - transfer standards and QC;
  - data-version state;
  - the operator's siting philosophy.
- M_k inherits the network's level scale b_net. F1, trained on other networks, cannot. So part of θ(1) is "agreeing
  with your own network's instruments", not "being right about exposure". (`10_INTEGRATED_PLAN.md` §10.7 notes that
  the cluster absorbs b_net, but the cluster does not remove it from θ_c.)
- As k grows, M_k converges to the pool's site mean. That mean shares the network's siting bias with the truth's site
  mean. So θ_∞ measures convergence to the network's site composite.
- Voronoi population weighting reweights the same sites. It does not make them a population sample. This is the
  forensics' "network self-consistency" criticism, reduced by the 2-km block but not removed.

**Fix.**
1. Name the estimand honestly in the spec and the abstract: "error against the population-weighted composite of the
   network's own held-out reference sites".
2. Make **θ_V** (the level-free part) a co-reported outcome beside θ for H1 and H2. Run every between-network
   moderator on θ_V as well.
3. Pre-register a cross-method truth sensitivity where it exists: US FRM-only truth against FEM inputs and the reverse;
   EEA method classes.
4. State that the shared-bias floor is unidentified without an independent truth, and that θ_∞ is a lower bound on
   the error against the population-weighted field.

### R6 (major). The noise correction can manufacture slope, and its exclusion rule selects on the outcome

**Evidence (`noise.py`).** Take MSE_k = σ²_T + A + B/k, with A = 0.10, B = 0.25 and MSE_F = σ²_T + 1.

| case | true Δ(1→3) | raw | corrected (exact σ²) | corrected (σ̂² = 1.5σ²) |
|---|---|---|---|---|
| cov = 0, σ² = 0.08 | −0.647 | −0.490 | −0.646 | **−0.772** |
| input–truth error covariance growing with k (0.02) | −0.647 | −0.597 | **−0.804** | **−0.978** |

What this shows:
- The correction assumes the input and truth errors are independent. Shared siting bias (R5) makes that covariance
  grow with k.
- The delete-one jackknife at m_T = 3 deliberately includes spatial-sampling variance, so σ̂²_T is likely to be
  generous.
- Either way the corrected curve is **steeper**. H4 ("stations 2–3 add ≥ 10 %") uses the corrected version, so the bias
  runs in favour of rejecting H4.
- The exclusion rule "MSE_k − σ̄²_T ≤ 0.05·MSE_F in > 10 % of replicates" depends on MSE_k. It removes the
  best-performing cities, more often at larger k. That flattens the high-k end and biases φ upward.

So the correction pushes the k = 3 step one way and the exclusion pushes the asymptote the other. Neither is visible
in the synthetic gate as specified.

**Fix.**
1. Make H4 **raw** for the confirmatory test. Report the corrected value as registered secondary. Alternatively,
   require **both** raw and corrected to reject.
2. Make exclusion depend on σ²_T / MSE_F only, so it is identical for every k.
3. Model the covariance term with the per-draw input–truth distance, or bound it with the 5 km block.
4. The synthetic recovery gate must include a shared network siting bias and an over-estimated σ²_T, and must show that
   H4's type-I error stays ≤ α.

### R7 (major). The coherence screen prunes exactly the heterogeneity the curve measures

**Evidence.** §2.2 drops any site whose median daily log-correlation with its city's other sites is below 0.5.
- Low-coherence sites are where one station fails to represent the city, and where the truth is noisy.
- Removing them makes θ(1) more negative and the curve saturate earlier.
- The screen is run "blind", but its effect has a known direction. The level band [1/3, 3] does the same, more mildly.

**Fix.**
1. Screen for **malfunction**, not for disagreement. Flag a site only if it fails both tests:
   - its correlation with the other sites is below 0.3, **and**
   - its correlation with CAMS is below 0.2;
   - flat runs and step changes are flagged as well.
2. Make "no coherence screen" the primary sensitivity.
3. Report the dropped sites by network.

### R8 (major). m_T depends on how deep a city's network goes, so the truth noise differs by panel

**Evidence.**
- m_T is 3 for cities whose deepest k is ≤ 3 and 5 for cities entering k = 5 or 8 (D3).
- Raw H1–H3 on P1 therefore pool two truth-noise regimes, correlated with network density.
- The §4 selection check (θ(1) on P1 vs P3 vs P5) confounds selection with m_T.
- The joint Bayesian curve, fitted on P1 ∪ P3 ∪ P5 ∪ P8, mixes them too.

**Fix.**
1. Use **m_T = 3 for every city** in every analysis that pools across panels (H1–H3, H-M1, H5, the selection check).
2. Use m_T = 5 only for the P5/P8 curve as a within-panel sensitivity.
3. Alternatively, keep D3 but include m_T as a nuisance covariate and run the selection check within m_T.

### R9 (major). The inference engine is mislabelled and has no rule for disagreement

**Evidence.**
- **The plan's "Hartung–Knapp" is not what the call computes.** `rma.mv(..., test = "t")` gives a t reference with
  model-based SEs; to my knowledge it does not apply the Hartung–Knapp–Sidik–Jonkman variance adjustment, which
  `rma.uni` offers as `knha` [verify against the installed metafor version].
- **The variance components will be unstable.** With 8–12 Cn networks of about 3 capped cities each, network τ² will
  often sit on the boundary at 0. The model-based t is then anti-conservative.
- **The CR2 check can have very few df.** Its Satterthwaite df can fall below 4 with unbalanced clusters, where Tipton
  (2015) advises against trusting it.
- **No rule says what happens if REML-t and CR2 disagree.** That is a forking path.
- **V_c omits the partition draw.** It comes from a day-bootstrap only, so the design variance of R = 5 truth
  partitions is missing, although the estimand is defined as an expectation over them. The MC rule covers orderings,
  not partitions.

**Fix.**
1. **Primary test:** CR2 with Satterthwaite df. Report it only when df ≥ 4. Below that, use the network-level wild
   cluster bootstrap (Webb weights) as the pre-declared fallback.
2. **Rejection rule:** both the REML-t and the CR2 test must reject.
3. **Partition variance:** add the between-partition variance divided by R to V_c, or bootstrap partitions jointly with
   days.
4. **Partition MC rule:** extend it to partitions (R = 5 → 10 if the partition MC SE exceeds 0.1 × the between-city
   SD).
5. **Simulation:** run all of this in the synthetic gate at the realised Cn size.

### R10 (major). Holm steps are mis-stated, so the power and the demotion rule are optimistic

**Evidence.**
- **The α levels are wrong.** With 5 tests the Holm levels are α/5, α/4, α/3, α/2 and α, that is 0.010, 0.0125,
  0.0167, 0.025 and 0.05. The plan calls 0.025 the "middle" step; it is the fourth. Because H1 will certainly clear
  first, every other test faces 0.0125 at its first chance.
- **H-M1 is badly under-powered** (`h3_hm1.py`; two-sided, |δ| = 0.10, 3 cities per network):

  | networks | α = 0.0125 | α = 0.0167 | α = 0.05 |
  |---|---|---|---|
  | 8 | 0.15 | 0.18 | 0.36 |
  | 10 | 0.22 | 0.25 | 0.46 |
  | 12 | 0.30 | 0.36 | 0.54 |
  | 15 | 0.42 | 0.45 | 0.65 |

- **H3 cannot be ordered.** Its success rule (point ≥ 0.70 AND bound > 0.60) is not a p-value, so it cannot take a
  place in the Holm order.
- **One- and two-sided tests are mixed** in one family without a statement.

**Fix.**
1. Use the gatekeeping structure of R4.
2. Define H3's p-value as a one-sided network-bootstrap test of coverage ≤ 0.60, with the point condition as a
   separate success requirement.
3. Run the demotion power check at the level the hypothesis will first face: α/4 = 0.0125 under the gate, or α/(m−1)
   generally.
4. Decide now (author decision A4) that H-M1 is registered secondary unless D supports |δ| ≥ 0.15 as the SESOI on
   external grounds. As it stands, H-M1 in family 1 almost certainly demotes itself, which wastes a registered slot.

### R11 (major). H3 is a weak and asymmetric calibration test

**Evidence (`h3_hm1.py`).**
- Take D with 10 networks and a correctly specified t-based 80 % PI, so mean coverage is 0.81.
- Power to pass "point ≥ 0.70 AND bound > 0.60" is low even so:

  | Cn networks | power at α = 0.0125 | power at α = 0.05 |
  |---|---|---|
  | 8 | 0.54 | 0.66 |
  | 12 | 0.62 | 0.74 |

- **An over-wide interval passes.** The test is one-sided, so an interval of ±∞ is "calibrated".
- **It is really a transport test.** Because of R1, Cn will be regionally unlike D, so H3 tests transport between
  regions, not calibration.

**Fix.**
1. Make the test **two-sided**: coverage must lie in [0.70, 0.90].
2. Add an interval (Winkler) score comparison against a naive PI (D pooled mean ± the D pooled spread).
3. Report the regional composition of Cn beside H3.
4. If the realised Cn is < 10 networks, move H3 to registered secondary and replicate it in 2027.

### R12 (major). The plan never states what is new against Bajgain 2026, EPA NetAssess, Malings 2020 and data fusion

**Evidence.**
- The k ≥ 1 part of the curve (M_k against a composite of the same network's sites) is the subsample-vs-network
  estimand of Bajgain et al. 2026 (*ACS ES&T Air* 3(10):2513), and of the EPA NetAssess removal-bias tools.
  `p1_review_design_alternatives.md` already showed it is pre-empted, and the author's "start from zero, add stations"
  direction brings it back.
- Fusing a few monitors with a CTM is a mature literature: Berrocal-type downscalers, CMAQ/CAMS–monitor fusion, and
  satellite–ground hybrids such as van Donkelaar/ACAG.
- The integrated plan has no novelty or positioning section. A referee's "so what" lands on the k ≥ 2 curve.

**What is genuinely new:**
- (i) the k = 0 → 1 value measured against the **best admissible free estimate**, LONO, under one information clock;
- (ii) how that value is spread across networks, and whether it can be **predicted for a city with no monitor**
  (H3 and the curve posterior);
- (iii) a reference-grade, population-weighted, blocked truth across ~25 networks.

**Fix.**
1. Write a one-paragraph contribution statement into `p1v2_spec.yaml`, built on (i)–(iii).
2. Present the k ≥ 2 curve explicitly as "the Bajgain-type curve on reference networks, relative to F\*".
3. Cite and differentiate:
   - Bajgain 2026;
   - EPA network assessment guidance and NetAssess;
   - Malings et al. 2020;
   - at least one CTM–monitor fusion paper.
4. Re-read Malings 2020 before citing it, to confirm what it actually estimates.

### R13 (major). The F1 training label is not the scoring truth

**Evidence.**
- F1 is trained on "the same composite built over **all** their sites". That includes traffic-class sites and a dense
  Voronoi.
- It is scored against a background-only, m_T-site, stratified composite.
- The level mismatch penalises F1, and therefore F\* and the denominator of every θ, more than M_k: random inputs
  include traffic sites too, but X and R absorb level through recalibration.
- This makes H1 easier and H2 harder, in an unknown proportion.

**Fix.**
1. Build F1's training label with the scoring truth's own rules: background class, the same weights and the same
   ≥ 80 % weight rule, using every eligible truth-class site.
2. Assert label–truth construction parity in a test.

---

## Minor

### R14. The operator arm and the truth share the GHS-POP field

At m_T = 3 the Voronoi cap lets one central truth site carry up to 50 % of the weight. The operator rule picks the
site nearest the population centroid. So H5 is partly geometric: it is larger than it would be against a dense truth.

**Fix:** H5 must also reject with equal-weight truth and with m_T = 5 (where available). Report how often the
operator's first choice was blocked by a truth site.

### R15. The joint curve fit is unbalanced across panels

φ and γ are informed only by P5/P8 cities, which are dense JP/KR/EU networks.

**Fix:** report φ and θ_∞ from the **balanced P8 fit** as the headline. Label the joint fit "conditional on dense
networks". The selection check should use a CI on the P1–P3 difference, not a point difference against 0.105.

### R16. Leakage checks still to verify (no defect found yet)

- **CAMS.** The global system assimilates satellite AOD, not surface PM2.5, as far as I know. Confirm from the Cy49R1
  and Cy50R1 change notes that no surface PM or PM10 observations entered in-window. The regional ensemble, which does
  assimilate surface data, is already excluded.
- **GFAS** comes from FRP with emission factors, and **EDGAR** from activity data. I found no monitor information in
  either.
- **Calendar flags** carry no PM. The fireworks list was chosen from general knowledge, not panel data; freeze it
  before any panel PM is loaded.

**Fix:** add a provenance line per source to the spec.

### R17. Absent or only nominal factors

1. **Secondary-aerosol share.** CAMS sulphate, nitrate, ammonium and SOA fractions are admissible. The secondary share
   governs spatial homogeneity more directly than EDGAR's local share, yet it appears only as AOD components in F1, not
   as a moderator. Add it as a G2 candidate.
2. **CAMS observability.** Cloud fraction and AOD retrieval availability over the city (MODIS or VIIRS) are admissible
   moderators of F error. They are missing.
3. **Site changes inside the window** (instrument swaps, relocations, T640 alignment dates): the truth uses fixed
   monthly means across a break. Add break detection from metadata, then split the site.
4. **Spatial dependence between networks.** Neighbouring EEA national networks share synoptic days, so "independent
   networks" overstates the information. This matters for H-M1. Cluster EEA countries by region as a sensitivity.
5. **Coverage.** Human-activity and meteorological coverage is otherwise good. Excluding mobility and school terms is
   justified.

### R18. Gap days in the truth

On gap days the truth's anomaly form leans on whole-window monthly means. Those days are smoother, which slightly
favours F.

**Fix:** report θ on complete-truth days. This is already a sensitivity; make it a listed robustness check for H1.

### R19. The network cap contradicts expert 03

The plan keeps the size-blind cap, while 03 prefers cities with the largest pool. The size-blind cap starves P3 and P8.
This is acceptable, because it avoids selecting on density, but the contingency counts (§4) must be computed after the
cap.

### R20. Compute and feasibility

- **Downloads.** The large night items are:
  - OSM, 3–8 GB;
  - GFAS, 1–3 GB;
  - ERA5 pressure levels, 2–4 GB;
  - WorldPop, 2–5 GB;
  - the OpenAQ and EEA archives.

  Together that is roughly 15–25 GB, or about 3–6 nights on the free window. ERA5 pressure levels and FIRMS serve
  exploratory factors only.

  **Fix:** run panel-critical items 1–9 first and defer items 16, 18 (outside panel countries), 23 and 26 until after
  the panel freeze.
- **GEE.** Population-weighted hourly reductions for about 150 UCs × 36 months × 2 products are feasible in monthly
  chunks (gotcha #110). Budget the EECU before starting.
- **Scoring compute.** The draw averaging makes local scoring feasible.
- **Synthetic gate.** "200 full-pipeline replicates" including F1 LONO refits is about 200 × 30 × 5 LightGBM fits.
  Specify the synthetic gate at the arm, scorer and meta level with a fixed synthetic F.

### R21. The prospective start date slides

§12.3's start date ("the day after the freeze is pushed") is chosen later and could be timed.

**Fix:** fix a calendar date now, e.g. 2027-03-01 → 2028-02-29.

### R22. The background-truth rule (D6) is outcome-blind, but only if coded first

It is decided on metadata and availability counts, which is acceptable.

**Fix:** implement it as frozen code under `p1v2-spec` before any panel build, so the 80 %/90 % decision is
mechanical.

### R23. Small corrections

- **D17:** the Eurostat HDD/CDD definitions as written match my understanding; still verify.
- **Stagnation:** the threshold triple matches Wang & Angell 1999 as commonly cited; verify the primary source.
- **H2:** define its margin.
- **Arm-selection bound:** the "90 % network-bootstrap" bound used to pick the arm on D should use the cluster-t if D
  has < 15 networks.

---

## §16 decisions: my recommendations

| # | plan default | referee |
|---|---|---|
| A1 | 2027 is a replication | **Rule-based.** 2027 becomes primary (confirmatory) if the realised Cn is < 8 networks or < 25 P1 cities, or fails balance (R1). Otherwise use the default. Decide the rule now; the counts come from metadata. |
| A2 | start the day after the freeze push | **Fixed calendar date** (R21) |
| A3 | ≥ 80 % cities and ≥ 90 % networks | agree; code it first (R22) |
| A4 | keep H-M1 in family 1 | **Disagree.** Make it registered secondary now: power is 0.15–0.42 at the level it will face (R10). Alternatively justify |δ| = 0.15 externally. |
| A5 | operator siting in gated family 2 | agree, with the equal-weight and m_T = 5 co-requirements (R14) |
| A6 | ≤ 20 % previously scored | agree, but count census summaries as "scored". This fallback is the de facto design: say so (R1). |
| A7 | end 2026-05-11 | agree |
| A8 | install R | agree; verify the HKSJ/`adhoc` support in `rma.mv` (R9) |
| A9 | CNEMC: IDs, code and θ only | agree |

## Minimum set before lodging

The five changes without which I would reject:
1. **R1:** freshness ledger and Cn census plus the A1 rule.
2. **R2:** a D-only F1 and a Cn read-guard.
3. **R3:** a city/region exclusion zone in LONO.
4. **R6:** H4 raw (or both), and an MSE_k-free exclusion rule.
5. **R9 and R10:** the corrected test engine and the corrected multiplicity.

R4, R5, R7, R8, R11, R12 and R13 must be fixed before submission and should be fixed before lodging.
