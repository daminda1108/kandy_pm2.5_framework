# Thesis A: what changed during writing

This change record was Appendix H of Thesis A until tag `thesis-a-2026-10-11-r16`, when it moved to the repository so the thesis reads as one argument. It is rendered from the thesis build, so its numbers are those of that release; the full history is in the git log and the evidence ledger (`kandy_pm25/docs/model_reference/F_epistemic_ledger.md`).

Preparing this document required regenerating quantities recorded earlier in the project, and
some of them moved. Eleven values changed when they were recomputed from their source files, among
them the number of countries in the panel and the population-weighted exposure uplift; each
now carries its regenerated value in the text. The corrections below
changed conclusions rather than values. They came from a verification pass over the information
ladder and from an external review of the whole analysis in October 2026, and they are listed so
that a reader of earlier drafts or presentations can see what replaced what.



| quantity | recorded | now | why it moved |
|---|---|---|---|
| gain from the first two local stations | 17.8 per cent | 8.53 per cent on the registered confirmation, as constructed | the earlier value came from one station split and one learner seed on the discovery panel |
| first two local stations against a background, used the same way | background ranked above local stations | difference -0.221 points | the registered rungs used the stations as a recalibration and the background on the day; used the same way they are worth about the same |
| two stations read on the day against two used as calibration | not measured | 53.3 against 11.0 per cent | the review's station-count curve |
| deep-tropical reversal of the ladder | 33.3 points, interval excluding zero, 4.2 times | not distinguishable from zero; exploratory | one split and one seed; averaged over splits the interval excludes zero in three of twenty |
| clusters in the discovery panel | 29 | twenty-eight | a city counted in two clusters; the cluster widening of the intervals was recomputed |
| reference against low-cost cities in the discovery panel | 20 and 27 | thirty-one and sixteen | the Chinese national network had been classed as low-cost |
| precipitation registration | 3 held and 2 refuted | 1 held, 3 refuted, 1 not adjudicable | the verdicts were recomputed as paired comparisons |
| local fraction | fixed by physics | 0.428 to 0.489, a bound under the constraint | the constraint ran on UTC days and on the single lowest hour, both choices the fraction depends on |
| siting interval of the spatial learning curve | 0.00 to 0.00 | -0.0624 to 0.0605 at three stations | the summary pooled estimators that cannot differ at a site; the verdict is unchanged |
| cities where kriging beats the built-up layer | 15 of 23 | 3 of 23 | a correction for multiple comparisons, which the first reading omitted |
| annual level of the field | the satellite area mean | the satellite mean times 0.8, fitted to the regulatory station | the regulatory record placed the satellite level 24 per cent above the station; the factor was fitted on 2019 to mid-2021 and checked on later years |
| detection limit of the spatial learning curve | 0.24 | 0.35 | the registered value assumed a spread smaller than the one observed |
| diurnal swing of the sensor record | constant-humidity correction | morning peak to midday 1.82 becomes 1.62 with hourly humidity | the correction had used a fixed relative humidity; the shipped field is not yet rebuilt |
| interval coverage, diagnosis | one-sided miss at the sensors: centring, width adequate | at the regulatory station 68.7 per cent of held-out hours, misses two-sided: the hourly interval is too narrow (half-widths x1.86) | the earlier diagnosis rested only on the two sensors that calibrated the anchor; the station is independent of it |
| shape of the daily cycle | the low-cost sensors' (night 1.17 times midday at the station's hours) | fitted to the regulatory station on 2019 to mid-2021: 0.77 on held-out hours against the station's 0.69 | the sensors' nights run high, consistent with their constant-humidity correction; adopted under a rule fixed before scoring |
| hourly interval width | conformal, unwidened (68.7 per cent of the station's held-out hours) | widened by 1.55 (87.1 per cent) | fitted on the station's 2019 to mid-2021 hours |
| local fraction | 0.479 | 0.505 | lower nights lower the capped background |
| attributable burden | a number of deaths per year with an interval | withdrawn; the method is given without a number | the response function is defined for adults of 25 and older and was applied to all ages, the interval omitted most of the uncertainty and the level is unresolved; an estimate awaits age-specific mortality data |
| day-to-day skill at the regulatory station | follows the day-to-day sequence (daily r 0.60) | on 250 held-out days r 0.54, level with scaled CAMS (0.57); by squared daily error no better than CAMS or a calendar-month climatology | a baseline comparison with its rule written before scoring (ledger F.139) |
| humidity correction of the training record | rescaled scenario: daily skill unchanged, local fraction +0.007 | controlled rebuild from the training step: daily r 0.54 to 0.51, paired error worse (interval excludes zero), constant correction kept; local fraction 0.505 to 0.540 | the earlier scenario never retrained the anchor (F.143) |
| confinement strength of the spatial pattern | a physical prior, untested | varied from zero to three times the prior: no station metric moves; night contrast 1.05 to 1.25 depends on it | a controlled experiment (F.142); the map's contrast is a property of the prior |
| interval at the regulatory station | 87.1 per cent of held-out hours | near nominal on ordinary hours, 77 per cent above 35 micrograms per cubic metre, 71 per cent in the south-west monsoon | coverage split by pollution level and season (F.140) |

## Freeze (2026-10-21)

From this date the thesis is frozen. No new analysis enters it unless it corrects an error in what
the thesis already states. Wording may change to make a stated result clearer; a number may change
only if its source file is regenerated by the existing chain and the claims gate passes. Every
change after the freeze is listed in this file.

### Changes after the freeze

| date | change | why |
|---|---|---|
| 2026-10-21 | Twelve errors found by the meaning audit (`kandy_pm25/docs/thesis_meaning_audit_2026-10.md`, A1 to A12) corrected: the within-cell spread is the model's own construction, not a measurement (A1); the bound on the locally emitted primary share recomputed from the current local fraction, 9.1–48.3 per cent becomes 11.3–50.5 per cent (A2); the 0.696 coverage compared with the right figure, 68.7 per cent (A3); the delivered pattern described as the satellite surface, not the road network (A4); the observation-model section updated for the re-anchored level (A5); the increment-split defect no longer said to concentrate at midday (A6); the undocumented instrument attributed to the right record (A7); a difference whose interval excludes zero no longer called a match (A8); "tenfold" refinement corrected to about six times in area (A9); Kandy described as having one regulatory station and two low-cost sensors, not "only low-cost sensors" (A10); the extension years described as the driver-anchored tier they are (A11); IMERG described as a multi-satellite merged product, not radar (A12). | each corrects a statement the evidence contradicts; the freeze allows corrections |
| 2026-10-22 | Exposure uplift (§ exposure weighting, conclusions): the thesis attributed the ~6 % uplift to people concentrating in the polluted core; most of it is the assumed in-vehicle factor 1.5, whose cited source (Hudda & Fruin 2013, added to the references) reports in-vehicle/roadway ratios of 0–1. Now stated as about {{thy.expo.uplift_without}} % from where people live and work and {{thy.expo.uplift_with}} % with the assumed enhancement (ledger F.148; new claims `thy.expo.*`). | corrects a statement the evidence contradicts (found by the research guide's source check) |

| 2026-10-26 | The university's islandwide sensor network is no longer described as an unpursued data route (reproducibility appendix) or recommended as a daily input (measurement priorities): the author checked and confirmed that no such network exists; the reference had come from a remark in the CEA's reply. | corrects a statement the evidence contradicts |
| 2026-10-26 | Exposure (§ exposure weighting, conclusions): the commuting enhancement of 1.5 is no longer called unsupported. Measurements inside open vehicles in Delhi and Colombo (1.5–3.4 times ambient; non-air-conditioned buses about 2; air-conditioned cars about 0.5) are cited [@Apte2011; @Adikaram2025]; the factor is described as plausible but dependent on an unmeasured mode mix. Numbers unchanged (ledger F.148 addendum). | the 2026-10-22 wording overstated the problem: the original citation was wrong, the value is not |
| 2026-10-31 | **No thesis text changed.** Recorded so that a reader comparing the thesis with the public explorer can see why they differ: after the freeze the delivered field gained (i) day-to-day timing from the CEA air-quality network for 2025–26 (ledger F.165; held-out daily r at the CEA station 0.52 → 0.73) and (ii) the measured weekly rhythm of the local increment, Sundays and public holidays incl. Poya days (F.167; rest-day mornings 0.94 → 0.82 of workday mornings, station 0.79); annual means move by ≤ 0.1 % and f by 0.0006. New findings that do not contradict the thesis: F.158–F.161 (town-to-town contrast is a size, not a direction; transfer and activity layers cannot rank places; the CEA–Hantana contrast is not ventilation), F.162–F.163 (the low-cost label inflates the seasonal swing; a mechanism for the seasonal error the thesis reports), F.164 (the CEA station has read about a third higher, relative to the satellite, since its late-2022 restart; bears on the extension's "−40 %", which the thesis reports as a level uncertainty, still correct). | new analysis does not enter a frozen thesis; listed for traceability |
