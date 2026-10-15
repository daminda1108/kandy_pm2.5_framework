# Cost per unit of accuracy gained: monitoring costs and decision frameworks for monitor-less cities (LMIC / South Asia)

Research notes, 2026-10-15. Web research only (about 17 tool calls). Every figure carries its source, year and currency. **Q** marks a quoted price or budget figure. **E** marks an estimate made by a source or by me. Currency conversions marked "my conversion" use approximate annual-average exchange rates that I assumed and did not look up: INR/USD ≈ 43.5 (2008), ≈ 74 (2021), ≈ 87 (2026). Check them before printing.

Context from our study: median daily city-level error falls by about 42 / 53 / 58 / 61 % with 1 / 2 / 5 / 8 stations read on the same day, and by only about 11 % when the stations are used just to recalibrate.

---

## 1. Capital and operating costs of the monitoring options

### Takeaway
Two cost classes differ by two to three orders of magnitude. A reference-grade PM2.5 analyser costs about USD 15–60k to buy and more than USD 15k a year to run. A full regulatory station in India costs about Rs 1 crore (≈ USD 135k, 2021) in capital, or about Rs 3.5 crore (≈ USD 400k, 2026) with a warranty and 5 years of O&M. Low-cost PM sensors cost about USD 150–300 per unit, plus a calibration and maintenance burden that is small per unit but rarely costed. I found no published total-cost-of-ownership figure per station-year for an LMIC network.

