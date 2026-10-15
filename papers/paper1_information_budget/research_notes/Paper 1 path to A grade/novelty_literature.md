# Prior literature and novelty gap: the marginal value of additional air-quality stations for daily city PM2.5 estimates from free data

Scope note: compiled 2026-10-15 from web searches and abstract or landing pages. Paywalled full texts (ScienceDirect, Science) could not be opened (HTTP 403), so some findings rest on abstracts and repository records. Every citation below was checked against a source page unless it is marked **[UNVERIFIED]**.

## Q1. Monitoring-network design, optimal placement, value of information, network rationalisation

### Takeaway
Classical network design optimises **where** to put monitors so that a spatial field (or a population-weighted exposure) is mapped well, using entropy, kriging variance, Bayesian or VoI criteria, or redundancy and correlation analysis. It works within one region or network, and it scores theoretical (model-based) uncertainty or within-network redundancy. It does not score held-out daily error of a free-data city estimate across many cities. Our question (how much does station k add to a city-level daily estimate that starts from free global data, across ~100 cities) is adjacent to this literature, not inside it.

### Cited Findings
- **Entropy-based Bayesian design (classic):** Zidek, Sun & Le (2000), "Designing and integrating composite networks for monitoring multivariate Gaussian pollution fields", *J. R. Stat. Soc. C* 49(1):63–79. Uses 31 stations in southern Ontario. A Bayesian multivariate-Gaussian framework gives predictive distributions at unmonitored sites, and the network is extended by maximising entropy. — [IDEAS/RePEc](https://ideas.repec.org/a/bla/jorssc/v49y2000i1p63-79.html). Earlier entropy redesign work: Guttorp, Le, Sampson & Zidek (1992). — [UBC Statistics](https://www.stat.ubc.ca/node/8576)
- **Network reduction by variance components:** Martuzevicius et al. (2005), "Evaluation and optimization of an urban PM2.5 monitoring network", *J. Environ. Monit.* 7:67–77, doi:10.1039/b409163a. Cincinnati, 13 sites, 3 years. Daily PM2.5 varied little between sites because secondary sulfate is regional. The network could be cut from 13 to 8 sites for a 9 % loss of relative precision and a 36 % cost saving. — [RSC](https://pubs.rsc.org/en/content/articlehtml/2005/em/b409163a)
  - This is the closest classic analogue to our "diminishing returns after 1–2 stations": a regional component dominates daily city PM2.5, so extra sites are redundant for the daily mean.
- **US regulatory practice:** 40 CFR 58.10(d) requires a network assessment every five years: is the network meeting its objectives, are new sites needed, can sites be shut down, how are susceptible populations covered. EPA's NetAssess tool (originally LADCO) finds redundancy from inter-site correlations, for example Virginia's 2015 assessment using 2011–2013 AQS correlations. — [EPA AMTIC guidance](https://epa.gov/amtic/ambient-air-monitoring-network-assessment-guidance-documents); [Virginia 2015 assessment](https://www.epa.gov/sites/default/files/2020-01/documents/vaassess2015.pdf)
- **Population-based density rules:** the EU requires at least one PM2.5 station per 250,000 inhabitants for annual means, with no criterion on capturing spatial variability. Cited in a Varese study, which found one station unrepresentative of intra-urban exposure. — [PMC6988503](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6988503/)
- **Value of information (VoI) placement, recent:** Choi & Hummel (2026), "Optimal sensor placement in low-cost PM2.5 sensor networks using value of information and multimodal data fusion", *Environ. Res. Lett.* 21(1):014004, doi:10.1088/1748-9326/ae2b89. Texas Coastal Bend. A stochastic advection–diffusion model with a Kalman smoother fuses regulatory monitors and **simulated** LCS. VoI is the loss reduction for AQI-category errors, sites are chosen greedily, and accuracy is a **theoretical** inverse RMSE. Going from 10 to 40 sensors raises relative accuracy only ~100 → ~104 (a flat marginal gain), and weighting schemes differ by <1.5–2 %. — [IOP](https://iopscience.iop.org/article/10.1088/1748-9326/ae2b89)
- **Data-driven / equity placement:** Kelp et al. (2023), "Data-Driven Placement of PM2.5 Air Quality Sensors in the United States: An Approach to Target Urban Environmental Injustice", *GeoHealth* 7(9):e2023GH000834, doi:10.1029/2023GH000834. Cost-constrained multiresolution dynamic mode decomposition in 4 US cities, 150–250 sensors per city. — [PMC10499371](https://pmc.ncbi.nlm.nih.gov/articles/PMC10499371/). Precursor: Kelp et al. (2022) *ERL*, doi:10.1088/1748-9326/ac548f (CONUS, 53 % of optimal sites west of the 100th meridian vs 32 % in the EPA network). — [arXiv 2201.01041](https://arxiv.org/abs/2201.01041)
- **Bayesian design for bivariate (NO2 + PM2.5) prediction uncertainty:** Queensland network. — [arXiv 2001.08308](https://arxiv.org/pdf/2001.08308)
- **Satellite-informed multi-objective placement (NSGA-II):** *Environ. Sci. Pollut. Res.* (2024). — [Springer](https://link.springer.com/article/10.1007/s11356-024-35568-w)
- **Spatial representativeness of station networks, China:** in the Yangtze River Delta (213 stations), city population-weighted PM2.5 from station representativeness areas exceeds the satellite full-coverage value, and the gap shrinks as coverage rises. A national design study stopped at 40 added stations because the marginal coverage gain fell to 0.072 %. — [Bai et al. 2022 PDF](https://weijing-rs.github.io/publications/Bai_et_al-AQAH-2022.pdf); [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S1674987122000238)

### Inferences
- In network design the target is almost always a **within-region field or exposure surface** and the metric is **model-internal** (entropy, kriging/posterior variance, theoretical RMSE, redundancy correlation). Our design scores **held-out-station daily error** of a **city-level** estimate, paired within city, across ~100 cities. That is an empirical, cross-city, out-of-sample VoI curve. I found no network-design paper that does this.
- Reviewers will still say "diminishing returns of additional monitors for a regional pollutant are known" (Martuzevicius 2005; NetAssess redundancy). Cite them and present our contribution as quantifying the curve **from a free-data starting point and across many cities**, not as discovering the shape.

### Gaps
- Classic geostatistical design papers I know of but did not verify this pass: Diggle & Lophaven (2006, *Scand. J. Stat.*, Bayesian geostatistical design); Kanaroglou et al. (2005, *Atmos. Environ.*, location-allocation for intra-urban networks); Müller (2007, book). **[UNVERIFIED]**. Check DOIs before citing.
- I found no source describing a "removal bias" metric in NetAssess under that name.

## Q2. Satellite/model–monitor data fusion for daily PM2.5, and studies that varied the number of monitors

### Takeaway
The major fusion products (downscaler, DIMAQ, van Donkelaar/Hammer, Di et al. ensemble, GHAP/Wei) all **use** monitors, but very few report a **learning curve in the number of monitors**. Two studies come close. Geng et al. (2018) degrade monitor count and sampling frequency in a data-rich US region. Kawano et al. (2025) show held-out R² rising nonlinearly with monitor count across India. Both are **single-region, spatial-field** studies. Neither scores a city-level daily estimate, separates **recalibration** from **same-day reading**, or pairs within cities across a multi-country panel.

### Cited Findings
- **Geng, Murray, Chang & Liu (2018)**, "The sensitivity of satellite-based PM2.5 estimates to its inputs: Implications to model development in data-poor regions", *Environ. Int.* 121:550–560 (DOI not confirmed on any page I could open; see Gaps). Bayesian ensemble over the SE US, four sets of sensitivity tests (sampling frequency, number of monitors, CMAQ accuracy, predictor sets). Full model 10-fold CV R² 0.82. Going from 1-in-3-day to 1-in-9-day sampling drops R² to 0.58 and loses daily variation. **Half the stations (30) still give R² 0.79.** With 20 monitors, adding 100 % random CMAQ error cuts R² from 0.71 to 0.55. Per a secondary summary, below ~15 monitors the full model failed to converge, while simpler models ran with 5. — [DOAJ record](https://doaj.org/article/49d999f782ef4d7c81b8b68cb576fbdd); [Emory group blog](https://scholarblogs.emory.edu/remote-sensing-group/2018/10)
  - **Closest prior "remove monitors" ablation.** Differences from ours: one region, random-fold CV (not held-out stations), a CTM-based model, no pairing within city.
- **Kawano, Kelp, Qiu, Singh, Chaturvedi, Dahiya, Azevedo & Burke (2025)**, "Improved daily PM2.5 estimates in India reveal inequalities in recent enhancement of air quality", *Sci. Adv.* 11(4):eadq1071, doi:10.1126/sciadv.adq1071. Two-stage ML, 10 km daily, 2005–2023, evaluated on **entirely held-out monitors**. Held-out R² rises nonlinearly from **0.29 with 5 monitors to 0.68 with 300** (per a search summary of the paper; full text was 403). Their EGU24-14441 abstract: random, incrementally larger training sets, within-R² **~0.24 at 25 monitors → ~0.54 at 300**, a "polynomial rate". The authors suggest adding monitor locations in India. — [UCAR record](https://impacts.ucar.edu/en/publications/improved-daily-pmsub25subestimates-in-india-reveal-inequalities-i/); [EGU24-14441](https://meetingorganizer.copernicus.org/EGU24/EGU24-14441.html)
  - **The single closest published learning curve.** Differences from ours: one country, a **national** count of training monitors for a gridded field (not "stations in the target city"), no separation of recalibration from same-day use, not pre-registered.
- **Berrocal, Gelfand & Holland (2010)**, "A spatio-temporal downscaler for output from numerical models", *JABES* 15(2):176–197, doi:10.1007/s13253-009-0004-z. Calibrates CMAQ to monitors with spatially varying coefficients. The basis of the EPA FAQSD fused surfaces. — [Springer](https://link.springer.com/doi/10.1007/s13253-009-0004-z); [PMC2990198](https://pmc.ncbi.nlm.nih.gov/articles/PMC2990198)
- **Shaddick et al. (2018)**, DIMAQ, *J. R. Stat. Soc. C* 67(1):231–253, doi:10.1111/rssc.12227. Bayesian hierarchical global calibration of satellite/CTM estimates to monitors (WHO/GBD). — [Cardiff ORCA](https://orca.cardiff.ac.uk/170776)
- **Hammer et al. (2020)**, "Global estimates and long-term trends of fine particulate matter concentrations (1998–2018)", *ES&T* 54(13):7879–7890, doi:10.1021/acs.est.0c01764. Satellite AOD + GEOS-Chem + ground calibration (GWR). — [EPA HERO](https://hero.epa.gov/hero/index.cfm/reference/details/reference_id/7273282)
- **van Donkelaar et al. (2021)**, "Monthly global estimates of fine particulate matter and their uncertainty", *ES&T* 55(22):15287–15300, doi:10.1021/acs.est.1c05309. Notes that monitors are concentrated in cleaner regions, leaving large gaps in the Global South. — [PubMed 34724610](https://pubmed.ncbi.nlm.nih.gov/34724610/)
- **Di et al. (2019)**, "An ensemble-based model of PM2.5 concentration across the contiguous United States with high spatiotemporal resolution", *Environ. Int.* 130:104909, doi:10.1016/j.envint.2019.104909. NN + RF + GBM blended by a GAM. 10-fold CV R² 0.86 daily, 1 km. — [PMC7063579](https://pmc.ncbi.nlm.nih.gov/articles/PMC7063579)
- **Wei et al. (2023)**, "First close insight into global daily gapless 1 km PM2.5 pollution, variability, and health impact", *Nat. Commun.* 14:8349, doi:10.1038/s41467-023-43862-3 (GHAP / GlobalHighPM2.5). — [DOAJ](https://doaj.org/article/7f21edf263024ad7b589a02352c6906f)
- **CAMS + station ML bias correction (regional, not global):** S-MESH (Europe) stacks XGBoost on the CAMS ensemble and satellite data, MAE 3.54 vs 4.18 µg/m³ for raw CAMS. The ECMWF Code4Earth AQ-BiasCorrection used OpenAQ and improved PM2.5 bias at 80/102 stations (78 %). A 2026 arXiv preprint does station-guided CAMS downscaling with OpenAQ. — [EGU22-1255](https://meetingorganizer.copernicus.org/EGU22/EGU22-1255.html); [GitHub esowc/aq-biascorrection](https://github.com/esowc/aq-biascorrection); [arXiv 2607.05292](https://arxiv.org/pdf/2607.05292)
- **Sampling design of the validation matters:** stratified vs block-bootstrap splits changed test R² 0.82 vs 0.72 in a US deep-learning ensemble. — [Li et al., NASA NTRS](https://ntrs.nasa.gov/api/citations/20205008643/downloads/Accepted%20Manuscript%20-%20Li%20(Oman)%20-%20Ensemble-Based%20Deep%20Learning%20for%20Estimating%20PM2.5%20-%20ENVI_2020.pdf)

### Inferences
- The global fusion products are the **"free data" baseline** our Bud0 resembles, but they are calibrated with the same monitors that later score them, and none reports what a city's own k-th station adds.
- Geng 2018's headline (sampling frequency matters more than monitor count) is **conceptually aligned** with ours: what matters is daily same-day information, not only calibration. Cite it as anticipating the idea. Our quantitative "same-day reading (−42…−61 %) vs calibration-only (~−9…−11 %)" decomposition appears new.
- Kawano 2025 will be the reviewer's first "this is known" citation for diminishing returns. Our differentiators: (i) a city-level target, (ii) per-city station counts (k = 1..8), (iii) recalibration vs same-day use separated, (iv) multi-country panel with pairing and a cluster bootstrap, (v) pre-registered confirmation on fresh cities.

### Gaps
- DOI for Geng et al. 2018 is not confirmed (likely 10.1016/j.envint.2018.09.051 **[UNVERIFIED]**; check before citing).
- I could not open the Kawano 2025 full text, so the 5→300 monitor numbers rest on a search-tool summary plus the EGU24 abstract (which gives 25→300). Verify the exact figure in the paper's supplement.
- I found no other paper that subsamples monitors within each city and reports a per-city curve.

## Q3. Low-cost sensor (LCS) + satellite fusion, and what LCS networks add in data-scarce/LMIC cities

### Takeaway
LCS–satellite fusion studies show that local ground data (even low-cost) is necessary for AOD-to-PM2.5 conversion, and that conversion factors do not transfer between cities or seasons. They are single-city or few-city case studies. They do not report a curve of error against number of sensors across a panel of cities.

### Cited Findings
- **Malings et al. (2020)**, "Application of low-cost fine particulate mass monitors to convert satellite aerosol optical depth to surface concentrations in North America and Africa", *AMT* 13:3873–3892, doi:10.5194/amt-13-3873-2020. Pittsburgh plus sub-Saharan Africa. Combining local LCS with satellite AOD improves accuracy ~40 % over LCS alone in Rwanda (median CvMAE ~0.5 → 0.3). A Kigali-derived AOD conversion factor did **not** generalise across SSA and varied by season, so the authors argue for continued **local** ground monitoring. — [AMT](https://amt.copernicus.org/articles/13/3873/2020/)
- **Bi, Wildani, Chang & Liu (2020)**, "Incorporating low-cost sensor measurements into high-resolution PM2.5 modeling at a large spatial scale", *ES&T* 54(4):2152–2162, doi:10.1021/acs.est.9b06046. Random forest with AQS plus down-weighted PurpleAir. CV R² 0.86, spatial CV R² 0.81, RMSE 5.40. Beats AQS-only. — [Emory group summary](https://scholarblogs.emory.edu/remote-sensing-group/?p=462). Companion: Bi et al. (2020) *Environ. Res.*, doi:10.1016/j.envres.2019.108810 (Imperial County).
- **Chua et al. (2025)**, "East African City Centers Show Lower PM2.5 Levels than Their Suburbs", *ES&T Lett.* 12(9):1169–1176, doi:10.1021/acs.estlett.5c00451. LCS + satellite, 1 km daily maps for 2019–2023 in Kampala, Nairobi and Dar es Salaam (AirQo co-author Sserunjogi). — [PMC12424180](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12424180/)
- **Attey-Yeboah et al. (2025)**, "Utility of low-cost sensor measurement for predicting ambient PM2.5 concentrations: evidence from a monitoring network in Accra, Ghana", *Environ. Sci.: Atmos.* 5(4), doi:10.1039/d4ea00140k. LCS vs MODIS MAIAC AOD gives modest R² 0.18–0.27; meteorology helps; dry season beats wet season. — [RSC](https://pubs.rsc.org/en/Content/ArticleLanding/2025/EA/D4EA00140K)
- **Raheja et al. (2023, ES&T)**, Accra LCS intercomparison: LCS strongly correlated with reference but biased high. Cited via the Attey-Yeboah page; full citation not verified here. — [RSC page context](https://pubs.rsc.org/en/content/articlehtml/2025/ea/d4ea00140k)
- **Kampala ML study (2025)**, satellite AOD + LCS + reference at two collocation sites, *Int. J. Environ. Sci. Technol.* — [Springer](https://link.springer.com/article/10.1007/s13762-025-06674-0)
- **EPA/NOAA AirFuse:** fuses ~1,000 AirNow monitors/h + ~9,000 PurpleAir/h + satellite with distance-based weights. AirNow monitors alone cover <30 % of 3,224 US counties. — [EPA Henderson presentation](https://gaftp.epa.gov/aqmg/bhenders/presentations/OTHER/Henderson_AirFuse_202510_v1.pdf)
- **LCS calibration transfer:** inter-city calibration models (trained in one city, tested in another) reduced nRMSE by 30%. Regional + local decomposition was proposed for places with little regulatory monitoring. — [ScienceDirect S0021850224000028](https://www.sciencedirect.com/science/article/pii/S0021850224000028); Indian multi-city: location-specific calibration beats transferred models — [ACS Earth Space Chem.](https://pubs.acs.org/doi/10.1021/acsearthspacechem.2c00257)

### Inferences
- These papers support our premise (local information is necessary, and satellite conversion does not transfer). None measures the **marginal** contribution of the 1st, 2nd … k-th station to a daily city estimate across cities.
- Malings 2020's "local data + satellite beats local alone" is the **reverse** ablation of ours (we ask what local data adds to satellite + reanalysis). Cite it as complementary.
- Our observations are mostly reference / OpenAQ-mixed stations, not LCS. Reviewers may ask whether the curve holds for LCS. This is an obvious limitation to state.

### Gaps
- I did not verify Considine et al. (PurpleAir correction / wildfire) or the Lu et al. Southern California LCS work. Searches did not surface them reliably.
- Okure et al. 2022 (AirQo Uganda, *ES&T*) was not verified this pass **[UNVERIFIED]**.

## Q4. Monitor-less cities, the global monitoring gap, and multi-city estimates

### Takeaway
The monitoring-gap literature establishes the need (most countries and most of the urban Global South lack monitors, and satellite/model estimates carry large local biases), and it argues for hybrid networks. It is mostly a perspective/inventory literature. It does not quantify how much each added station buys for a city's daily estimate. That is exactly the decision quantity our paper supplies.

### Cited Findings
- **Martin, Brauer, van Donkelaar, Shaddick, Narain & Dey (2019)**, "No one knows which city has the highest concentration of fine particulate matter", *Atmos. Environ.: X* 3:100040. Only 24 of 234 countries have >3 monitors per million inhabitants; 141 countries have no regular PM2.5 monitoring; the average person lives ~220 km from the nearest monitor; satellite/CTM/statistical estimates can have **local biases >50 µg/m³**. The paper calls for a harmonised network of regulatory monitors, LCS, satellites and research instruments with models. — [Cardiff ORCA](https://orca.cardiff.ac.uk/170763); [Stafforini summary](https://stafforini.com/works/martin-2019-no-one-knows/) (DOI 10.1016/j.aeaoa.2019.100040 **[UNVERIFIED]** on these pages)
- **Pinder, Klopp, Kleiman, Hagler, Awe & Terry (2019)**, "Opportunities and challenges for filling the air quality data gap in low- and middle-income countries", *Atmos. Environ.* 215:116794, doi:10.1016/j.atmosenv.2019.06.032. Urban Africa averages **one reference PM2.5 monitor per 4.5 million residents**; the paper grew out of a 2017 World Bank–EPA meeting. — [PMC7887702](https://pmc.ncbi.nlm.nih.gov/articles/PMC7887702)
- **OpenAQ (2020)**, "Open Air Quality Data: The Global State of Play". 109 of 212 governments (51 %) produce no air-quality data for any major pollutant. The 13 most populous countries with no national long-term monitoring hold ~1 billion people. OpenAQ (2022) "Global Landscape": 36 % of countries do not monitor at all. — [urbanemissions PDF](https://urbanemissions.info/wp-content/uploads/docs/2020-07-OpenData_StateofPlay.pdf); [airqualitynews](https://airqualitynews.com/health/only-one-third-of-governments-provide-transparent-air-quality-data/)
- **World Bank** review of satellite PM2.5 for LMIC cities: error **21–85 %** depending on the AOD-to-PM2.5 model; concludes satellites cannot replace properly operated ground networks. — [World Bank Open Knowledge](https://openknowledge.worldbank.org/entities/publication/edf05928-104a-5311-98c8-7fd1f5b11be7/full)
- **AQLI 2025:** half of all countries still lack government-operated monitoring. — [EPIC report](https://epic.uchicago.in/wp-content/uploads/2025/08/Report-English-India-View.pdf)
- **"Monitoring gap associated with economic/political institutions"** in LMIC cities (2025/26, PMC). — [PMC12798989](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12798989/)
- **Satellite grids vs ALA grades for unmonitored US counties:** 63 counties would flip to "failing" — [PMC13339721](https://pmc.ncbi.nlm.nih.gov/articles/PMC13339721/)
- **Global ML from OpenAQ with prediction intervals** (arXiv 2402.10248, 2024) — [arXiv](https://arxiv.org/html/2402.10248v1). **OpenAQ reconstruction (SES-IDW + LSTM)**, *ERL* 2022 — [IOP](https://iopscience.iop.org/article/10.1088/1748-9326/ac52c9)

### Inferences
- Martin 2019 and Pinder 2019 frame the "**what should a monitor-less city buy?**" question but do not answer it quantitatively. Our k-station curve is a direct, evidence-based answer, and that is the strongest positioning hook.
- The hybrid-network recommendation in Martin 2019 (monitors + LCS + satellite + models) is the policy context our "declared information budget" operationalises.

### Gaps
- No peer-reviewed Hasenkopf/OpenAQ journal paper was found. The OpenAQ reports are grey literature.
- The WHO ambient air quality database and GBD exposure documentation were not checked this pass.

## Q5. Pre-registration / confirmatory designs in atmospheric and environmental science

### Takeaway
I found **no** pre-registered or registered-report study in atmospheric science or air-quality modelling, and no meta-research measuring adoption in the geosciences. The available evidence is that uptake is low in ecology/conservation and perceived as uncommon in the geosciences. A pre-registered, confirmatory test on 72 fresh cities is therefore a genuine methodological distinctive, though "absence of evidence" should be worded carefully.

### Cited Findings
- Ecology/conservation shows "little uptake" of preregistration, attributed to templates built around NHST rather than model-based work; "Adaptive Preregistration" is proposed for modelling studies. — Gould et al. (2026), *Methods Ecol. Evol.*, doi:10.1111/2041-210x.70311 — [Wiley](https://besjournals.onlinelibrary.wiley.com/doi/10.1111/2041-210x.70311?af=R)
- A 2021 University of Twente open-science event describes preregistration and registered reports as "still uncommon" in geoscience (a perception, not a measured rate). — [UTwente](https://www.utwente.nl/en/mesaplus/events/2021/2/971676/open-science-kitchen)
- A 2020 community discussion notes that preregistration templates target social science; OSF's David Mellor offered an Earth-science registry option if there was demand. — [Loomio thread](https://www.loomio.com/d/0btNQUia/pre-registration-earth-science)
- The only preregistered "air pollution" study surfaced is behavioural economics (Lohmann et al. 2023, Beijing lab-in-the-field), not atmospheric modelling. — search result summary; not independently verified.
- Across fields, preregistered studies report fewer significant results and smaller effects. — [PMC8548785](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8548785/)

### Inferences
- "To our knowledge, the first pre-registered confirmatory test of a value-of-information claim in air-quality estimation" is defensible **if** worded as "to our knowledge" and backed by a documented search (OSF Registries query, journal search).

### Gaps
- No bibliometric count of registered reports in ACP/AMT/ES&T/ERL exists in what I found. A direct OSF Registries search (e.g., "PM2.5", "air quality") is recommended before the claim goes in print.

## Q6. 2024–2026 papers very close to ours, including EGU26-9786

### Takeaway
EGU26-9786 is a **health-impact** study that builds a Sri Lanka 1 km daily PM2.5 dataset with a hybrid model. It is not a value-of-information or station-count study, so it overlaps our Kandy application (Paper B), not Paper 1's design. The closest 2024–2026 competitor on the station-count axis is Kawano et al. 2025 (India). Choi & Hummel 2026 is the closest on the VoI framing. I found no multi-city "marginal value of each station" study.

### Cited Findings
- **EGU26-9786: Aunan, Amarakoon, Jayawardena, Diunugala, Sandvik, Sandve, Fossen & Chowdhury (2026)**, "Assessing the health risk of air pollution exposure in Sri Lanka", EGU General Assembly 2026 (poster, 5 May 2026), doi:10.5194/egusphere-egu26-9786. Affiliations: CICERO; HISP Sri Lanka; Ministry of Health; DHIS2/Univ. Oslo. Builds "the first high-resolution (1×1 km, daily) PM2.5 dataset for Sri Lanka" from in-situ, satellite and reanalysis data with a **hybrid model** (number of stations and validation **not stated** in the abstract). Then runs a DLNM on eIMMR acute-respiratory admissions for 2020–2023 (lags to 50 days): **+16.6 % (10–22 %) per 10 µg/m³**, strongest at lag 0, stronger on low-precipitation days (RR ≈ 1.40), children <15 most affected. — [EGU meeting organizer](https://meetingorganizer.copernicus.org/EGU26/EGU26-9786.html)
- **Kawano et al. 2025** (see Q2): nonlinear monitor-count learning curve for India, held-out monitors.
- **Choi & Hummel 2026** (see Q1): VoI-based greedy placement, theoretical accuracy flat at 10–40 sensors.
- **Chua et al. 2025** (see Q3): East African LCS + satellite daily 1 km maps.
- **Related Sri Lanka context:** a University of Moratuwa study (2025) used GHAP for Sri Lankan seasonal and spatial patterns, 2017–2022. — [UoM repository](https://dl.lib.uom.lk/items/35bd024a-c7a2-4864-8154-380626bf51c2/full)

### Inferences
- Paper 1 should cite EGU26-9786 only as an example of a national fused product built where monitors are scarce, since its accuracy depends on exactly the station information our curve prices. Positioning against it belongs mainly in the Kandy paper.
- No 2024–2026 paper found combines (a) many cities and countries, (b) a per-city station count curve, (c) recalibration vs same-day use, (d) held-out stations with pairing and a cluster bootstrap, and (e) pre-registered confirmation.

### Gaps
- Searches of arXiv/ESSOAr for "marginal value" / "value of information" + "OpenAQ" + "cities" returned nothing on point. I cannot rule out a 2026 preprint not yet indexed.

## Novelty verdict

### Clearly new (no prior found)
1. **A multi-city, per-city station-count curve for daily city PM2.5 starting from free global data** (k = 1, 2, 3, 5, 8: −42/−53/−56/−58/−61 %), paired within city and bootstrapped over ~86 cities. Prior curves are single-region gridded-field curves (Geng 2018 SE US; Kawano 2025 India) or theoretical (Choi & Hummel 2026).
2. **Decomposing what a station is worth into recalibration (~−9 to −11 %) vs same-day reading (~−42 to −61 %).** Geng 2018's finding that sampling frequency outweighs monitor count anticipates the idea qualitatively, but no paper quantifies the split.
3. **Pre-registered confirmatory replication on 72 fresh cities**, plus a "declared information budget" enforced in code. No pre-registered atmospheric-estimation study was found.
4. **Within-city spatial skill from open data (learned patterns, 7 model families, EO foundation embeddings) not beating a built-up land-cover layer**, framed as a measured ceiling. This is a null result with no direct precedent found, though it is adjacent to LUR transferability work.

### Partially anticipated (cite and differentiate)
- **Diminishing returns in monitor count:** Martuzevicius et al. 2005 (13→8 sites, −9 % precision); Geng et al. 2018 (half the monitors → R² 0.82 → 0.79); Kawano et al. 2025 (nonlinear curve with held-out monitors); Choi & Hummel 2026 (flat theoretical gain).
- **Local data is necessary because satellite conversion does not transfer:** Malings et al. 2020; World Bank LMIC review (21–85 % error); Martin et al. 2019 (local biases >50 µg/m³).
- **Hybrid networks for monitor-less cities:** Martin et al. 2019; Pinder et al. 2019.

### Reviewers will say "known"
- That a regional component dominates daily PM2.5, so one or two stations capture most of the daily city signal (network redundancy; Martuzevicius 2005; NetAssess correlation analyses).
- That fusing ground monitors with satellite/reanalysis beats either alone (Di 2019, Hammer 2020, van Donkelaar 2021, Wei 2023, Bi 2020, Malings 2020).
- That validation design (held-out stations vs random CV) changes the numbers (Kawano 2025; Li et al. 2020).
- Mitigation: present the shape as expected, and the **quantification across a large international panel, the recalibration/same-day split and the pre-registered confirmation** as the contribution.

### Must-cite list (verified unless marked)
1. Martin RV, Brauer M, van Donkelaar A, Shaddick G, Narain U, Dey S (2019). No one knows which city has the highest concentration of fine particulate matter. *Atmos. Environ.: X* 3:100040. doi:10.1016/j.aeaoa.2019.100040 **[DOI UNVERIFIED; bibliographic details verified]**
2. Pinder RW, Klopp JM, Kleiman G, Hagler GSW, Awe Y, Terry S (2019). Opportunities and challenges for filling the air quality data gap in low- and middle-income countries. *Atmos. Environ.* 215:116794. doi:10.1016/j.atmosenv.2019.06.032
3. Geng G, Murray NL, Chang HH, Liu Y (2018). The sensitivity of satellite-based PM2.5 estimates to its inputs: Implications to model development in data-poor regions. *Environ. Int.* 121:550–560. doi:10.1016/j.envint.2018.09.051 **[DOI UNVERIFIED]**
4. Kawano A, Kelp M, Qiu M, Singh K, Chaturvedi E, Dahiya S, Azevedo I, Burke M (2025). Improved daily PM2.5 estimates in India reveal inequalities in recent enhancement of air quality. *Sci. Adv.* 11(4):eadq1071. doi:10.1126/sciadv.adq1071
5. Choi B, Hummel MA (2026). Optimal sensor placement in low-cost PM2.5 sensor networks using value of information and multimodal data fusion. *Environ. Res. Lett.* 21(1):014004. doi:10.1088/1748-9326/ae2b89
6. Zidek JV, Sun W, Le ND (2000). Designing and integrating composite networks for monitoring multivariate Gaussian pollution fields. *J. R. Stat. Soc. C* 49(1):63–79. doi:10.1111/1467-9876.00179 **[DOI UNVERIFIED; volume/pages verified]**
7. Martuzevicius D, Luo J, Reponen T, Shukla R, Kelley AL, St. Clair H, Grinshpun SA (2005). Evaluation and optimization of an urban PM2.5 monitoring network. *J. Environ. Monit.* 7:67–77. doi:10.1039/b409163a
8. Kelp MM, Fargiano TC, Lin S, Liu T, Turner JR, Kutz JN, Mickley LJ (2023). Data-driven placement of PM2.5 air quality sensors in the United States: an approach to target urban environmental injustice. *GeoHealth* 7(9):e2023GH000834. doi:10.1029/2023GH000834
9. Berrocal VJ, Gelfand AE, Holland DM (2010). A spatio-temporal downscaler for output from numerical models. *JABES* 15(2):176–197. doi:10.1007/s13253-009-0004-z
10. Shaddick G, et al. (2018). Data integration model for air quality: a hierarchical approach to the global estimation of exposures to ambient air pollution. *J. R. Stat. Soc. C* 67(1):231–253. doi:10.1111/rssc.12227
11. van Donkelaar A, et al. (2021). Monthly global estimates of fine particulate matter and their uncertainty. *ES&T* 55(22):15287–15300. doi:10.1021/acs.est.1c05309
12. Hammer MS, van Donkelaar A, Li C, et al. (2020). Global estimates and long-term trends of fine particulate matter concentrations (1998–2018). *ES&T* 54(13):7879–7890. doi:10.1021/acs.est.0c01764
13. Wei J, Li Z, Lyapustin A, Wang J, Dubovik O, Schwartz J, Sun L, Li C, Liu S, Zhu T (2023). First close insight into global daily gapless 1 km PM2.5 pollution, variability, and health impact. *Nat. Commun.* 14:8349. doi:10.1038/s41467-023-43862-3
14. Di Q, et al. (2019). An ensemble-based model of PM2.5 concentration across the contiguous United States with high spatiotemporal resolution. *Environ. Int.* 130:104909. doi:10.1016/j.envint.2019.104909
15. Malings C, Westervelt DM, Hauryliuk A, Presto AA, Grieshop A, Bittner A, Beekmann M, Subramanian R (2020). Application of low-cost fine particulate mass monitors to convert satellite aerosol optical depth to surface concentrations in North America and Africa. *AMT* 13:3873–3892. doi:10.5194/amt-13-3873-2020
16. Bi J, Wildani A, Chang HH, Liu Y (2020). Incorporating low-cost sensor measurements into high-resolution PM2.5 modeling at a large spatial scale. *ES&T* 54(4):2152–2162. doi:10.1021/acs.est.9b06046
17. Aunan K, Amarakoon PM, Jayawardena R, Diunugala A, Sandvik B, Sandve GKF, Fossen EIF, Chowdhury S (2026). Assessing the health risk of air pollution exposure in Sri Lanka. EGU General Assembly 2026, EGU26-9786. doi:10.5194/egusphere-egu26-9786
18. (Optional, LMIC case) Chua SDX, et al. (2025). East African city centers show lower PM2.5 levels than their suburbs. *ES&T Lett.* 12(9):1169–1176. doi:10.1021/acs.estlett.5c00451
