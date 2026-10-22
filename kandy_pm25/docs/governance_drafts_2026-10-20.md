# Governance drafts — REFERENCE DRAFTS for the author to rewrite and send (2026-10-20, plan items P1–P3)

Nothing here has been sent or lodged. Check the current University of Peradeniya and Faculty policy on generative-AI
use before finalising P1; the wording below is a starting point, not a policy reading.

---

## P1 — AI-use statement (thesis front matter; adapt one sentence for Paper 1's methods)

> **Use of AI tools.** This work made extensive use of an AI coding and writing assistant (Anthropic's Claude, via
> Claude Code), from [month] 2026 to [month] 2026. The assistant wrote and ran analysis code, implemented the model
> pipeline, carried out checks and reviews requested by the author, and produced reference drafts of text. The author
> designed the research questions and the model, made every methodological and interpretive decision, directed and
> checked each analysis, and rewrote all prose in this thesis. All numbers in the text are generated from code and data
> in the accompanying repository and can be regenerated from them (Appendix [E]). Responsibility for the content,
> including any errors, rests with the author.

Points to settle with the supervisors before using it: whether the Faculty requires a specific form or declaration;
whether "rewrote all prose" is accurate for every chapter (if not, say which parts were edited rather than rewritten);
whether the examiners should receive the session logs on request.

---

## P2 — Letter to the Director General, CEA (on University letterhead)

To: Director General, Central Environmental Authority
Copy: Deputy Director General (Environmental Protection)
Email scans to: dg@cea.lk · chedus@cea.lk · randd@cea.lk · AQ@cea.lk (contact: Mr Akila Jayasundara, SEO, Air Quality,
Noise & Vibration Monitoring)

Subject: Request for academic use of Kandy AAQMS air-quality data, and disclosure of uses already made

Dear Sir/Madam,

I am an undergraduate researcher at the [Department], University of Peradeniya, supervised by Dr R. J. K. Udayana
Ranatunga (Department of Chemistry) and Dr Mahasen Dehideniya (Department of Environmental and Industrial Sciences).
Following Mr Jayasundara's reply of 12 August 2026, I request formal permission to use the hourly records of the Kandy
ambient air-quality monitoring station (PM2.5, PM10, gases and meteorology, 2019 to 2026) for my undergraduate thesis and
for related academic publications, under an agreement with the CEA Research and Development Unit.

In the interest of transparency, I wish to disclose that I have already used the PM2.5 records available on the public
AirShare platform (aq.cea.lk) for 2019 to 2023 in the following ways:
1. to compare a model estimate of PM2.5 in Kandy with the station;
2. to correct the overall level of that estimate, using the 2019 to mid-2021 records only;
3. to adjust the estimate's average daily cycle and the width of its uncertainty interval, using the same period;
4. to check the corrected estimate against the later records (October 2022 to August 2023).
The data were averaged to daily and hourly means and compared with model output; no records were altered. Results
derived from these data appear in a draft thesis and in a project repository, and I will treat them as provisional, and
will not publish them further, until the CEA has authorised this use.

I would be grateful if the R&D Unit could confirm whether routine processing of this kind (quality screening, averaging,
gap handling and comparison with models) falls under the agreement's notice requirement, so that ordinary analysis does
not breach its conditions. I will cite the CEA as the data source in every output and send the final outputs to the
CEA, as required.

To describe the data correctly, I would also be grateful for four details that the public platform does not give
(added 2026-10-22):
1. the PM2.5 measurement method and instrument at the Kandy station (for example beta attenuation or another
   gazette-approved method), and its calibration schedule;
2. the units in which the gas channels (CO, NO2, O3, SO2) are reported;
3. the surveyed coordinates and inlet height of the station;
4. whether the station runs a daily automatic check of the ozone analyser in the early morning (the records show an
   anomaly near 04:00 local time).

Yours faithfully,
[Name], [Registration number], [Department], University of Peradeniya
[Supervisor endorsement and signature]

---

## P3 — Provisional labelling and the public repositories

- Thesis: wherever a result depends on CEA data (§3.2 checks, the level correction, the daily cycle, the interval), add
  "provisional, pending CEA authorisation" in the text or table note.
- Public repositories (framework, release, two web apps): before the agreement is signed, push nothing new that contains
  CEA records or files derived directly from them (`data/external/cea/`, `decomp/kandy_cea_*`). Derived model fields that
  are only rescaled by β are a judgement call for the author and supervisors; state the decision in the letter.
