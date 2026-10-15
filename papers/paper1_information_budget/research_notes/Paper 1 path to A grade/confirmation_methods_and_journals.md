# Confirmatory test of a station-count learning curve, and target-journal expectations

Scope: (a) how to pre-register and confirm the k-station learning curve (k = 1/2/3/5/8; post-hoc 42/53/56/58/61 % error reduction, 86 cities) on fresh cities; (b) what candidate journals require and what their reviewers criticise.

**Provenance key.** [V] = verified this session from the page linked. [K] = standard reference cited from prior knowledge. Its DOI was **not** re-fetched this session, so check it before citing. Everything else is marked as inference or listed as a gap.

## 1. How to specify the confirmatory hypothesis for a curve (parametric vs step contrasts, TOST/SESOI, simulation power)

### Takeaway
Register **nonparametric paired step contrasts** as the primary, decision-bearing hypotheses. Use one-sided superiority for k=0→1 and k=1→2, and an equivalence or inferiority test (TOST against a pre-stated smallest effect of interest) for "diminishing returns beyond k=2". A parametric fit, such as a saturating exponential or inverse power law, should be a pre-specified **secondary, descriptive** summary (asymptote, k at half-saturation). Learning-curve shape is not reliably a single parametric family. Set power by simulating whole cities, using the post-hoc 86-city data as the generating distribution.

### Cited Findings
- Learning curves are often but not always well described by power-law or exponential families. Ill-behaved curves (non-monotone, phase changes) occur, so a review warns against assuming one shape. — [K] Viering & Loog (2023), "The shape of learning curves: a review", IEEE TPAMI, https://doi.org/10.1109/TPAMI.2022.3220744
- An inverse power law, error = a·n^(−α) + b, fitted with weighted nonlinear least squares, is a standard way to extrapolate a classifier's learning curve and predict the sample size needed. — [K] Figueroa et al. (2012), BMC Med Inform Decis Mak 12:8, https://doi.org/10.1186/1472-6947-12-8
- TOST equivalence testing: declare equivalence when both one-sided tests against ±SESOI reject (that is, the 90 % CI lies inside the bounds). The SESOI should be justified from theory, practical cost or prior effect sizes, not chosen afterwards. — [K] Lakens (2017), Soc Psychol Personal Sci 8:355, https://doi.org/10.1177/1948550617697177 ; Lakens, Scheel & Isager (2018), AMPPS 1:259, https://doi.org/10.1177/2515245918770963
- Simulation-based power (generate data under the assumed model, analyse each replicate with the planned test, count rejections) is the recommended route when there is no closed form, as with clustered data and resampling tests. — [K] Arnold et al. (2011), BMC Med Res Methodol 11:94, https://doi.org/10.1186/1471-2288-11-94 ; for mixed models, `simr`: Green & MacLeod (2016), MEE 7:493, https://doi.org/10.1111/2041-210X.12504

### Inferences (recommended design, for the writer to adapt)
- **Primary hypotheses (paired within city; effect = median over cities of the within-city change in skill, after averaging over splits):**
  - H1: Δ(0→1) > 0, one-sided. This is the "any station helps" claim.
  - H2: Δ(1→2) > 0, one-sided.
  - H3, diminishing returns: Δ(2→8) < δ (non-inferiority/equivalence, TOST). Δ is in percentage points of error reduction. With the post-hoc values (53 → 61 %, i.e. +8 pp from k=2 to 8), a δ of 5 pp would **probably fail**, and a δ of 10 pp is plausible. **δ must be fixed from a cost argument before data access** (for example, the pp gain that justifies roughly six extra stations at the F.101 cost), not from the post-hoc curve. Otherwise "diminishing returns" is guaranteed by construction.
  - Prefer contrasts on adjacent or pre-chosen k pairs over a test of the whole curve shape. Holm-correct across the registered family (H1–H3 plus any band contrasts).
