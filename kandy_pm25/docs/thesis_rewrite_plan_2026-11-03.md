# Thesis A rewrite plan (2026-11-03)

Decided with the author on 2026-11-03, after the external thesis review (7/10) and the CEA results F.130–F.171.

## Decisions

| | decision |
|---|---|
| model described | the **shipped field** (incl. F.165 network timing, F.167 weekly rhythm, F.170 widening). V3/V4 season fixes (F.155, F.169) are exploratory findings and future work; no rebuild |
| title | *Hourly fine particulate matter in Kandy, Sri Lanka, 2019–2023: a satellite-anchored basin-mean reconstruction evaluated against the city's regulatory monitor, and priorities for measurement* |
| CEA status | the agreement is being arranged; every CEA-based result is labelled provisional in the text until it is signed |
| appendices A/B (cross-city) | kept in full; Chapter 1 gains a bridge paragraph |
| supervisors | Dr R. J. K. Udayana Ranatunga (principal), Dr Mahasen Dehideniya. No third supervisor |
| who writes | Claude edits the sources, the author reviews each built chapter |
| where | new text goes in `#writing/theses/a/`; `#writing/pool/` stays untouched so thesis B remains frozen. A pool section that needs changing is copied into `theses/a/` and re-pointed in `thesis.md` |
| freeze | lifted for this rewrite; `CHANGELOG_thesis.md` records it as one entry, not line by line |
| deadline | official notice (2026-11-03): first draft to supervisor **27 Nov**; presentation slides + abstract **2 Dec**; final research presentation **4 Dec** (tentative); finalised soft copy to the Department **11 Dec**. Files named **S/20/005** |

## Schedule

| by | step | who |
|---|---|---|
| 3 Nov | title, abstract, all four chapters, whole-thesis pass | done (prose pass in review) |
| 4 Nov | full build with Word (contents, lists, page count) | Claude |
| 4–10 Nov | author's read of the complete draft; Claude applies the comments | author, then Claude |
| ~11 Nov | early draft to Dr Ranatunga and Dr Dehideniya for informal comments (optional, leaves two weeks for changes) | author |
| 15 Nov | PGIS grant due (ENSO) | author |
| 11–24 Nov | supervisor comments applied; AI-use statement; reproduction check | both |
| **27 Nov** | **first draft submitted to the supervisor (S/20/005)** | author |
| 27 Nov–1 Dec | presentation slides and the separate abstract | both |
| **2 Dec** | **slides + abstract submitted (S/20/005)** | author |
| **4 Dec** | **final research presentation** (tentative) | author |
| 4–10 Dec | supervisor and panel comments applied; final build | both |
| **11 Dec** | **finalised soft copy to the Department (S/20/005)** | author |

If the CEA agreement is signed before submission, the "provisional" wording is updated; if not, it stays.

## Framing

The independent information is basin-scale and hourly; the 1 km structure is a stated prior. The CEA station is the
spine of the evaluation: its record to June 2021 is an **input** (level β, daily cycle, weekly rhythm, interval
width); October 2022 → August 2023 (250 days) is the **only fully independent test**. FECT sensors are training data.
The cross-city panel is the evidence for measurement priorities.

## Outline

1. **Introduction**: the data gap; why a model; why the CEA hourly record is not simply assimilated (it is used to
   June 2021, the later record is the only check, the agreement is pending); the cross-city bridge; aim and objectives
   stated at the level the evidence supports.
2. **Data and method**: decomposition; a timeline of which record enters which step and when; CEA split, β 0.80,
   daily cycle and ×1.55 widening, weekly rhythm; the spatial pattern as an assumption. No results in this chapter
   (moves the 0.80 bootstrap, the 1.55 widening and the 0.49 background correlation to Chapter 3).
3. **Results at the CEA station**: level (−1 % pooled; years −22 … +9 %); daily r 0.54 ≈ scaled CAMS, no squared-error
   skill beyond season; diurnal and weekly shape; interval 87 % (71 % JJA, 77 % above 35); the 2024–26 extension with
   the late-2022 station step (F.164) and network timing (F.165); other Kandy records (NBRO, FECT, KOALA).
4. **What the data cannot support**: the 1 km pattern adds nothing detectable (F.140); f ≈ 0.51 within the measured
   0.36–0.53; the seasonal swing ~2× too large, with the low-cost label as its likely cause (F.162/F.163) and the
   background-season result (F.155) as exploratory.
5. **Measurement priorities and conclusions**: same-day stations vs calibration (+53 vs +11 % at two stations); what
   Kandy should measure; future work (V4 registration, KOALA archive, collocation).

Appendices: A/B cross-city study (with the reviewer's cross-reference fixes), reproducibility, test register.

## Reviewer fixes to fold in

Retitle; draft-history language out of the text (to the changelog); each key number once in the main text, once in
the abstract, once in Table 4.1; f to two decimals; night-to-midday ratios labelled by window; `5.3e-15` formatted;
"ug/m3" → µg m⁻³; §3.2.1 tropical-bias reference (8.5 / 26.3 are 25 tropical cities, F.128, not §3.1.1); change of
support → §2.3.2; within-cell variation → B.3; Table 3.9 "university network" removed; §3.2.1 list of independent
records; commuters 3.9× (2012 census); declaration two sentences; Table 3.5 kept on one page; TOC/lists updated;
"rather than" (139) and ", not a/the" (38) roughly halved; aphorisms cut.

## Order of work

1. Title page and abstract (this session) → author sign-off on framing.
2. Chapter 3 (the core).
3. Chapter 2, then Chapter 1, then Chapter 4 and conclusions.
4. Reviewer mechanical fixes across appendices; build; claims gate; changelog; commit.
