"""audit_patchset_2026-10.py -- ready-to-apply fixes for the 24 remaining findings (B1-B15, C1-C6, D1-D3) of
kandy_pm25/docs/thesis_meaning_audit_2026-10.md. NOTHING IS APPLIED unless asked.

  python build/audit_patchset_2026-10.py                 # list the items
  python build/audit_patchset_2026-10.py --check          # verify every patch still matches its source exactly once
  python build/audit_patchset_2026-10.py --show B4        # print one item's old and new text
  python build/audit_patchset_2026-10.py --apply B1,B4    # apply chosen items (or --apply all)

Matching ignores line breaks and runs of spaces, so the source can be re-wrapped without breaking a patch. Every patch of
the selected items is checked before any file is written; a patch that matches zero or several times stops the run.
After --apply: rebuild (`build_docx.py --thesis a --no-word`, `summary/build_summary.py`), check the abstract stays within
350 words and the summary within 2 pages, and add a row to CHANGELOG_thesis.md (the thesis is frozen: corrections only).
Every number is a {{claim:}} token; the new keys (v2.review.k.day2_minus_cal2.*, bg.marine_delivered_*, cea.ep2022.*)
were added to build_claims.py on 2026-10-21.
"""
from __future__ import annotations

import argparse
import os
import re
from pathlib import Path

W = Path(__file__).resolve().parents[1]

PAIRED = ("{{claim:v2.review.k.day2_minus_cal2.median}} points ({{claim:v2.review.k.day2_minus_cal2.lo}} to "
          "{{claim:v2.review.k.day2_minus_cal2.hi}}, paired within city)")