- **Secondary (descriptive):** fit E(k) = E∞ + (E0 − E∞)·exp(−k/k*) and an inverse power law per city or pooled, and report AIC/LOO comparison, the asymptote and k*. Do not make a confirmatory claim hinge on which family wins.
- **SESOI justification options:** (i) a cost or decision threshold, (ii) the between-split SD of the post-hoc effect (an effect smaller than the design noise is not actionable), (iii) a fraction of the k=1 effect, for example "≤ 20 % of the k=1 gain".
- **Power by simulation:** resample cities, with replacement, from the 86 post-hoc cities (their per-city curves, with a shrinkage of the post-hoc effects toward zero, e.g. ×0.5–0.75, to allow for winner's curse). Re-run the full planned pipeline (splits × cluster bootstrap × Holm) for candidate fresh-city counts N. Report N for 80/90 % power, **and** the minimum detectable effect at the N actually available. The detection limit is the quantity to quote if H3 is "not rejected".
- Pre-register the averaging over the 21 splits as part of the estimand, so the unit is a city mean over splits. A single split is one draw (project gotcha #97).

### Gaps
- No atmospheric-science paper was found that pre-registers a station-count learning curve. The design above is synthesised from general methods literature, and novelty is plausible but not verified.
- No consensus source on the SESOI for air-quality estimation error. It must be argued from cost or policy.

## 2. Leakage and spatial dependence (scoring sites near input sites)

### Takeaway
Random or nearby hold-out inflates map accuracy when residuals are spatially autocorrelated. The ecology/geostatistics literature offers block, buffered, and nearest-neighbour-distance-matching CV. For this design, the clean move is to **report skill as a function of distance from each held-out station to the nearest input station**. Pre-register a buffered arm (inputs excluded within r km of each scoring site) alongside the "natural" arm, so that "a nearby station on the same network" is separated from "information about the city".

### Cited Findings
- Random CV is optimistic under spatial, temporal or hierarchical structure. Blocked CV (by space, group or time) gives more honest error for prediction to new places. — [K] Roberts et al. (2017), Ecography 40:913, https://doi.org/10.1111/ecog.02881
- Global biomass maps that looked accurate under random CV showed little or no skill under spatial CV. Optimistic validation hides poor extrapolation. — [K] Ploton et al. (2020), Nat Commun 11:4540, https://doi.org/10.1038/s41467-020-18321-y
- Area of applicability / dissimilarity index: predictions are trustworthy only where predictors resemble the training data. — [K] Meyer & Pebesma (2021), MEE 12:1620, https://doi.org/10.1111/2041-210X.13650 ; critique of global ML maps: Meyer & Pebesma (2022), Nat Commun 13:2208, https://doi.org/10.1038/s41467-022-29838-9
- Counterpoint: spatial CV is not automatically "right". If the target is map accuracy over a region, design-based probability-sample validation is preferred, and spatial CV can be pessimistic. — [K] Wadoux et al. (2021), Ecol Model 457:109692, https://doi.org/10.1016/j.ecolmodel.2021.109692
- Nearest-neighbour distance matching (NNDM, and kNNDM for large data) builds CV folds whose test-to-train distance distribution matches the prediction-to-train distribution. — [K] Milà et al. (2022), MEE 13:1304, https://doi.org/10.1111/2041-210X.13851 ; Linnenbrink et al. (2024), GMD 17:5897, https://doi.org/10.5194/gmd-17-5897-2024
- PM2.5-specific evidence: in a 1 km daily XGBoost model for the northeastern US, spatial CV withholding nearby sites gave RMSE 3.11 µg/m³ vs 2.10 µg/m³ for random 10-fold CV, which the authors called overfit. They also flag dense urban sub-networks as skewing evaluation. — [V, via search summary] Just et al. (2020), Atmos Environ, https://cris.bgu.ac.il/en/publications/advancing-methodologies-for-applying-machine-learning-and-evaluat/ (DOI [K]: https://doi.org/10.1016/j.atmosenv.2020.117649)
- Buffered leave-one-out CV (exclude all training sites within a radius of the test site) is used for global PM2.5 estimates. Skill is overestimated at small buffers because of autocorrelation. — [V, secondary: slide deck summarising Shen et al., ES&T Air 2024] https://haqast.org/wp-content/uploads/sites/91/2026/06/Randall_Martin_Slides.pdf
- Under spatial blocking, errors rise for every model, but model **ranking** was robust to the CV scheme in a 2025 PM2.5 comparison. — [V, via search summary] https://arxiv.org/pdf/2509.12051

### Inferences
- The estimand here is "skill at a held-out monitoring site in a city given k same-day stations". That is a **station-to-station interpolation** estimand, not a map-accuracy estimand. Say so explicitly (Wadoux's point), and do not claim the curve describes accuracy at arbitrary unmonitored locations.
- Recommended registered analyses:
  1. Primary arm as now (random split of stations).
  2. **Buffered arm:** inputs drawn only from stations > r km from every scoring station. Pick r from the empirical range of the PM2.5 daily-anomaly variogram across cities, computed on post-hoc data and fixed before confirmation.
  3. **Moderator:** a per-scoring-station distance to the nearest input station (log-distance) in a mixed model, reporting the gain at the median distance and how it decays.
  4. Report the gap between arms as the "nearby-station share" of the gain.
- Co-location and duplicated instruments (two monitors at one site, an LCS beside a reference monitor) should be merged before splitting. Otherwise k=1 can be a near-copy of the scoring site.
- Same-network dependence: if inputs and targets share an operator calibration, the gain partly reflects shared calibration bias. A sensitivity arm that scores only on a different network or instrument class, where available, addresses it.

### Gaps
- The Shen et al. 2024 ES&T Air primary paper was not fetched. Its buffer radius and magnitudes were seen only via slides.
- I found no study quantifying the PM2.5 daily-anomaly decorrelation distance across many cities. It needs to be computed from the project's own data.

## 3. Cluster and hierarchical inference across cities

### Takeaway
Use the city as the unit. The primary interval should be a **cluster (city) bootstrap of the split-averaged within-city effect**. Pre-register a **random-effects meta-analysis** of per-city effects (with their within-city SEs from the split/day variation) as the companion that yields τ², I² and, critically, a **95 % prediction interval** for a new city such as Kandy. Climate zone enters as a pre-specified moderator (meta-regression), not as post-hoc subgroups.

### Cited Findings
- Cluster-robust inference with few clusters: the wild cluster bootstrap-t performs well where the plain cluster bootstrap can over-reject. — [K] Cameron, Gelbach & Miller (2008), Rev Econ Stat 90:414, https://doi.org/10.1162/rest.90.3.414
- Resampling at the top level (clusters) is the appropriate bootstrap for two-level data when clusters are the independent units. — [K] Field & Welsh (2007), JRSS-B 69:369, https://doi.org/10.1111/j.1467-9868.2007.00593.x
- I² quantifies the proportion of variability due to heterogeneity rather than chance. — [K] Higgins & Thompson (2002), Stat Med 21:1539, https://doi.org/10.1002/sim.1186
- Random-effects summaries should be accompanied by a prediction interval for the effect in a new setting, since the mean effect can be significant while a new unit's effect may be null. — [K] Riley, Higgins & Deeks (2011), BMJ 342:d549, https://doi.org/10.1136/bmj.d549 ; IntHout et al. (2016), BMJ Open 6:e010247, https://doi.org/10.1136/bmjopen-2015-010247
- Use Hartung–Knapp–Sidik–Jonkman / REML rather than DerSimonian–Laird when heterogeneity is present, which gives better coverage. — [K] IntHout, Ioannidis & Borm (2014), BMC Med Res Methodol 14:25, https://doi.org/10.1186/1471-2288-14-25

### Inferences
- For a Kandy-relevant paper, the **prediction interval for a new city** is the more honest headline than the median. It answers "what will k stations buy in Kandy?" Pre-register it as a reported quantity.
- Climate/latitude moderator: the post-hoc tropical-vs-other contrast was undetectable (−0.22 [−0.45, +0.02] in the project's spatial curve). Register a single moderator test with its MDE, and state in advance that a null is "undetectable at MDE X", not "no difference".
- Mixed model alternative: error ~ k (factor) + (k | city), fitted on split-averaged city×k cells. Use it as a robustness check. It gives the same answer as the meta-analysis if specified consistently. Avoid fitting on raw station-days, which treats days as independent.
- Holm across the confirmatory family only. Per-city tests (e.g., "how many cities individually cross") are descriptive and are already known to be fragile (3/23 after Holm in F.124).

### Gaps
- Number of fresh cities available for confirmation was not checked here. Power (Q1) depends on it.

## 4. Pre-registration templates and practice for secondary/observational data

### Takeaway
Use the OSF "Preregistration Template for Secondary Data Analysis" (van den Akker et al. 2021). Its distinctive requirement is a declaration of **prior knowledge of and access to the data**. The project's strongest blinding argument is that the confirmation cities' station records have **not yet been retrieved** (data not yet accessed). Document that with retrieval logs and timestamps, and freeze code and city lists before the pull.

### Cited Findings
- The template exists because standard prereg guidance targets new data collection. Secondary analyses need it equally, since hypotheses "may be biased by their prior knowledge of the data". Testing showed it is feasible and limits researcher degrees of freedom. — [V] van den Akker et al. (2021), Meta-Psychology 5, https://doi.org/10.15626/MP.2020.2625 ; article page https://open.lnu.se/index.php/metapsychology/article/view/2625 ; OSF supplement https://doi.org/10.17605/OSF.IO/U68Y7
- A machine-readable version of the template is in the R package `preregr` (form "prereg2D_v1"). — [V] https://cran.r-universe.dev/preregr/doc/form_prereg2D_v1.html
- Recommendations for analysing pre-existing data sets: disclose prior exposure to the data, split data into exploratory/confirmatory parts, and use holdout or blinding strategies. — [K] Weston, Ritchie, Rohrer & Przybylski (2019), AMPPS 2:214, https://doi.org/10.1177/2515245919848684

### Inferences
- Map the project's known pitfalls to template fields:
  - like-for-like arms → "variables / operationalisation" (state for each arm which data it sees and when; gotcha #104);
  - paired within-city effects → "statistical model / effect estimate";
  - 21 splits × seeds → "data analysis / inference" (the estimand is the split-average);
  - buffered arm and distance moderator → "robustness checks";
  - Holm family and MDE → "inference criteria".
- Add a **data-exclusion and sufficiency rule** fixed in advance (minimum stations per city ≥ k_max + scoring set; minimum days; LCS calibration rule) so that city selection after the pull cannot be tuned.
- Registered Reports: Copernicus journals do not, to my knowledge, offer a Stage-1 RR article type. Lodging on OSF before retrieval is the practical substitute. **Unverified; see gaps.**

### Gaps
- Whether ACP, ERL, ES&T or npj Clean Air accept Registered Reports was not verified. I believe none of them lists RRs as an article type, but this was not checked against their pages.

## 5. Journal expectations

### Takeaway
ACP (or AMT) is the strongest fit for a methods-plus-atmospheric-information paper. Its open review and Research4Life waiver make it cheap for a Sri Lanka-based corresponding author **if** Sri Lanka is in R4L group A or B (likely B, so waived, but confirm). **Copernicus prohibits generative-AI text and interpretation**, which constrains how the AI reference draft may be used. The user rewriting every sentence is necessary, and AI drafting should not be presented as authorship. ES&T is a stretch on novelty/scope, and ERL is an option for a short, policy-framed letter (≤ 4000 words).

### Cited Findings
**Copernicus (ACP; same publisher for AMT, GMD)**
- ACP AI policy, verbatim: "Generative AI must not be used for text or interpretations, and authors need to ensure that the manuscript does not include any AI-generated hallucinated or unverifiable data." Assistive use (sentence structure, grammar, spelling) "does not need to be declared". Generative use beyond that (e.g., illustrations) must name the tool, purpose and extent, in the Methods or Acknowledgements, and be certified at registration. No date shown on the page. — [V] https://www.atmospheric-chemistry-and-physics.net/policies/ai_policy.html
- Same-style AI policy pages exist for other Copernicus journals (Biogeosciences, Ann. Geophys., Ocean Science). Editors may not upload manuscripts to AI tools. — [V, search] https://www.biogeosciences.net/policies/ai_policy.html
- ACP APC (from 1 Jan 2025, per paper): list price €1,800 full article, €900 for ACP Letters/comments. 10 % off for EGU members or institutional agreements. 50 % off for EED (European) countries. **Waived for corresponding authors at Research4Life group A or B institutions**, but only if all corresponding authors are R4L-affiliated. — [V] https://www.atmospheric-chemistry-and-physics.net/about/article_processing_charges.html
- Research4Life: group A institutions get free access, group B pay a small fee. A FAO AGORA page lists Sri Lanka in Group B. The official R4L list returned 403 and could not be read. — [V, partial] https://research4life.org/faq/group-a-and-group-b ; https://www.fao.org/agora/eligibility

**ACS (ES&T, ES&T Letters)**
- ACS AI policy: AI use allowed "transparently and ethically". Disclose text/image generation in Acknowledgments, with substantial use detailed in Methods. AI may not be an author. Editors may reject if use is too extensive (e.g., substantive commentary, literature reviews). AI-generated TOC graphics are not allowed. — [V] https://researcher-resources.acs.org/publish/aipolicy
- ES&T research article ≈ 7,000 words of main text and ES&T Letters ≈ 3,000 words. **These come only from third-party guides that conflict (one says 8,000; Letters 1,000–5,000).** The ACS official author page returned 403. An ACS editorial says Letters are about half the length of ES&T articles and that ~25 % of ES&T Letters submissions are rejected for exceeding length. — [V, secondary] https://manusights.com/blog/environmental-science-technology-formatting-requirements ; https://axial.acs.org/environmental-and-sustainable-chemistry/two-journals-sharing-one-name
- ES&T/ES&T Letters have issued calls for ML/AI papers that "deepen understanding of natural and engineered systems". No ES&T-specific ML reporting checklist was found. — [V, search] https://axial.acs.org/environmental-and-sustainable-chemistry/call-for-papers-data-science-for-advancing-environmental-science-engineering-and-technology

**IOP (Environmental Research Letters)**
- ERL Letters: "concise high impact original research, maximum 4000 words". APC up to USD 2,820 / EUR 2,430 / GBP 2,050, with a waiver policy (criteria not retrieved). — [V, secondary] https://publishingsupport.iopscience.iop.org/?p=3453 ; https://doaj.org/toc/1748-9326

**AGU (GeoHealth)**
- GeoHealth APC USD 2,730 (fully OA, no page charges) on AGU's fee page. DOAJ says "up to 3000 USD" with a waiver policy, so the figures conflict. — [V] https://www.agu.org/publications/authors/journals/publication-fees ; https://doaj.org/toc/2471-1403

**RSC (Environmental Science: Atmospheres)**
- Fully OA. The launch APC waiver ran only to mid-2023. The current journal page says APCs "may apply" with discounts/waivers and no APC under institutional agreements. Amount not retrieved. — [V] https://www.rsc.org/journals-books-databases/about-journals/environmental-science-atmospheres/

**Nature Portfolio (npj Clean Air)**
- The journal pages redirect to a login and could not be read. The sibling title npj Sustainable Mobility and Transport lists an APC of USD 2,490 / GBP 1,790 / EUR 2,090. npj Clean Air's own APC is **unverified**. — [V, sibling] https://www.nature.com/npjsustainmobil/apc

**What reviewers criticise in ML/data-fusion PM2.5 papers**
- Random-CV optimism and leakage via nearby monitors (see Q2; Just et al. 2020; Shen et al. 2024 via slides).
- Extrapolation beyond the training domain without an area-of-applicability statement (Meyer & Pebesma 2021/2022; Ploton 2020).
- Absolute performance claims under optimistic validation, even when model rankings are stable (arXiv 2509.12051, above).

### Inferences
- **The Copernicus AI rule matters for this project.** The workflow "Claude writes a labelled reference draft, user rewrites every sentence" must end with human-authored text and interpretations. Assistive grammar use need not be declared, but any generative use for figures or schematics must be. ACS is more permissive (allowed with disclosure) but editors may reject "extensive" use.
- Fit ranking for *this* paper (a methods/value-of-information result with a registered confirmation):
  1. **ACP**, as a research article. It fits atmospheric information-content questions, open discussion rewards the pre-registration, and the cost is likely nil under R4L.
  2. **AMT**, if framed as a measurement-network design/evaluation paper. Same AI policy and APC model, presumably; the AMT pages were not fetched.
  3. **ERL**, for a short 4,000-word policy-facing letter ("how many stations does a monitor-less city need").
  4. **ES&T / ES&T Letters**: high bar on broad environmental significance. Plausible only if framed around exposure/policy for monitor-less cities.
  5. **npj Clean Air / ES: Atmospheres / GeoHealth**: possible. GeoHealth needs a health-exposure framing the paper does not centre.
- **GMD** is a poor fit unless the paper is a model/code description, since GMD's identity is model-development papers with mandatory code availability. That is from knowledge and was not fetched.
- Reviewer-proofing checklist for this paper: buffered/distance-stratified skill, prediction interval for a new city, MDE for every null, uncertainty on every effect, a physical explanation of why same-day stations add information (synoptic day-to-day variance shared across the city), a clear estimand (station interpolation, not map accuracy), and public code and data with the frozen preregistration link.

### Gaps
- **Review times:** no verified per-journal turnaround data found. Do not quote any.
- Atmospheric Environment (Elsevier) article types, APC and AI policy: not retrieved.
- ACP/AMT data- and code-availability wording: not fetched this session (Copernicus requires a data availability section; verify on the ACP "data policy" page).
- ES&T official word limits and data policy: ACS page blocked (403). Treat the 7,000/3,000 figures as provisional.
- npj Clean Air APC and scope page: blocked. Environmental Science: Atmospheres APC amount: not found.
- Sri Lanka's current R4L group (A vs B) on the official list: not confirmed. Both groups qualify for the ACP waiver, so the outcome is likely the same, but confirm, and confirm that the University of Peradeniya is the corresponding-author affiliation.
- An authoritative, journal-issued reviewer checklist for ML in atmospheric science was not found. The criticism list is synthesised from methods papers, not editorials.