### Cited Findings
**Reference / FEM instruments (single analyser)**
- **E** Regulatory FRM/FEM monitor purchase: USD 15,000–40,000 per unit, attributed to the EPA Air Sensor Guidebook. Reference PM analysers (BAM, TEOM): USD 25,000–60,000+ per unit (no source given). FRM/FEM annual O&M: "more than $15,000 per year per unit", attributed to an EPA NEPIS document. This is a vendor blog (Clarity, updated 2026-10-11), so these are secondary figures. — [Clarity pricing guide](https://www.clarity.io/blog/cost-of-air-quality-monitoring-a-pricing-guide-for-cities-agencies)
- I could not find a sourced current list price for the Met One BAM-1020, Thermo TEOM or Palas Fidas. Distributor pages show placeholders ($0.00) or require a quote. The only Met One dollar figure found is a ~USD 2,800 *upgrade* price for older units, from a 2006 presentation. — [cleanair.com BAM-1020 listing](https://www.cleanair.com/product/met-one-bam-1020/); [Met One BAM-1020 brochure](https://metone.com/wp-content/uploads/pdfs/bam-1020.pdf)
- **Q** (journalistic, 2022): Kampala's older monitors were "mostly imported from the United States at about $30,000 a piece", "required expensive maintenance" and "broke down frequently" (city officials, via Reuters / WEF). — [WEF / Reuters 2022](https://www.weforum.org/stories/2022/06/ugandan-researchers-low-cost-sensors-air-pollution/)
- **E** AirQo (Okure, 2023 slides): LCS USD 100–2,500 vs about USD 30,000 for a single-pollutant reference analyser. — [Okure, HEI slides](https://www.healtheffects.org/sites/default/files/5._deo_okure_airqo.pdf)

**Full regulatory station (shelter, power, data, QA)**
- **E** European multi-pollutant reference station in a purpose-built enclosure: EUR 70k–125k; "global estimates suggest costs up to USD 180 thousands"; LCS investment from EUR 25 to EUR 10k. This comes from a search snippet of a NILU / sciforum paper whose full text returned HTTP 403, so the year and exact source are unverified. — [sciforum manuscript](https://sciforum.net/paper/download/12814/manuscript); [NILU](https://nilu.com/publication/1898438/)
- **E** A reference-grade station costs "USD $100,000 to $200,000", and "this price tag does not include operating costs which can also be quite high" (search snippet, South Asia context). — [Saeed et al. 2024, EGUsphere discussion](https://egusphere.copernicus.org/preprints/2024/egusphere-2024-1932/)
- **Q India, CPCB CAAQMS:**
  - 2008 (Lok Sabha answer): CPCB bought 12 stations from France at ~Rs 80 lakh each. CPCB bears capital up to Rs 40 lakh per station; the SPCB pays the rest. My conversion: ≈ USD 184k each at 43.5 INR/USD (2008). — [Lok Sabha answer, eparlib](https://eparlib.nic.in/bitstream/123456789/562480/1/61776.pdf)
  - 2021 (CPCB report to the court, 15 Feb 2021): a capital cost of Rs 1 crore per station was sanctioned for 25 CAAQMS in non-attainment cities across 20 states/UTs. My conversion: ≈ USD 135k at ~74 INR/USD (2021). — [CPCB report 15/02/2021](https://indiaenvironmentportal.org.in/in-court/report-by-the-cpcb-on-steps-taken-to-curtail-the-threat-of-air-pollution-in-the-cities-of-india-15022021)
  - 2020: NTPC funded Rs 80 crore for 25 CAAQMS in 6 states and 3 UTs, ≈ Rs 3.2 crore per station *in total funding*. That is not a per-station price. — [AffairsCloud on NTPC–CPCB MoU](https://affairscloud.com/ntpc-and-cpcb-signed-mou-to-set-up-air-quality-monitoring-stations-in-6-states-3-uts)
  - Punjab: 3 stations (Amritsar, Ludhiana, Mandi Gobindgarh) for Rs 3.26 crore, ≈ Rs 1.09 crore each, funded 50:50 by PPCB and CPCB. The date is not shown in the snippet. — [Tribune](https://m.tribuneindia.com/news/archive/punjab/state-govt-to-monitor-air-pollution-daily-161686)
  - 2026 (June): BMC Mumbai plans 5 new CAAQMS for Rs 17.5 crore, including a 3-year warranty and 5 years of maintenance, ≈ Rs 3.5 crore per station. My conversion: ≈ USD 400k per station at ~87 INR/USD, or ≈ USD 80k per station-year over the 5-year O&M period (my estimate). — [Free Press Journal 2026](https://www.freepressjournal.in/mumbai/bmc-to-set-up-5-new-caaqms-stations-across-mumbai-for-real-time-air-quality-monitoring)
  - 2025 tender, Leh: supply, installation, commissioning plus 5 years of O&M valued at Rs 1.75 crore. This is a local tender and may cover a smaller parameter set. — [TenderDetail #48426632](https://www.tenderdetail.com/Indian-Tenders/TenderNotice/48426632/5de651a864c7ab8360903c0e7e3c6afb)
- **Sri Lanka:** I found no published capital or O&M cost for the CEA Kandy or Colombo AQMS.

**Low-cost sensor units**
- **Q** PurpleAir Flex: USD 289 list price (retailer and comparison tables; 2025–26). — search results summarised from [Breathe Safe Air forum/comparisons](https://forum.breathesafeair.com/t/outdoor-air-quality-monitors/28)
- **Q** AirGradient Open Air: about USD 190 assembled WiFi (USD 125 DIY; cellular USD 350; Open Air Max USD 490). Smart Air UK lists GBP 294 incl. VAT (GBP 245 ex-VAT), and says a direct purchase is "around $295 including shipping, before taxes and customs duties". These are third-party figures. — [Smart Air UK](https://smartairfilters.com/uk/product/airgradient-open-air-monitor/); [Breathe Safe Air, Open Air Max](https://breathesafeair.com/airgradient-open-air-max/)
- **Q** AirQo (Kampala) units: "$150 a piece" (Reuters, May 2022). What the price covers (enclosure, power, connectivity) is not stated. — [WEF / Reuters 2022](https://www.weforum.org/stories/2022/06/ugandan-researchers-low-cost-sensors-air-pollution/)
- **E** Blue Sky-type sensor: USD 800 plus a paid data subscription, vs 25,000–30,000 USD for "traditional monitors" (conference paper, via search snippet). — [Moroni et al. 2022, Environ. Sci. Proc.](https://re.public.polimi.it/retrieve/5e4b269a-f706-4328-af01-5f88e66d70a4/Moroni%20et%20al%2c%202022%20-%20environsciproc-19-00036.pdf)
- **E** Vendor figures: professional-grade or mid-tier units USD 500–5,000 ("all-in" under a subscription), with annual O&M of "several hundred dollars" if service is not bundled. Consumer-grade units cost USD 100–500, with O&M of USD 0–200 per year. Clarity does not publish its subscription price. — [Clarity pricing guide](https://www.clarity.io/blog/cost-of-air-quality-monitoring-a-pricing-guide-for-cities-agencies)
- **Q / E** Maintenance in South Asia: one maintenance cycle per sensor costs "10 to 15 dollars", reported by the authors of a 380-unit TSI BlueSky network covering South Asia, including Sri Lanka (co-author M. Senarathna) and excluding India. The referees noted that full maintenance and troubleshooting costs and downtime are **not reported**. — [Saeed et al. 2024, EGUsphere preprint + review](https://egusphere.copernicus.org/preprints/2024/egusphere-2024-1932/)
- Kunak: I found no sourced price.

**Calibration / collocation**
- Giordano et al. 2021 (J. Aerosol Sci. 158, 105833) is the standard reference on calibrating PM LCS. The abstract says LCS are "especially beneficial in LMICs where few, if any, reference grade measurements exist". Corrections range from simple (meteorology, sensor age) to complex (aerosol source, composition, refractive index). The retrieved text gives **no cost figures**. — [CCAC record](https://www.ccacoalition.org/resources/low-cost-sensors-high-quality-data-summary-challenges-and-best-practices-effectively-calibrating-low-cost-particulate-matter-mass-sensors); [NASA NTRS](https://ntrs.nasa.gov/citations/20210000612)
- EPA collocation guide: collocation is required, but it carries no price. — [EPA collocation instruction guide 2018](https://19january2021snapshot.epa.gov/sites/static/files/2018-01/documents/collocation_instruction_guide.pdf)
- A collocation always needs access to a reference instrument. Without one, the LCS calibration cost includes a share of a reference station. In Delhi, a 13-site collocation design was needed to obtain out-of-sample seasonal bias < 10 %. — summarised from search results, [eScholarship](https://escholarship.org/uc/item/1547c3wx)

**Data completeness / lifetime**
- **Q** MA3 study (PurpleAir PA-II-SD, 13 sites, 7 sub-Saharan countries, 2020): median data recovery **94 % (range 72–100 %)** over 30-day runs. Losses came from power outages, SD-card faults, connectivity and device safety. — [Awokola et al. 2020, PMC7579047](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7579047/)
- I found no sourced LCS lifetime figure (years to optical-sensor degradation) and no reference-station completeness rate for South Asia.

### Inferences
- Order of magnitude per station-year: a reference station in South Asia costs about USD 30–80k per station-year. That combines capital of about USD 135–400k (amortised over ~5–10 yr) with O&M of > USD 15k per year (my estimate, built from the sources above). An LCS node costs about USD 100–500 per year, rising to a few thousand when a collocation programme and staff are included. The cost ratio is therefore about 50–500×.
- The Mumbai 2026 figure includes O&M and the CPCB 2021 figure is capital only, so the two are not comparable without that adjustment.

### Gaps
- No current sourced list price for the BAM-1020, TEOM or Fidas, which are sold by quote.
- No Sri Lankan station cost, import duty rate or CEA O&M budget.
- No published per-unit collocation or calibration programme cost. Saeed et al. state a per-cycle figure, but the referees flag that it is incomplete.
- No sourced LCS lifetime.

---

## 2. Published cost-effectiveness / value-of-information analyses

### Takeaway
No study found here prices a monitoring station per unit of accuracy gained in a city's PM2.5 estimate. The nearest literature falls into four groups:
- **Monitoring-gap and funding studies** (Martin 2019; EPIC 2023; Clean Air Fund / CPI).
- **Information-content network design** under a budget (statistical optimal-design papers).
- **Economic value of information (EVOI)**, mostly outside air quality.
- **Cost-effectiveness of air-quality information programmes**, such as alerts and feedback.

This leaves an open niche for our "cost per percentage point of error reduction" framing.

### Cited Findings
- Martin et al. 2019 (Atmos. Environ. X, doi 10.1016/j.aeaoa.2019.100040):
  - Only 24 of 234 countries have more than 3 PM2.5 monitors per million inhabitants, and 141 have no regular PM2.5 monitoring.
  - The global mean population distance to the nearest monitor is 220 km.
  - Satellite and model estimates can be biased by > 50 µg m⁻³ at individual monitors.
  - The authors call for a harmonised network of regulatory monitors, LCS, satellite and models.
  - India has one monitor per 6.8 million people (press coverage).
  — [Exeter repository](https://ore.exeter.ac.uk/repository/handle/10871/38962); [WashU news 2019](https://source.washu.edu/2019/08/which-city-is-most-polluted-no-one-knows/)
- EPIC (U. Chicago), "The Case for Closing Air Quality Gaps with Local Actors" (© 2023; PDF dated 2025-06):
  - 39 % of countries lack basic PM2.5 data infrastructure.
  - It cites Pinder et al. (2019) on the low cost of generating PM2.5 data.
  - The rough cost of "a well-deployed single monitoring system similar to the one that played such an outsized, accelerating role in China's progress" (the US Embassy monitor) is **USD 100,000**.
  - About USD 100,000 per year is "a rough threshold for the amount needed" for a national-level PM2.5 data effort, and a well-supported effort costs USD 50,000–100,000 per year.
  - About **USD 6 million per year** would supply locally generated PM2.5 data to about 2 billion people in data-gap countries.
  - It contrasts this with China's estimated USD 73 billion in avoided deaths and with Guatemala's USD 1.4 billion per year PM2.5 health cost (World Bank).
  - Its survey of local actors gives project budget bands of <$25K, $25–50K, $50–100K and >$100K.
  — [EPIC report PDF](https://epic.uchicago.edu/wp-content/uploads/sites/5/2025/06/The-Case-for-Closing-Air-Quality-Gaps-with-Local-Actors.pdf)
- Clean Air Fund / Climate Policy Initiative, State of Global Air Quality Funding:
  - International development funding for clean air was USD 4.7 bn in 2022, about 1 % of all international development funding.
  - The 2023 edition says more project-level funding is needed for "modelling, measuring and monitoring".
  - No monitoring share was found in the snippets.
  — [CPI 2023](https://www.climatepolicyinitiative.org/id/publication/the-state-of-global-air-quality-funding-2023/); [CPI 2024](https://www.climatepolicyinitiative.org/publication/the-state-of-global-air-quality-funding-2024/)
- Cost-effective network design, an older statistical tradition: each candidate site adds to estimation precision according to its correlation with the other sites, and the network is chosen iteratively under a budget constraint. — [Springer, BF00836876](https://link.springer.com/article/10.1007/BF00836876)
- Economic Value of Information for monitoring networks (water quality, 2019): EVOI "must be known to undertake a cost-benefit analysis" and can decide between adding stations and increasing the sampling frequency. — [MATEC Web Conf. 2019, 281:03004](https://www.matec-conferences.org/10.1051/matecconf/201928103004)
- Cost-effectiveness of AQ information programmes:
  - A 2021 study of randomised trials found Mexico City SMS alerts not cost-effective in the trial sample but likely cost-effective at city scale, and Valdivia wood-stove feedback cost-effective in both.
  - South Korean AQ alerts cut youth respiratory spending by 30 % and adult cardiovascular spending by 23 %, saving USD 28.6 M in 2016–17, with a benefit–cost ratio of at least 7.1:1.
  — from the search summary; the primary sources include [IDB publication](https://publications.iadb.org/en/download/bibtex/30532) and [Anderson, Berkeley](https://anderson.are.berkeley.edu/pdf/aqas.pdf). Verify the exact attributions before citing.
- "Pinder et al. 2019, Opinion: A call for an integrated approach…": I could not locate this paper by that title. EPIC cites "Pinder et al. (2019)" for the low cost of PM2.5 data. A closely related 2019 call for integrated monitoring (regulatory, satellite, LCS and forecasts) is attributed to **Cromar et al. 2019** (ATS workshop report). — [PMC8456713](https://pmc.ncbi.nlm.nih.gov/articles/PMC8456713); [PMC6812167](https://pmc.ncbi.nlm.nih.gov/articles/PMC6812167)

### Inferences
- The literature prices **inputs** (station cost, funding gaps) and **outcomes** (health damages avoided by policy), but not the **intermediate accuracy gain** per station. Our station-count curve fills exactly that link, and can be framed as the denominator EPIC's "USD 100k per monitoring system" argument lacks.

### Gaps
- No peer-reviewed study found that reports cost per % error reduction, or VOI in exposure-misclassification terms, for PM2.5 networks.
- I did not retrieve World Bank "Striving for Clean Air" (2023) or the UNEP LCS guidance in full, so I cannot cite their cost tables.
- Kumar et al. and Morawska et al. 2018 cost passages were not retrieved.

---

## 3. How monitoring value has been expressed in decision terms

### Takeaway
Three framings dominate:
- **Cost per unit** or **per station-year**: vendors, CPCB tenders, EPA O&M.
- **Cost per country or per person covered**: EPIC says USD 50–100k per year per country and about USD 6 M per year for about 2 billion people.
- **Benefit–cost of information** via health outcomes: the Korean alerts' benefit–cost ratio of 7.1:1, and China's USD 73 bn in avoided deaths set against a USD 100k monitor.

None is expressed as accuracy gained per dollar.

### Cited Findings
- Per station-year and O&M: FRM/FEM O&M > USD 15k per year per unit — [Clarity citing EPA](https://www.clarity.io/blog/cost-of-air-quality-monitoring-a-pricing-guide-for-cities-agencies); Mumbai CAAQMS budget includes 5 years of O&M — [FPJ 2026](https://www.freepressjournal.in/mumbai/bmc-to-set-up-5-new-caaqms-stations-across-mumbai-for-real-time-air-quality-monitoring).
- Per country and per population: EPIC gives USD 100k per year as the threshold for a national PM2.5 data effort, and about USD 6 M per year for about 2 bn people (≈ USD 0.003 per person per year, my arithmetic). — [EPIC](https://epic.uchicago.edu/wp-content/uploads/sites/5/2025/06/The-Case-for-Closing-Air-Quality-Gaps-with-Local-Actors.pdf)
- Monitor density as a coverage metric: monitors per million inhabitants, and population-weighted distance to the nearest monitor (220 km). — [Martin et al. 2019](https://ore.exeter.ac.uk/repository/handle/10871/38962)
- Benefit–cost of information: Korean alert BCR ≥ 7.1:1. — search summary, see §2.
- EPA regional network assessments include a "financial analysis of monitoring network costs" alongside decisions about adding or retiring sites. — [EPA Region 5 network assessment 2015](https://19january2021snapshot.epa.gov/sites/static/files/2020-01/documents/r52015assess.pdf)

### Inferences (illustrative arithmetic for Paper 1; my estimates, not sourced results)
- **Marginal error reduction** from our curve: 1st station 42 pp; 2nd +11 pp; stations 3–5 +5 pp in total (≈ 1.7 pp each); stations 6–8 +3 pp in total (≈ 1 pp each). Recalibration-only use gives ≈ 11 pp.
- **Reference station** at about USD 80k per station-year (Mumbai 2026 basis):
  - 1st station: ≈ USD 1.9k per pp-year.
  - 2nd: ≈ USD 7k per pp-year.
  - 3rd–5th: ≈ USD 48k per pp-year.
  - 6th–8th: ≈ USD 80k per pp-year.
  - The marginal cost per point rises about 40-fold from the first to the eighth station.
- **LCS node** at about USD 300–1,000 per year all-in (hardware amortised, maintenance cycles, connectivity; collocation excluded): the 1st node would cost about USD 7–25 per pp-year, **if** a calibrated LCS delivered the same same-day gain. That is unproven, because our ladder used OpenAQ station records whose grade mix should be checked.
- **Recalibration-only use** of a reference station: about USD 80k ÷ 11 pp ≈ USD 7k per pp-year, about 4× worse than reading the station on the same day. This is a decision-relevant point: how the data are used matters as much as the purchase.
- **Regional background monitor:** its cost is that of a reference station, unless an existing national station can be shared at near-zero marginal cost.

---

## 4. Practical constraints in LMICs

### Takeaway
The binding constraints are power reliability, maintenance staffing, air-conditioning needs for reference stations, and data continuity. Funding continuity matters as much as purchase price: Kandy's CEA record itself has a 15-month gap (2021-07 → 2022-10) caused by a lack of operating funds (CEA communication, per project records). Quantified downtime data for South Asia are largely missing.

### Cited Findings
- South Asia: "traditional, regulatory-grade air quality monitoring systems have proven costly to operate and very difficult to maintain in most South Asian countries". Regulatory stations need air-conditioned enclosures plus routine calibration, which makes them "financially unfeasible" for many agencies. The main LCS problems were power outages and surges, weather, dust, and durability in high-dust, hot and humid conditions. — [Saeed et al. 2024 preprint + referee comments](https://egusphere.copernicus.org/preprints/2024/egusphere-2024-1932/)
- LUMS (Pakistan) researcher: most countries in the region "cannot afford expensive reference grade" systems, and "long term maintenance and calibration of such systems remains a challenge". — [APAN54 speaker page](https://apan54.apan.net/speakers/naveed-arshad/)
- Africa: power interruptions, SD-card faults, connectivity and theft or safety issues, with a median of 94 % data recovered (30 days). — [MA3, PMC7579047](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7579047/)
- Kampala: imported reference monitors "broke down frequently because they were not designed specifically for the local environment". — [WEF/Reuters 2022](https://www.weforum.org/stories/2022/06/ugandan-researchers-low-cost-sensors-air-pollution/)
- Import costs: AirGradient direct-purchase pricing excludes "taxes and customs duties". — [Smart Air UK](https://smartairfilters.com/uk/product/airgradient-open-air-monitor/)
- LCS bias: the CSTEP / ILK Labs India study found the LCS "exhibited bias … measurements need corrections". — [CSTEP press release](https://cstep.in/?p=1106)

### Inferences
- For cost per gain, the effective cost must be divided by data completeness. A station with 70 % uptime costs about 1.4× per useful station-day. Reference-station funding gaps (such as Kandy 2021–22) can remove whole years.

### Gaps
- No Sri Lankan import duty rate on monitoring instruments was found. Check the Sri Lanka Customs HS code 9027 tariff plus CESS/VAT. The project already lists this as the largest unknown.
- No quantified reference-station downtime rate for India or Sri Lanka.
- Saeed et al. report no downtime per failure mode; the referees asked for it.