ITEMS = {
    "B1": ("'53.3 against 11.0' is a difference of medians: add the paired effect, drop 'several times'", [
        ("theses/a/front.md",
         "Two stations read daily cut error by {{claim:v2.review.k.day2.median}} per cent, against "
         "{{claim:v2.review.k.cal2.median}} when they only calibrate the estimate.",
         "Two stations read daily cut error by {{claim:v2.review.k.day2.median}} per cent, "
         "{{claim:v2.review.k.day2_minus_cal2.median}} points more than calibration alone gives."),
        ("theses/a/appendices.md",
         "is worth several times more than the same station used only to recalibrate a free estimate",
         "reduces daily error by roughly twice as much as the same station used only to recalibrate a free estimate "
         f"({PAIRED})"),
        ("theses/a/conclusions.md",
         "a station read daily is worth several times what the same station is worth as a one-off calibration",
         f"two stations read daily reduce daily error by {PAIRED[:-1]}) more than the same stations used as a "
         "one-off calibration"),
        ("pool/ch07_making_sure/12-s-summary-established-results.md",
         "estimate reduces it by about a tenth.",
         f"estimate reduces it by about a tenth; paired within city the difference is {PAIRED[:-len(', paired within city)')]})."),
        ("pool/ch07_making_sure/15-s-like-for-like.md",
         "a free estimate reduces it by about a tenth ({{ref:s-redundancy-begins}}).",
         "a free estimate reduces it by about a tenth ({{ref:s-redundancy-begins}}); paired within city the difference "
         "is {{claim:v2.review.k.day2_minus_cal2.median}} points ({{claim:v2.review.k.day2_minus_cal2.lo}} to "
         "{{claim:v2.review.k.day2_minus_cal2.hi}})."),
        ("theses/a/discussion.md",
         "the same stations reduce it by about {{claim:v2.review.k.cal2.median}} per cent whatever their number.",
         "the same stations reduce it by about {{claim:v2.review.k.cal2.median}} per cent whatever their number; for two "
         f"stations the paired difference is {PAIRED}."),
        ("pool/ch09_what_next/01-s-measurement-priority-ordering.md",
         "while the same stations used as a calibration only gave about {{claim:v2.review.k.cal2.median}} per cent "
         "whatever their number.",
         "while the same stations used as a calibration only gave about {{claim:v2.review.k.cal2.median}} per cent "
         f"whatever their number; for two stations the paired difference is {PAIRED}."),
        ("summary/summary.md",
         "about {{claim:v2.review.k.cal2.median}} per cent for stations used only as a calibration,",
         "about {{claim:v2.review.k.cal2.median}} per cent for stations used only as a calibration "
         "({{claim:v2.review.k.day2_minus_cal2.median}} points apart, paired),"),
        ("src/t_tables.py",
         "f\"same two used only to calibrate {tok('v2.review.k.cal2.median')} per cent (one read daily \"",
         "f\"same two used only to calibrate {tok('v2.review.k.cal2.median')} per cent, a paired difference of \"\n"
         "            f\"{tok('v2.review.k.day2_minus_cal2.median')} points (one read daily \""),
        ("src/t_tables.py",
         "f\"{tok('v2.review.k.cal2.median')}. Kind of station: \"",
         "f\"{tok('v2.review.k.cal2.median')} (paired difference {tok('v2.review.k.day2_minus_cal2.median')} points). \"\n"
         "            f\"Kind of station: \""),
    ]),
    "B2": ("name the night/midday window where two definitions sit side by side", [
        ("theses/a/cea_reference.md",
         "the night-to-midday ratio moves from",
         "the night-to-midday ratio (hours 00 to 05 over 11 to 15) moves from"),
        ("theses/a/cea_reference.md",
         "times midday at night on the station's held-out hours",
         "times midday at night (hours 00 to 04 over 14) on the station's held-out hours"),
    ]),
    "B3": ("the seasonal cycle is not the best-supported property at the reference station", [
        ("theses/a/conclusions.md",
         "*The seasonal cycle is the best-supported property, and it comes from the anchor stations.*",
         "*The seasonal cycle comes from the anchor stations.*"),
        ("theses/a/conclusions.md",
         "it preserves what the stations hold rather than adding to it.",
         "it preserves what the stations hold rather than adding to it. At the regulatory station it is matched less "
         "well (calendar-month correlation {{claim:cea.del.climatology_r}}, on unevenly sampled months) than the "
         "day-to-day sequence within the month ({{claim:cea.del.anomaly_daily_r}})."),
        ("summary/summary.md",
         "The seasonal cycle is the best-supported property, with the maximum in the",
         "The seasonal cycle has its maximum in the"),
        ("summary/summary.md",
         "and the minimum in the south-west monsoon",
         "and its minimum in the south-west monsoon"),
        ("theses/a/discussion.md",
         "The timing evidence is therefore strongest for the seasonal cycle, weaker for the daily cycle, and weakest "
         "for individual days.",
         "Across the analogue cities the timing evidence is therefore strongest for the seasonal cycle, weaker for the "
         "daily cycle, and weakest for individual days; at the regulatory station the day-to-day sequence within the "
         "month is matched more closely ({{claim:cea.del.anomaly_daily_r}}) than the calendar-month cycle "
         "({{claim:cea.del.climatology_r}})."),
    ]),
    "B4": ("'credible on days the sensors reported' is contradicted by the reference station", [
        ("theses/a/conclusions.md",
         "At Kandy that means the daily sequence is credible on days the sensors reported and much less so on the many "
         "days they did not.",
         "At Kandy the evidence is mixed: the national record agrees better on days the sensors reported, the "
         "regulatory station does not ({{claim:cea.del.sensors_reported.r}} on those days against "
         "{{claim:cea.del.sensors_absent.r}} on the others)."),
        ("src/t_tables.py",
         "\"better supported on days the sensors reported; weak on other days\"",
         "\"on the ladder, better supported where the anchor stations observed; at Kandy mixed (the national record \"\n"
         "             \"agrees better on sensor days, the regulatory station does not)\""),
        ("theses/a/discussion.md",
         "so the day-to-day sequence at Kandy is best supported on the days its sensors reported "
         "({{ref:s-kandy-model-rung}}).",
         "so on the ladder the sequence is best supported where the anchor stations observed the period "
         "({{ref:s-kandy-model-rung}}); at Kandy the regulatory station agrees slightly better on days the sensors did "
         "not report ({{claim:cea.del.sensors_absent.r}} against {{claim:cea.del.sensors_reported.r}})."),
    ]),
    "B5": ("exceeding a lower bound cannot show the model is too high", [
        ("theses/a/conclusions.md",
         "the urban-increment comparison indicates that it may be high.",
         "it lies above the urban-increment lower bound, as a correct model would, so that comparison cannot show it to "
         "be too high."),
        ("theses/a/local_fraction_measured.md",
         "and the urban-increment comparison indicates that it may be high.",
         "and it lies above the urban-increment lower bound, as a correct model would; the rule fixed in advance labels "
         "that comparison 'high', but a lower bound cannot show the model to be too high."),
        ("pool/ch06_the_model/06-s-partition-constraint-rather-than.md",
         "The model is broadly consistent with the tracer estimate and may be high against the urban increment.",
         "The model is broadly consistent with the tracer estimate and lies above the urban-increment lower bound, "
         "which cannot show it to be too high."),
        ("summary/summary.md", "; the model may be high.", "."),
        ("src/t_tables.py", "\"model consistent with the latter, may be high\"",
         "\"model consistent with the latter; above the lower bound, as it should be\""),
    ]),
    "B6": ("Hantana is a slope sensor, not a ridge sensor", [
        ("pool/ch06_the_model/07-s-excluded-processes-known-limits.md",
         "pools a valley sensor with a ridge sensor at different elevations into one profile",
         "pools a valley-floor sensor with a slope sensor nearly 300 metres higher into one profile"),
        ("theses/a/cea_reference.md", "the station to the ridge sensor at Hantana",
         "the station to the Hantana slope sensor"),
    ]),
    "B7": ("one independent low-cost record, not three", [
        ("theses/a/validation_design.md",
         "Four published records qualify, alongside the later record of the regulatory station: annual means from a "
         "monitor of the national research organisation for two years, and three records from low-cost sensors, each "
         "carrying its own calibration.",
         "Three published records qualify, alongside the later record of the regulatory station: annual means from a "
         "monitor of the national research organisation for two years, and one calibrated low-cost record; a further "
         "published low-cost record comes from one of the model's own anchor sensors and is shown for completeness "
         "only."),
        ("theses/a/validation_design.md", "Kandy has three local PM2.5 records",
         "Kandy has three continuous local PM2.5 records"),
    ]),
    "B8": ("the hourly and monthly contrasts are equal to two decimals", [
        ("pool/kandy/field.md",
         "The hourly figure is the smaller because on well-ventilated hours the local increment, which carries the "
         "pattern, is small or absent, so the field over the city is close to uniform.",
         "The two are equal to two decimals: the field's contrast barely depends on the averaging window, unlike the "
         "station networks of {{ref:s-matched-support-model-close}}, whose contrast falls as the window lengthens."),
    ]),
    "B9": ("the discussion's closing paragraph still carries the pre-refit nights and no F.139", [
        ("theses/a/discussion.md",
         "Read together, the field is a well-founded account of when Kandy's air is worse and by roughly how much "
         "relative to the rest of the year, on a level anchored to one regulatory station, with nights that run too "
         "high relative to midday,",
         "Read together, the field is a defensible account of the seasonal and daily timing of Kandy's air, tracking "
         "the regulatory station day to day about as well as a scaled reanalysis, on a level anchored to one "
         "regulatory station, with nights still slightly above the station's,"),
    ]),
    "B10": ("no ordering of information sources transfers (F.124)", [
        ("theses/a/validation_design.md",
         "and **orderings** of information sources confirmed across many cities, not a number for Kandy's own error.",
         "and the finding, which held across many cities, that a reading used on the day is worth far more than the "
         "same reading used as a calibration; not a number for Kandy's own error, and no ordering of station types."),
    ]),
    "B11": ("'conservative for a cell mean' is untested, and C.2 predates the widening", [
        ("pool/ch07_making_sure/09-s-interval-calibration.md",
         "so the interval is now sized for a point like the station and is conservative for the mean of a cell.",
         "so the interval is now sized for a point like the station; for the mean of a cell it is probably wider than "
         "needed on ordinary hours, but that is untested, and on episodes it is too narrow even at the point."),
        ("src/t_tables.py", "conservative for a cell mean\"",
         "untested for a cell mean, and too narrow on episodes\""),
        ("pool/ch07_making_sure/09b-s-external-representativeness.md",
         "The delivered interval is unaffected, because its width comes from the temporal anchor's conformal "
         "quantiles, not from this term.",
         "The delivered interval does not use this term, but its width now includes a widening fitted on the "
         "regulatory station ({{ref:s-interval-calibration}}), which absorbs part of the point-to-cell error at that "
         "one site."),
    ]),
    "B12": ("the marine 6.5 is a pre-cap class level, not a floor on the delivered background", [
        ("pool/ch06_the_model/01c-s-regional-background.md",
         "take a fixed clean floor ({{ref:app-constants-configuration}} lists the value);",
         "take a fixed clean level before the daily modulation and the cap ({{ref:app-constants-configuration}} lists "
         "the value; the delivered background on marine hours averages {{claim:bg.marine_delivered_min}} to "
         "{{claim:bg.marine_delivered_max}} micrograms per cubic metre across the years);"),
        ("pool/ch11_appendices/00-app-constants-configuration.md",
         "| marine background floor |", "| marine background class level |"),
        ("pool/ch11_appendices/00-app-constants-configuration.md",
         "background on six-hourly arrivals classed as marine",
         "level on six-hourly arrivals classed as marine, before the daily modulation and the coherence cap"),
    ]),
    "B13": ("'measured 0.36 to 0.53' is not a bracket", [
        ("theses/a/front.md",
         "measured {{claim:lfs.e1min.f}} to {{claim:lfs.e2.co_p5.f}})",
         "measured lower bound {{claim:lfs.e1min.f}}, tracer {{claim:lfs.e2.co_p5.f}})"),
    ]),
    "B14": ("'includes no improvement' reads as the opposite of what is meant", [
        ("theses/a/cea_reference.md",
         "and the interval on the change in daily error includes no improvement.",
         "and the interval on the change in daily error includes zero, so no improvement is established."),
    ]),
    "B15": ("four cross-references point to the wrong section", [
        ("pool/ch07_making_sure/08-s-checks-kandy-carry-weight.md",
         "quarter of them ({{ref:s-kandy-field-level}});",
         "quarter of them (on the ladder panel, {{ref:a-app-panel}});"),
        ("pool/ch07_making_sure/07-s-model-across-ten-cities.md",
         "The spread down the diurnal column is the result that matters most, and {{ref:s-checks-kandy-carry-weight}} "
         "returns to it.",
         "The spread down the diurnal column is the result that matters most."),
        ("pool/ch07_making_sure/10-s-independent-chemical-check.md",
         "a result since retracted ({{ref:s-marginal-predictive-value-each}})",
         "a result since retracted ({{ref:s-recommendation-inverts-tropics}})"),
        ("theses/a/future_condensed.md",
         "the variation lives inside the cell ({{ref:s-implications-radius-result}})",
         "the variation lives inside the cell ({{ref:s-reason-change-support}})"),
    ]),
    "C1": ("'the opposite is measured' drops the roadside pair's caveats", [
        ("pool/ch08_where_it_stops/06-s-reason-change-support.md",
         "establishes that it is fine and the variation is large, because a single instrument on a single protocol "
         "recorded a factor of {{claim:spatial.paired_obs_ratio}} over three hundred metres [@Elangasinghe2008].",
         "gives evidence that the variation can be large: a single instrument on a single protocol recorded PM10 a "
         "factor of {{claim:spatial.paired_obs_ratio}} apart at two sites three hundred metres apart, though on "
         "different days [@Elangasinghe2008]."),
        ("pool/ch08_where_it_stops/06-s-reason-change-support.md",
         "The opposite is measured.", "The evidence points the other way."),
    ]),
    "C2": ("'no product … would be' is listed as not established in 3.3.6", [
        ("pool/ch07_making_sure/12-s-summary-established-results.md",
         "together with the reason no product built from the available covariates would be.",
         "and bounds, on the covariates assembled, how much any tested model family could improve on it."),
        ("theses/a/conclusions.md", "no model built from freely available covariates recovers it,",
         "no tested model built from freely available covariates recovers it,"),
    ]),
    "C3": ("the exposure uplift rests on the assumed pattern", [
        ("pool/ch07_making_sure/11-s-exposure-weighting.md",
         "That is an uplift of {{claim:exposure.uplift_pct}} per cent over the area mean, and any health statement "
         "should use the weighted figure.",
         "That is an uplift of {{claim:exposure.uplift_pct}} per cent over the area mean "
         "({{claim:kap.k0.expo_uplift}} to {{claim:kap.k45.expo_uplift}} per cent across the tested confinement "
         "strengths); it rests on the assumed spatial pattern, so a health statement should report both figures."),
    ]),
    "C4": ("the gate checks values, not what a sentence says", [
        ("summary/summary.md",
         "Every value is regenerated from source at each build by a gate that refuses to build when prose and data "
         "disagree",
         "Every value is regenerated from source and checked against it at each build"),
    ]),
    "C5": ("the summary's interval sentence omits where it fails", [
        ("summary/summary.md",
         "now contains {{claim:ceaiv.held.coverage}} per cent.",
         "now contains {{claim:ceaiv.held.coverage}} per cent, though only {{claim:ceaiv.held.above35.coverage}} on "
         "episodes and {{claim:ceaiv.held.JJA.coverage}} in the south-west monsoon."),
    ]),
    "C6": ("'far better than the prior' holds for the daily cycle only", [
        ("theses/a/front.md",
         "and far better than by the free composition prior.",
         "and better than by the free composition prior."),
    ]),
    "D1": ("the December 2022 episode, checked against the held-out regulatory station", [
        ("pool/kandy/field.md",
         "reaching {{claim:kandy.episode_peak}} in the evening of the first day.",
         "reaching {{claim:kandy.episode_peak}} in the evening of the first day. The regulatory station, held out for "
         "these days, read {{claim:cea.ep2022.obs_1207}} micrograms per cubic metre on 7 December against the field's "
         "{{claim:cea.ep2022.field_1207}} at its cell, and {{claim:cea.ep2022.obs_1210}} and "
         "{{claim:cea.ep2022.obs_1211}} on 10 and 11 December against {{claim:cea.ep2022.field_1210}} and "
         "{{claim:cea.ep2022.field_1211}}: the field recognises the episode but under-states it, as the interval check "
         "of {{ref:s-interval-calibration}} leads one to expect."),
    ]),
    "D2": ("Kandy already has a regulatory station: document it and co-locate with it", [
        ("pool/ch09_what_next/01-s-measurement-priority-ordering.md",
         "**Make at least one of them reference grade, for a reason the ladder does not price.**",
         "**Document the existing regulatory station and co-locate the low-cost sensors with it, for a reason the "
         "ladder does not price.**"),
        ("theses/a/conclusions.md",
         "A reference-grade instrument among them would also settle the level and the depth of the daily cycle.",
         "The city's existing regulatory station, read daily, documented and co-located with the low-cost sensors, "
         "would also settle the level and the depth of the daily cycle."),
        ("theses/a/discussion.md",
         "A reference-grade instrument among the stations would add what no low-cost sensor can,",
         "The city's existing regulatory station, documented and co-located with the low-cost sensors, would add what "
         "no low-cost sensor can,"),
        ("summary/summary.md",
         "with one of reference grade to settle the level and the humidity correction.",
         "with the sensors co-located at the regulatory station to settle the level and the humidity correction."),
        ("src/t_tables.py", "[\"Making one of them reference grade\",",
         "[\"Documenting the existing regulatory station and co-locating the low-cost sensors with it\","),
    ]),
    "D3": ("Table 4.1's day-to-day row omits the held-out baseline verdict", [
        ("src/t_tables.py",
         "f\"{tok('cea.del.anomaly_daily_r')} within the month\",",
         "f\"{tok('cea.del.anomaly_daily_r')} within the month; on held-out days comparable to scaled CAMS \"\n"
         "            f\"({tok('ceabase.field.r')} against {tok('ceabase.cams.r')}) and no better than climatology by \"\n"
         "            \"squared error\","),
    ]),
}


def rx(old: str) -> re.Pattern:
    return re.compile(r"\s+".join(re.escape(t) for t in old.split()))


def check(ids):
    problems = []
    for i in ids:
        for rel, old, _ in ITEMS[i][1]:
            n = len(rx(old).findall((W / rel).read_text(encoding="utf-8")))
            if n != 1:
                problems.append(f"{i} {rel}: {n} matches for {old[:70]!r}")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true")
    g.add_argument("--show")
    g.add_argument("--apply")
    a = ap.parse_args()
    if a.show:
        i = a.show.upper()
        print(f"{i}: {ITEMS[i][0]}")
        for rel, old, new in ITEMS[i][1]:
            print(f"\n--- {rel}\nOLD: {' '.join(old.split())}\nNEW: {' '.join(new.split())}")
        return 0
    if not (a.check or a.apply):
        for i, (what, ps) in ITEMS.items():
            print(f"{i:4s} {len(ps):2d} edit(s)  {what}")
        return 0
    ids = list(ITEMS) if (a.check or a.apply.lower() == "all") else [x.strip().upper() for x in a.apply.split(",")]
    bad = check(ids)
    if bad:
        print("REFUSED -- these patches no longer match exactly once:\n  " + "\n  ".join(bad))
        return 1
    if a.check:
        print(f"all {sum(len(ITEMS[i][1]) for i in ids)} patches of {len(ids)} items match exactly once")
        return 0
    by_file = {}
    for i in ids:
        for rel, old, new in ITEMS[i][1]:
            by_file.setdefault(rel, []).append((old, new))
    for rel, pairs in by_file.items():
        p = W / rel
        s = p.read_text(encoding="utf-8")
        for old, new in pairs:
            s, n = rx(old).subn(lambda _m, t=new: t, s)
            assert n == 1, (rel, old[:60])
        tmp = p.with_suffix(p.suffix + ".tmp")
        tmp.write_text(s, encoding="utf-8")
        os.replace(tmp, p)
        print(f"applied {len(pairs)} edit(s) to {rel}")
    print("now rebuild, check the abstract (<= 350 words) and the summary (2 pages), and log the change in CHANGELOG_thesis.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
