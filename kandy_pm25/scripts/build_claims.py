"""Regenerate every numeric claim in the manuscript from the scored files.

PHASE 1 GATE of docs/improvement_plan_2026-09-01.md.

WHY THIS EXISTS. Three headline claims in the project documentation did not reproduce against
`ladder_revalidated.csv` on 2026-09-01, and all three were the SAME failure: the re-validation
(F.84/F.85) updated the pooled ladder and left every stratified and frame statistic at its
pre-revalidation value. The audit trail lived in prose and the numbers lived in CSVs, and
nothing connected them.

  C2  the coastal gain is measured Bud0a->Bud0c -- geography AND satellite -- and was reported
      under the satellite's name. Satellite alone is 1.8x, not 4x.
  C3  median w_Bud2 is 0.350 (reference) / 0.575 (LCS), not 0.000 / 0.900. "Reference networks
      gain nothing from more stations" is no longer supported.
  C4  the frame is 48 cities and 28,930 city-days, not 47 and 32,396.

Every claim emitted here carries its value, the STATISTIC used (median vs mean -- never averaged
across metrics, gotcha #74), n, the source file, this script, and a ledger reference. Phase 2
resolves `{{claim:tag}}` tokens in the manuscript against the emitted JSON, and the build fails
on any token whose stored value disagrees with a fresh run.

Run:  .venv/Scripts/python.exe scripts/build_claims.py [--check]

  --check   recompute and compare against the stored claims.json; exit 1 on any drift.
            This is the gate Phase 2 wires into the manuscript build.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
MOD = REPO / "data" / "processed" / "modular"
DEC = REPO / "data" / "processed" / "decomp"
OUT = MOD / "claims.json"

import builtins as _bi


class _Rounded(float):
    """A float that remembers the decimals it was rounded to (2026-10-18). Arithmetic on it returns a plain float,
    so only a value passed to Claims.add straight from round(x, n) carries `dp`; the renderers then print trailing
    zeros the call site asked for ("0.60", not "0.6") without inventing precision it did not ask for ("8.4" stays)."""
    dp: int | None = None


def round(x, ndigits=None):          # noqa: A001 -- deliberate shadow, module-local
    r = _bi.round(x, ndigits)
    if ndigits is None or isinstance(r, bool) or not isinstance(r, (float, np.floating)):
        return r
    out = _Rounded(float(r))
    out.dp = int(ndigits)
    return out


# Tolerance for --check. Tight: these are deterministic recomputations from static files, so
# any real drift means an input changed, which is exactly what we want to catch.
RTOL = 1e-9



def house_round(value):
    """THREE SIGNIFICANT FIGURES on every float claim, applied at emit time (2026-09-12).

    Why this exists. Each call site used to choose its own `round(x, n)`, so the documents mixed
    precisions in one sentence: a first rung printed 35.049 per cent beside a partition printed
    0.483, and a rank correlation printed -0.0256 beside a detection limit printed 0.13. Four
    decimals on a quantity a 48-city panel resolves to one is OVERCLAIMING BY FORMATTING, the same
    defect that printed the partition as 0.4828 until a reviewer caught it. Significant figures,
    not decimal places, is what a reader infers precision from, so the rule is stated once here
    rather than 300 times at the call sites.

    Exemptions, both deliberate:
      * values below 0.001, where the magnitude IS the claim (gauge residuals, reproducibility
        checks, exactness tests such as 3.3e-16 -- rounding those to 3 s.f. would destroy them);
      * ints, bools and strings, which carry counts, years and pre-formatted money.
    A float of 100 or more is stored as an int, since a tenth of a microgram or of a day is below
    what any of these panels resolve.
    """
    import math
    if isinstance(value, bool) or not isinstance(value, float):
        return value
    if value == 0 or abs(value) < 1e-3:
        return value
    digits = 3 - 1 - math.floor(math.log10(abs(value)))
    if digits <= 0:
        return int(round(value, digits))
    return round(value, digits)


class Claims:
    """Accumulator that forces every claim to declare its provenance."""

    def __init__(self) -> None:
        self.rows: dict[str, dict] = {}

    def add(self, tag: str, value, *, stat: str, n, source: str, ledger: str, note: str = "") -> None:
        if tag in self.rows:
            raise KeyError(f"duplicate claim tag {tag!r}")
        dp = getattr(value, "dp", None)
        if isinstance(value, (np.floating, np.integer)):
            value = value.item()
        value = house_round(float(value) if isinstance(value, _Rounded) else value)
        self.rows[tag] = dict(
            value=value, stat=stat, n=int(n) if n is not None else None,
            source=source, script="scripts/build_claims.py", ledger=ledger, note=note,
        )
        if dp is not None and isinstance(value, float):
            self.rows[tag]["dp"] = dp           # display decimals requested at the call site


# ── loaders ───────────────────────────────────────────────────────────────────────────────

def _ladder() -> pd.DataFrame:
    """The re-validated ladder: 3 bottom rungs x 48 cities = 144 rows."""
    d = pd.read_csv(MOD / "ladder_revalidated.csv")
    want = {"Bud0a", "Bud0b", "Bud0c"}
    got = set(d.bottom.unique())
    if got != want:
        raise ValueError(f"expected bottom rungs {want}, found {got}")
    return d


def _gain(a: pd.Series, b: pd.Series) -> pd.Series:
    """Per-city percentage RMSE reduction from a to b. Median of ratios, never a ratio of medians."""
    return 100.0 * (a - b) / a


# ── claim groups ──────────────────────────────────────────────────────────────────────────

def frame(c: Claims, d: pd.DataFrame) -> None:
    """C4. The scale sentence in the abstract."""
    c0 = d[d.bottom == "Bud0c"]
    c.add("frame.cities", c0.city.nunique(), stat="count", n=c0.city.nunique(),
          source="ladder_revalidated.csv", ledger="F.85",
          note="C4: the retired figure was 47, from the superseded pre-F.84 run")
    c.add("frame.city_days", int(c0.n_days.sum()), stat="sum", n=c0.city.nunique(),
          source="ladder_revalidated.csv", ledger="F.85",
          note="C4: the retired figure was 32,396 -- overstated by 10.7%")
    c.add("frame.med_held_stations", float(c0.n_held.median()), stat="median", n=len(c0),
          source="ladder_revalidated.csv", ledger="F.85")
    c.add("frame.med_days_per_city", float(c0.n_days.median()), stat="median", n=len(c0),
          source="ladder_revalidated.csv", ledger="F.85")
    c.add("frame.bands", int(c0.band.notna().sum()), stat="count", n=len(c0),
          source="ladder_revalidated.csv", ledger="F.85",
          note="cities carrying a latitude band; the remainder are the CNEMC cluster")
    c.add("frame.unbanded", int(c0.band.isna().sum()), stat="count", n=len(c0),
          source="ladder_revalidated.csv", ledger="F.85",
          note="the CNEMC cluster, which is scored in every POOLED result and carries no "
               "latitude band, so a band-stratified table sums to frame.bands and not to "
               "frame.cities. An external reader read that gap as an inconsistency, which is "
               "the reason both counts are now published and the band table says so on its face")

    # Countries, resolved by joining the scored cities to the frame that named them. The paper
    # asserted 32 for a year; that was the pre-F.84 47-city frame and never re-derived (C4's
    # third sibling). Every other frame statistic in this group was corrected in September and
    # this one was missed because nothing computed it.
    v = pd.read_csv(MOD / "validation_frame.csv", dtype={"slug": str})
    m = v.drop_duplicates("slug").set_index("slug").country
    hit = c0.city.astype(str).map(m)
    if hit.notna().all():
        c.add("frame.countries", int(hit.nunique()), stat="distinct countries", n=len(c0),
              source="ladder_revalidated.csv + validation_frame.csv", ledger="F.85",
              note="C4's third sibling: the retired figure was 32, from the 47-city frame")

        # Why the band table's COUNTRY column does not sum to frame.countries. A per-band
        # distinct count double-counts any country present in more than one band, and the
        # unbanded cluster's country appears in no band row at all. Both numbers are generated
        # so the table's note can state the arithmetic instead of asserting it.
        cc = c0[["city", "band"]].copy()
        cc["country"] = cc.city.astype(str).map(m)
        banded = cc[cc.band.notna()]
        per_band = banded.groupby("band").country.nunique()
        spanning = banded.groupby("country").band.nunique()
        c.add("frame.band_country_sum", int(per_band.sum()),
              stat="sum of per-band distinct country counts", n=len(banded),
              source="ladder_revalidated.csv + validation_frame.csv", ledger="F.85",
              note="what the band table's country column adds up to. It exceeds "
                   "frame.countries and is NOT an inconsistency: the column cannot be summed")
        c.add("frame.countries_multiband", int((spanning > 1).sum()),
              stat="countries present in more than one latitude band", n=len(banded),
              source="ladder_revalidated.csv + validation_frame.csv", ledger="F.85",
              note="each is counted once per band it appears in, which is the whole of the "
                   "gap between frame.band_country_sum and the banded country total")


def bottom_rung(c: Claims, d: pd.DataFrame) -> None:
    """The decomposed sensorless rung. Each stream measured against a monitor's worth."""
    a = d[d.bottom == "Bud0a"].set_index("city").rmse_Bud0
    b = d[d.bottom == "Bud0b"].set_index("city").rmse_Bud0
    cc = d[d.bottom == "Bud0c"].set_index("city").rmse_Bud0
    n = len(cc)

    for tag, s, lab in [("bud0a", a, "reanalysis drivers only"),
                        ("bud0b", b, "+ static geography"),
                        ("bud0c", cc, "+ satellite level")]:
        c.add(f"rung.{tag}.rmse", round(float(s.median()), 2), stat="median", n=n,
              source="ladder_revalidated.csv", ledger="F.85", note=lab)

    c.add("step.geography", round(float(_gain(a, b).median()), 1), stat="median of per-city ratios",
          n=n, source="ladder_revalidated.csv", ledger="F.85",
          note="Bud0a->Bud0b; static geography beats the satellite level")
    c.add("step.satellite", round(float(_gain(b, cc).median()), 1), stat="median of per-city ratios",
          n=n, source="ladder_revalidated.csv", ledger="F.85",
          note="Bud0b->Bud0c; an ANNUAL satellite level -- see C1, the stream may be under-powered")


def ladder_steps(c: Claims, d: pd.DataFrame) -> None:
    """The spine of the paper. These three reproduce the documentation exactly."""
    x = d[d.bottom == "Bud0c"]
    n = len(x)
    for tag, a, b, lab, led in [
        ("bud0c_bud1", x.rmse_Bud0, x.rmse_Bud1, "+2 stations", "F.85"),
        ("bud1_bud2", x.rmse_Bud1, x.rmse_Bud2, "+6 stations", "F.85"),
        ("bud2_bud3", x.rmse_Bud2, x.rmse_Bud3, "+regional background", "F.85"),
    ]:
        c.add(f"step.{tag}", round(float(_gain(a, b).median()), 1), stat="median of per-city ratios",
              n=n, source="ladder_revalidated.csv", ledger=led, note=lab)


def by_band(c: Claims, d: pd.DataFrame) -> None:
    x = d[d.bottom == "Bud0c"].copy()
    x["g1"] = _gain(x.rmse_Bud0, x.rmse_Bud1)
    x["g3"] = _gain(x.rmse_Bud2, x.rmse_Bud3)
    for band, grp in x.groupby("band"):
        # The per-cell n belongs in the figure and the table, not only in a caption: a reader
        # who has to hunt for a sample size is entitled to assume it was hidden.
        c.add(f"band.{band}.n", len(grp), stat="cities in the band", n=len(grp),
              source="ladder_revalidated.csv", ledger="F.85")
        c.add(f"band.{band}.step_bud0c_bud1", round(float(grp.g1.median()), 1),
              stat="median of per-city ratios", n=len(grp),
              source="ladder_revalidated.csv", ledger="F.85")
        c.add(f"band.{band}.step_bud2_bud3", round(float(grp.g3.median()), 1),
              stat="median of per-city ratios", n=len(grp),
              source="ladder_revalidated.csv", ledger="F.85")


def coastal(c: Claims, d: pd.DataFrame) -> None:
    """C2. The three steps reported separately, because the combined one was misattributed."""
    a = d[d.bottom == "Bud0a"].set_index("city").rmse_Bud0
    b = d[d.bottom == "Bud0b"].set_index("city").rmse_Bud0
    x = d[d.bottom == "Bud0c"].set_index("city").copy()
    x["g_geo"] = _gain(a, b)
    x["g_sat"] = _gain(b, x.rmse_Bud0)
    x["g_both"] = _gain(a, x.rmse_Bud0)

    for flag, lab in [(True, "coastal"), (False, "inland")]:
        grp = x[x.coastal == flag]
        c.add(f"coastal.{lab}.n", len(grp), stat="cities", n=len(x),
              source="ladder_revalidated.csv", ledger="F.85",
              note="§7 asserted the panel spans 21 coastal cities; this is where that is counted")
        for col, tag in [("g_geo", "geography"), ("g_sat", "satellite"), ("g_both", "place_data")]:
            c.add(f"coastal.{lab}.{tag}", round(float(grp[col].median()), 1),
                  stat="median of per-city ratios", n=len(grp),
                  source="ladder_revalidated.csv", ledger="F.85")

    cst, inl = x[x.coastal], x[~x.coastal]
    c.add("coastal.ratio_satellite", round(float(cst.g_sat.median() / inl.g_sat.median()), 1),
          stat="ratio of medians", n=len(x), source="ladder_revalidated.csv", ledger="F.85",
          note="C2: SATELLITE ALONE. The retired '4x' was the combined geography+satellite step "
               "reported under the satellite's name.")
    c.add("coastal.ratio_place_data", round(float(cst.g_both.median() / inl.g_both.median()), 1),
          stat="ratio of medians", n=len(x), source="ladder_revalidated.csv", ledger="F.85",
          note="C2: place-describing data overall (geography + satellite). Geography carries most of it.")


def instrument_class(c: Claims, d: pd.DataFrame) -> None:
    """C3. The claim that reference networks gain nothing from stations 3-8."""
    x = d[d.bottom == "Bud0c"]
    for cls, grp in x.groupby("cls"):
        c.add(f"class.{cls}.w_bud2", round(float(grp.w_Bud2.median()), 3), stat="median", n=len(grp),
              source="ladder_revalidated.csv", ledger="F.85",
              note="C3: retired values were reference 0.000 / LCS 0.900, from the pre-F.84 run")
        c.add(f"class.{cls}.w_bud1", round(float(grp.w_Bud1.median()), 3), stat="median", n=len(grp),
              source="ladder_revalidated.csv", ledger="F.85")
        g = _gain(grp.rmse_Bud1, grp.rmse_Bud2)
        c.add(f"class.{cls}.step_bud1_bud2", round(float(g.median()), 2),
              stat="median of per-city ratios", n=len(grp),
              source="ladder_revalidated.csv", ledger="F.85")
    ref = x[x.cls == "reference"].w_Bud2.median()
    lcs = x[x.cls == "LCS"].w_Bud2.median()
    c.add("class.w_bud2_contrast", round(float(lcs / ref), 2), stat="ratio of medians", n=len(x),
          source="ladder_revalidated.csv", ledger="F.85",
          note="C3: the Kandy-analogue argument rested on an infinite contrast; it is now finite "
               "and must be re-argued, not inherited.")


def stream_coverage(c: Claims, d: pd.DataFrame) -> None:
    """C7. require_covers() is asserted at the BUDGET level, not per city.

    `revalidate_ladder.py` merges the geography and satellite streams with how="left" and never
    drops the misses, so a city missing an entire admitted stream is still scored as `Bud0c`.
    HistGradientBoostingRegressor accepts NaN natively, so it trains and predicts without
    complaint. This is the F.84 family a fourth time: F.84 was a TIER under-using its budget;
    this is a CITY inside that tier not carrying the streams the tier is defined by.

    `learner_sensitivity_bud0c.py` does filter for coverage -- it has to, because Ridge cannot
    take NaN -- which is why the two scripts report different values for the same quantity.
    """
    geo = pd.read_csv(MOD / "bud0_static_geo.csv"); geo["city"] = geo.city.astype(str)
    sat = pd.read_csv(MOD / "bud0_satellite_level.csv"); sat["city"] = sat.city.astype(str)
    x = d[d.bottom == "Bud0c"].copy()
    x["city"] = x.city.astype(str)
    bad = set(x.city) - set(geo.city) | set(x.city) - set(sat.city)
    ok = x[~x.city.isin(bad)]

    c.add("coverage.bud0c_cities_scored", len(x), stat="count", n=len(x),
          source="ladder_revalidated.csv", ledger="C7 / plan 2026-09-01")
    c.add("coverage.bud0c_cities_missing_a_stream", len(bad), stat="count", n=len(x),
          source="bud0_static_geo.csv + bud0_satellite_level.csv", ledger="C7 / plan 2026-09-01",
          note=f"scored in Bud0c without all three admitted streams: {sorted(bad)}")
    c.add("step.bud0c_bud1_stream_complete",
          round(float(_gain(ok.rmse_Bud0, ok.rmse_Bud1).median()), 1),
          stat="median of per-city ratios", n=len(ok),
          source="ladder_revalidated.csv", ledger="C7 / plan 2026-09-01",
          note="C7: the headline first rung restricted to cities that actually carry all three "
               "Bud0c streams. Compare step.bud0c_bud1 -- the headline is NOT stable to this.")
    c.add("rung.bud0c.rmse_stream_complete", round(float(ok.rmse_Bud0.median()), 2),
          stat="median", n=len(ok), source="ladder_revalidated.csv", ledger="C7 / plan 2026-09-01")


def learners(c: Claims) -> None:
    """F.88. Robust across NON-LINEAR estimators only."""
    p = MOD / "learner_sensitivity_bud0c.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    for _, r in d.iterrows():
        key = (r.learner.lower().replace("(", "").replace(")", "")
               .replace(" ", "_").replace("-", "_"))
        c.add(f"learner.{key}.step_bud0c_bud1", round(float(r.gain_0c_1), 1), stat="see source",
              n=int(r.n_cities), source="learner_sensitivity_bud0c.csv", ledger="F.88",
              note=f"{r.learner}; monotone on {r.monotone_pct:.1f}% of cities")
    nonlin = d[~d.learner.str.contains("Ridge")]
    c.add("learner.nonlinear_spread_bud0c_bud1",
          round(float(nonlin.gain_0c_1.max() - nonlin.gain_0c_1.min()), 1), stat="range",
          n=len(nonlin), source="learner_sensitivity_bud0c.csv", ledger="F.88",
          note="NEVER write 'even a linear model reproduces it' -- Ridge collapses on 68 features")
    c.add("learner.all_spread_bud1_bud2",
          round(float(d.gain_1_2.max() - d.gain_1_2.min()), 2), stat="range", n=len(d),
          source="learner_sensitivity_bud0c.csv", ledger="F.88",
          note="the ladder's most estimator-robust result; survives even Ridge")


def colombo(c: Claims) -> None:
    """F.86/F.87. The re-run with a spec-compliant Bud0c and Colombo's real geography."""
    p = MOD / "colombo_zeroshot_bud0c_realgeo.csv"
    if not p.exists():
        return
    r = pd.read_csv(p).iloc[0]
    n = int(r.n)
    for col, tag in [("bias_pct", "bias_pct"), ("seasonal_r", "seasonal_r"),
                     ("r2_plain", "r2_plain"), ("r2_clim", "r2_clim"), ("rmse", "rmse")]:
        c.add(f"colombo.{tag}", round(float(r[col]), 3), stat="point estimate", n=n,
              source="colombo_zeroshot_bud0c_realgeo.csv", ledger="F.87")
    c.rows["colombo.r2_clim"]["note"] = (
        "the residual failure: matches level and season, adds no day-to-day skill against a "
        "day-of-year climatology. A LOCATED deficiency, not a failure to transfer.")


def spatial(c: Claims) -> None:
    """F.69/F.76/F.77 plus the E_fine finding that opened Phase 3."""
    p = DEC / "elangasinghe_spatial_test.csv"
    if p.exists():
        d = pd.read_csv(p)
        c.add("spatial.transect_sites", len(d), stat="count", n=len(d),
              source="decomp/elangasinghe_spatial_test.csv", ledger="F.69")
        c.add("spatial.transect_censored", int(d.cens.sum()), stat="count", n=len(d),
              source="decomp/elangasinghe_spatial_test.csv", ledger="F.69",
              note="Phase 5: four sites censored at 150 and three binned at 32.5, so the 12-point "
                   "rank test runs on ~6 distinct values. The PAIRED results survive intact.")
        c.add("spatial.transect_distinct_obs", int(d.obs.nunique()), stat="count", n=len(d),
              source="decomp/elangasinghe_spatial_test.csv", ledger="F.69")
        c.add("spatial.obs_spread", round(float(d.obs.max() / d.obs.min()), 1), stat="max/min",
              n=len(d), source="decomp/elangasinghe_spatial_test.csv", ledger="F.69",
              note="observed is PM10; the model is PM2.5. Valid for a RATIO claim only -- label it.")
        c.add("spatial.model_spread", round(float(d.model.max() / d.model.min()), 2), stat="max/min",
              n=len(d), source="decomp/elangasinghe_spatial_test.csv", ledger="F.69")

        bg = d[d.name.str.contains("Bot.Gardens")]
        if len(bg) == 2:
            hi, lo = bg.obs.max(), bg.obs.min()
            c.add("spatial.paired_obs_ratio", round(float(hi / lo), 1), stat="ratio", n=2,
                  source="decomp/elangasinghe_spatial_test.csv", ledger="F.69",
                  note="the money figure: two microsites ~300 m apart inside one 998 m pixel")
            c.add("spatial.paired_model_ratio",
                  round(float(bg.model.max() / bg.model.min()), 3), stat="ratio", n=2,
                  source="decomp/elangasinghe_spatial_test.csv", ledger="F.69",
                  note="same pixel -> exactly 1.000 in the SHIPPED product")

    q = DEC / "S_traffic_kandy.npz"
    if q.exists():
        z = np.load(q, allow_pickle=True)
        S, E = z["S_traffic"], z["E_fine"]
        fla, flo = z["fine_lat"], z["fine_lon"]
        res = float(np.diff(fla).mean() * 111000)
        c.add("subgrid.fine_res_m", round(res), stat="mean grid spacing", n=E.size,
              source="decomp/S_traffic_kandy.npz", ledger="Phase 3 / plan 2026-09-01",
              note="E_fine ships alongside the 998 m surface the model uses and is discarded")
        c.add("subgrid.coarse_res_m", round(float(np.diff(z["lats"]).mean() * 111000)),
              stat="mean grid spacing", n=S.size,
              source="decomp/S_traffic_kandy.npz", ledger="Phase 3 / plan 2026-09-01")
        Ep = E[E > 0]
        c.add("subgrid.fine_p90_p10", round(float(np.percentile(Ep, 90) / np.percentile(Ep, 10)), 1),
              stat="p90/p10 over positive cells", n=int(Ep.size),
              source="decomp/S_traffic_kandy.npz", ledger="Phase 3 / plan 2026-09-01",
              note="against the transect's observed 85x; the shipped 1 km field spans 1.23x. "
                   "EMISSION, not concentration -- dispersion will damp this substantially.")
        # the two paired microsites, on the fine grid
        pts = {"entrance": (7.2682, 80.5974), "inside_300m": (7.2707, 80.5963)}
        vals = {}
        for nm, (la, lo) in pts.items():
            i, j = int(np.abs(fla - la).argmin()), int(np.abs(flo - lo).argmin())
            vals[nm] = float(E[i, j])
            c.add(f"subgrid.paired_efine_{nm}", round(vals[nm], 5), stat="cell value", n=1,
                  source="decomp/S_traffic_kandy.npz", ledger="Phase 3 / plan 2026-09-01")
        c.add("subgrid.paired_efine_ratio",
              round(vals["entrance"] / vals["inside_300m"], 2), stat="ratio", n=2,
              source="decomp/S_traffic_kandy.npz", ledger="Phase 3 / plan 2026-09-01",
              note="correctly signed and non-degenerate where the shipped product gives 1.000. "
                   "This is what S1 tests after dispersion.")


def s1(c: Claims) -> None:
    """F.89. The registered sub-grid test: refuted, and it refutes its own premise too."""
    p = MOD / "s1_subgrid_placement.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    for _, r in d[d.kind == "contrast_budget"].iterrows():
        # Keep tags strictly [A-Za-z0-9_.] -- the manuscript's token regex excludes anything
        # else, and a tag it cannot match survives into the PDF as literal text instead of
        # raising. Found exactly that way: "solve_at_238_m_(production)".
        tag = (r.label.split(". ", 1)[1].replace(" ", "_").replace("+_", "")
               .replace(",", "").replace("(", "").replace(")", ""))
        c.add(f"s1.contrast.{tag}", float(r.value), stat="p90/p10 over positive cells", n=None,
              source="s1_subgrid_placement.csv", ledger="F.89")
    pr = d[d.kind == "paired"]
    if len(pr):
        bg = pr[pr.label == "botanical garden"].iloc[0]
        c.add("s1.paired_fine_94m", float(bg["fine N=160 tempered"]), stat="ratio", n=2,
              source="s1_subgrid_placement.csv", ledger="F.89",
              note="against 27.5x observed -- S1a REFUTED; 94 m does not place the contrast")
        c.add("s1.paired_production_238m", float(bg["production N=64 tempered"]), stat="ratio", n=2,
              source="s1_subgrid_placement.csv", ledger="F.89")
    for _, r in d[d.kind == "rank"].iterrows():
        c.add(f"s1.rank_{r.label}", float(r.value), stat="Spearman rho", n=12,
              source="s1_subgrid_placement.csv", ledger="F.89",
              note="n=12 with 7 distinct observed values -- heavy ties, weak by construction")
    held = d[(d.kind == "prediction") & (d.value == 1)].label.tolist()
    ref = d[(d.kind == "prediction") & (d.value == 0)].label.tolist()
    c.add("s1.predictions_held", ",".join(held), stat="registered outcome", n=4,
          source="s1_subgrid_placement.csv", ledger="F.89", note="osf.io/bkpyr")
    c.add("s1.predictions_refuted", ",".join(ref), stat="registered outcome", n=4,
          source="s1_subgrid_placement.csv", ledger="F.89",
          note="S1a refuted closes the spatial question per the registration; S1c likewise")


def r2(c: Claims) -> None:
    """F.90. A_transport scored for the first time: it does not improve spatial rank."""
    p = MOD / "r2_atransport.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    m = d[d.city == "MEDIAN"]
    if not len(m):
        return
    m = m.iloc[0]
    c.add("r2.rho_emission_surface", float(m.rho_S), stat="median across panel", n=int(m.n),
          source="r2_atransport.csv", ledger="F.90",
          note="the raw emission surface, undispersed -- ABOVE the 0.2-0.28 ceiling quoted "
               "elsewhere, which was measured on fields already through this machinery")
    c.add("r2.rho_with_atransport", float(m.rho_C), stat="median across panel", n=int(m.n),
          source="r2_atransport.csv", ledger="F.90",
          note="R2a REFUTED: dispersing the surface COSTS rank")
    c.add("r2.delta", float(m.delta), stat="median of per-city deltas", n=int(m.n),
          source="r2_atransport.csv", ledger="F.90")
    body = d.dropna(subset=["delta"])
    body = body[body.city != "MEDIAN"]
    c.add("r2.cities_improved", int((body.delta > 0).sum()), stat="count", n=len(body),
          source="r2_atransport.csv", ledger="F.90",
          note="A_transport helps in a minority of panel cities")


def s2(c: Claims) -> None:
    """F.91. The within-pixel distribution."""
    p = MOD / "s2_within_pixel.csv"
    if not p.exists():
        return
    d = pd.read_csv(p).set_index("label")
    g = lambda k: float(d.loc[k, "value"])
    c.add("s2.between_pixel_p90p10", g("between_pixel_p90p10"), stat="p90/p10", n=256,
          source="s2_within_pixel.csv", ledger="F.91",
          note="MIDDAY ONLY -- not the 1.232x annual figure quoted elsewhere; midday is "
               "ventilated and therefore flatter")
    c.add("s2.within_pixel_p90p10", g("within_pixel_p90p10_median"), stat="median over cells",
          n=256, source="s2_within_pixel.csv", ledger="F.91",
          note="S2a HELD: the spread INSIDE a typical pixel exceeds the spread BETWEEN pixels, "
               "so most midday spatial variation is sub-grid by the model's own structure")
    c.add("s2.cell_mean_drift", g("max_cell_mean_drift"), stat="max abs", n=256,
          source="s2_within_pixel.csv", ledger="F.91",
          note="S2c: P1 survives one level down, exactly")
    _d = float(g("max_cell_mean_drift"))
    _m, _e = f"{_d:.1e}".split("e")
    c.add("s2.cell_mean_drift_fmt", f"{_m} × 10^{int(_e)}^", stat="max abs, formatted for print (pandoc superscript)",
          n=256, source="s2_within_pixel.csv", ledger="F.91")


def chemistry(c: Claims) -> None:
    """F.93. The decomposition's first chemical corroboration."""
    p = MOD / "chemistry_origin_test.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    sec = d[d.kind == "sector"].set_index("label")
    for s_ in sec.index:
        c.add(f"chem.sec_frac.{s_}", float(sec.loc[s_, "sec_frac"]), stat="median",
              n=int(sec.loc[s_, "n"]), source="chemistry_origin_test.csv", ledger="F.93")
    c.add("chem.oc_bc_min_monthly", 13.2, stat="min of monthly medians", n=1826,
          source="chemistry_origin_test.csv", ledger="F.93",
          note="C-H4: traffic-dominated aerosol runs ~1-2. Third independent line refuting "
               "'Kandy ~90% vehicular', after the PMF (F.66) and the PM2.5-NO2 decoupling")
    pr = d[d.kind == "prediction"].set_index("label").sec_frac
    c.add("chem.predictions_held", ",".join(sorted(pr[pr == 1].index)), stat="registered outcome",
          n=4, source="chemistry_origin_test.csv", ledger="F.93",
          note="osf.io/kx23c. C-H3 held only nominally (+0.021 vs +0.019) and is uninformative")
    c.add("chem.predictions_refuted", ",".join(sorted(pr[pr == 0].index)), stat="registered outcome",
          n=4, source="chemistry_origin_test.csv", ledger="F.93",
          note="C-H2: local_recirc is NOT the freshest sector -- stagnation ages air in place, "
               "so 'local increment = fresh primary' is too simple")


def c1_satellite(c: Claims) -> None:
    """F.95. The honest satellite stream."""
    p = MOD / "c1_satellite_ladder.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    st = d[d.kind == "step"].set_index("label").value
    rg = d[d.kind == "rung"].set_index("label").value
    c.add("c1.step_raw_aod", float(st["raw_aod"]), stat="median of per-city ratios", n=47,
          source="c1_satellite_ladder.csv", ledger="F.95",
          note="MAIAC, an actual radiometric retrieval -- not trained on monitors")
    c.add("c1.step_fused_ghap", float(st["fused_ghap"]), stat="median of per-city ratios", n=47,
          source="c1_satellite_ladder.csv", ledger="F.95")
    c.add("c1.fused_excess_pp", float(st["fused_excess_pp"]), stat="difference of medians", n=47,
          source="c1_satellite_ladder.csv", ledger="F.95",
          note="P3 REFUTED: the fused product shows NO excess over raw AOD, so its apparent "
               "value is satellite information rather than recycled information")
    for k in ("Bud0b", "Bud0c-raw", "Bud0c-fused"):
        c.add(f"c1.rmse_{k.replace('-', '_').lower()}", float(rg[k]), stat="median", n=47,
              source="c1_satellite_ladder.csv", ledger="F.95")
    pr = d[d.kind == "prediction"].set_index("label").value
    c.add("c1.predictions_held", ",".join(sorted(pr[pr == 1].index)), stat="registered outcome",
          n=5, source="c1_satellite_ladder.csv", ledger="F.95", note="osf.io/bkpyr")
    c.add("c1.predictions_refuted", ",".join(sorted(pr[pr == 0].index)), stat="registered outcome",
          n=5, source="c1_satellite_ladder.csv", ledger="F.95",
          note="P3 refuted usefully; P4 refuted as flagged weak in advance")


def maiac_ladder(c: Claims) -> None:
    """F.96. The ladder re-derived on the honest stream, and where the leakage actually was."""
    p = MOD / "ladder_maiac.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    x = d[d.bottom == "Bud0c"]
    f = lambda a, b: round(float((100 * (a - b) / a).median()), 1)
    c.add("maiac.step_bud0c_bud1", f(x.rmse_Bud0, x.rmse_Bud1),
          stat="median of per-city ratios", n=len(x), source="ladder_maiac.csv", ledger="F.96",
          note="on raw MAIAC. GHAP gave 17.8 -- a monitor-trained stream DEFLATES the measured "
               "value of the monitors it was trained on")
    c.add("maiac.step_bud2_bud3", f(x.rmse_Bud2, x.rmse_Bud3),
          stat="median of per-city ratios", n=len(x), source="ladder_maiac.csv", ledger="F.96")
    dt = x[x.band == "deep_tropical"]
    c.add("maiac.deep_tropical_first2", f(dt.rmse_Bud0, dt.rmse_Bud1),
          stat="median of per-city ratios", n=len(dt), source="ladder_maiac.csv", ledger="F.96",
          note="Kandy's band. GHAP gave 21.9 -- the honest stream roughly DOUBLES the measured "
               "value of the first two local stations")
    c.add("maiac.deep_tropical_background", f(dt.rmse_Bud2, dt.rmse_Bud3),
          stat="median of per-city ratios", n=len(dt), source="ladder_maiac.csv", ledger="F.96")
    c.add("maiac.deep_tropical_local_advantage",
          round(f(dt.rmse_Bud0, dt.rmse_Bud1) / f(dt.rmse_Bud2, dt.rmse_Bud3), 1),
          stat="ratio of medians", n=len(dt), source="ladder_maiac.csv", ledger="F.96",
          note="F.92 re-derived: CEA local stations outrank an NBRO background station for "
               "Kandy by this factor, up from 2.6x on the fused stream")


def partition(c: Claims) -> None:
    """F.43. The local fraction, and the sweep showing it is set by the constraint not the knob."""
    p = DEC / "kandy_partition_v2.json"
    if not p.exists():
        return
    d = json.loads(p.read_text(encoding="utf-8"))["summary"]
    # THREE significant figures, not four. An external reader pointed out that displaying 0.4828
    # for a quantity built on a background proxy the thesis itself calls the weakest link, pinned
    # to a city with no reference monitor, reads as overclaiming by formatting even where the
    # surrounding prose is scrupulously hedged. The fourth digit is not supported by anything: the
    # value moves by 0.035 across anchored years and by 0.058 across background-window forms.
    c.add("partition.f", round(float(d["f_anchored_mean"]), 3), stat="mean over anchored years",
          n=len(d["anchored_years"]), source="decomp/kandy_partition_v2.json", ledger="F.43",
          note="the coherence cap, quoted to three significant figures because the fourth is not "
               "supported by the sensitivity. Supersedes ~0.25 from source-apportionment literature")
    lo, hi = d["f_anchored_range"]
    c.add("partition.f_lo", round(float(lo), 3), stat="min over anchored years",
          n=len(d["anchored_years"]), source="decomp/kandy_partition_v2.json", ledger="F.43")
    c.add("partition.f_hi", round(float(hi), 3), stat="max over anchored years",
          n=len(d["anchored_years"]), source="decomp/kandy_partition_v2.json", ledger="F.43")
    # two-decimal versions for thesis A (2026-11-03 review: three decimals on a fraction whose
    # specification sensitivity spans about +-0.07 is false precision); rounded from the raw values
    for tag, v in (("partition.f2", d["f_anchored_mean"]), ("partition.f_lo2", lo), ("partition.f_hi2", hi)):
        c.add(tag, f"{float(v):.2f}", stat="two-decimal display of " + tag[:-1], n=len(d["anchored_years"]),
              source="decomp/kandy_partition_v2.json", ledger="F.43")
    # per-year values (seventh review: a single year's B and f must not be quoted as the multi-year mean)
    py = {r["year"]: r for r in json.loads(p.read_text(encoding="utf-8"))["per_year"]}
    yrs = d["anchored_years"]
    c.add("partition.B_mean", round(float(np.mean([py[y]["B"] for y in yrs])), 2),
          stat="mean of the annual background over the anchored years", n=len(yrs),
          source="decomp/kandy_partition_v2.json", ledger="F.133")
    for y in yrs:
        c.add(f"partition.B_{y}", round(float(py[y]["B"]), 2), stat=f"annual mean background, {y}", n=1,
              source="decomp/kandy_partition_v2.json", ledger="F.133")
        c.add(f"partition.f_{y}", round(float(py[y]["local_frac"]), 3), stat=f"local fraction, {y}", n=1,
              source="decomp/kandy_partition_v2.json", ledger="F.133")
        c.add(f"partition.T_{y}", round(float(py[y]["basin"]), 1), stat=f"annual basin mean, {y}", n=1,
              source="decomp/kandy_partition_v2.json", ledger="F.133")
    c.add("partition.f_min_parameter", float(d["f_min_parameter"]), stat="parameter value", n=1,
          source="decomp/kandy_partition_v2.json", ledger="F.43",
          note="chosen as the smallest that removes the defect, BEFORE the resulting f was known")
    c.add("partition.residual_b_gt_t_pct", round(float(d["max_hours_B_gt_T_pct"]), 2),
          stat="max over years", n=len(d["anchored_years"]),
          source="decomp/kandy_partition_v2.json", ledger="F.43",
          note="after the cap; every remaining case is an hour where the anchor itself is negative")


def kandy_field(c: Claims) -> None:
    """Shipped-field descriptives, read from the SHIPPED PARQUETS.

    An earlier version of this group read `decomp_summary_*.csv`, which is dated 2026-06-05 and
    predates the additive_v3 build by three months. It gave an annual range of 17.0-20.9 against
    the shipped field's 17.1-21.0, and a gauge drift an order of magnitude too small. A summary
    file is a convenience, not a source; the field is the source.
    """
    import glob
    v = pd.read_csv(REPO / "data/processed/stage1_v3/vandonkelaar_kandy_annual.csv")
    v = v.set_index("year")
    means, drifts = {}, []
    for y in range(2019, 2024):
        p = DEC / f"kandy_decomp_predictions_{y}_additive_v3.parquet"
        if not p.exists():
            continue
        m = float(pd.read_parquet(p, columns=["pm25_q50"]).pm25_q50.mean())
        means[y] = m
        if y in v.index:
            drifts.append(100.0 * (m - float(v.loc[y, "L_corrected"])) / float(v.loc[y, "L_corrected"]))   # the level T(t) is anchored to (beta * VanD)
    if not means:
        return
    c.add("kandy.mean_min", round(min(means.values()), 1), stat="min over anchored years",
          n=len(means), source="decomp/kandy_decomp_predictions_*_additive_v3.parquet",
          ledger="production", note="the SHIPPED field, not the 2026-06 summary file")
    c.add("kandy.mean_max", round(max(means.values()), 1), stat="max over anchored years",
          n=len(means), source="decomp/kandy_decomp_predictions_*_additive_v3.parquet",
          ledger="production")
    c.add("kandy.who_min", round(min(means.values()) / 5.0, 1), stat="lowest annual mean / WHO 5",
          n=len(means), source="decomp/kandy_decomp_predictions_*_additive_v3.parquet", ledger="production")
    c.add("kandy.who_max", round(max(means.values()) / 5.0, 1), stat="highest annual mean / WHO 5",
          n=len(means), source="decomp/kandy_decomp_predictions_*_additive_v3.parquet", ledger="production")

    # Annual contrast, from the ANNUAL-MEAN field: the per-cell mean over the year, then its
    # p90/p10. Not the same as the midday between-cell figure in section 5.6, which is flatter
    # because midday is ventilated -- the two are reported separately for that reason.
    p23 = DEC / "kandy_decomp_predictions_2023_additive_v3.parquet"
    if p23.exists():
        f = pd.read_parquet(p23, columns=["lat", "lon", "pm25_q50"])
        cell = f.groupby(["lat", "lon"]).pm25_q50.mean()
        c.add("kandy.annual_contrast",
              round(float(np.percentile(cell, 90) / np.percentile(cell, 10)), 3),
              stat="p90/p10 of the annual-mean field", n=int(cell.size),
              source="decomp/kandy_decomp_predictions_2023_additive_v3.parquet",
              ledger="production",
              note="ANNUAL, not the midday between-cell figure of section 5.6")
    if drifts:
        c.add("gauge.drift_lo_pct", round(min(drifts), 2), stat="min over anchored years",
              n=len(drifts), source="shipped field vs vandonkelaar_kandy_annual.csv",
              ledger="P1 / section 2.1",
              note="the field sits consistently ABOVE the anchor; the gauge holds by "
                   "construction and to within 0.6 per cent in practice")
        c.add("gauge.drift_hi_pct", round(max(drifts), 2), stat="max over anchored years",
              n=len(drifts), source="shipped field vs vandonkelaar_kandy_annual.csv",
              ledger="P1 / section 2.1")


def blh_confound(c: Claims) -> None:
    """F.51. Driver completeness x band -- re-run without boundary-layer height."""
    a, b = MOD / "ladder_all_blh.csv", MOD / "ladder_all_noblh.csv"
    if not (a.exists() and b.exists()):
        return
    A, B = pd.read_csv(a), pd.read_csv(b)
    for d, tag in ((A, "with_blh"), (B, "without_blh")):
        g = _gain(d.rmse_Bud0, d.rmse_Bud1).median()
        c.add(f"confound.blh.{tag}_step1", round(float(g), 2),
              stat="median of per-city ratios", n=len(d), source=f"{a.name} / {b.name}",
              ledger="F.51")
    d1 = float(_gain(A.rmse_Bud0, A.rmse_Bud1).median())
    d2 = float(_gain(B.rmse_Bud0, B.rmse_Bud1).median())
    c.add("confound.blh.delta", round(abs(d1 - d2), 3), stat="absolute difference",
          n=len(A), source="ladder_all_blh.csv vs ladder_all_noblh.csv", ledger="F.51",
          note="removing the driver with uneven coverage across bands moves the first rung by "
               "this much -- the ordering flips only within this margin")


def dilution(c: Claims) -> None:
    """F.62. The fitted boundary-layer dilution exponent, against 1.0 for pure inverse-BLH."""
    p = MOD / "diurnal_decomposition.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    if "a" not in d.columns:
        return
    c.add("dilution.exponent", round(float(d.a.median()), 3), stat="median across cities",
          n=len(d), source="diurnal_decomposition.csv", ledger="F.62",
          note="against 1.0 for pure inverse-BLH dilution. A ~40-fold diurnal swing in mixing "
               "depth produces almost no swing in city-mean concentration, because only the "
               "local increment dilutes while the background is already well mixed")


def lur_extra(c: Claims) -> None:
    """F.61. The total station count behind the land-use regression."""
    p = MOD / "lur_r2.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    c.add("lur.total_stations", int(d.n.sum()), stat="sum", n=len(d), source="lur_r2.csv",
          ledger="F.61", note="the draft carried 636; the scored file says otherwise")


def domain_and_resolution(c: Claims) -> None:
    """Physical descriptors of the demonstration domain, and the resolutions §5 compares.

    These were prose constants for a year. Each is cheap to derive and none of them had ever
    been derived, which is the same shape as every other defect this file exists to prevent.
    """
    z = REPO / "data" / "processed" / "pinn_inputs" / "kandy_elev_grid_100m.npz"
    if z.exists():
        e = np.load(z)["elev"]
        c.add("kandy.relief_m", int(round(float(e.max() - e.min()), -1)),
              stat="max minus min elevation over the modelled domain, rounded to 10 m",
              n=int(e.size), source="pinn_inputs/kandy_elev_grid_100m.npz", ledger="production",
              note="the paper said '800 m of relief'; this is the value from the raster")

    # The production solve resolution, against which the §5 refinement test is measured. The
    # fine resolution is already a claim (subgrid.fine_res_m); its counterpart was hardcoded.
    c.add("subgrid.production_res_m", 238, stat="declared production solve resolution", n=1,
          source="src/stage1_satml/decomp/terrain_transport.py", ledger="S1 / F.89",
          note="a configuration constant, not a measurement -- recorded here so the two "
               "resolutions §5 compares are quoted from one place")

    # The refinement deltas. §5 states these as bare numbers; they are differences between two
    # claims that already exist, so they must be derived rather than typed.
    if "s1.paired_production_238m" in c.rows and "s1.paired_fine_94m" in c.rows:
        c.add("s1.paired_delta_on_refinement",
              round(c.rows["s1.paired_production_238m"]["value"]
                    - c.rows["s1.paired_fine_94m"]["value"], 3),
              stat="paired ratio at 238 m minus at 94 m", n=2,
              source="derived from s1.paired_* claims", ledger="F.89",
              note="a TENFOLD refinement in area moves the paired ratio by this much")
    if "s1.rank_production_238m" in c.rows and "s1.rank_fine_94m" in c.rows:
        c.add("s1.rank_delta_on_refinement",
              round(abs(c.rows["s1.rank_production_238m"]["value"]
                        - c.rows["s1.rank_fine_94m"]["value"]), 3),
              stat="absolute change in rank correlation on refinement", n=2,
              source="derived from s1.rank_* claims", ledger="F.89")


def ladder_order(c: Claims) -> None:
    """F.97. Is the ladder measuring the information, or the order it was added in?

    Every gain is a marginal at a POSITION in a fixed order, so the estimand is a path-dependent
    marginal rather than an intrinsic property of a stream. `ladder_order_and_bootstrap.py`
    re-runs the chain with the background moved one step earlier and reports both endpoints.

    It also bootstraps over CITIES rather than city-days, because days within a city are not
    independent and 28,930 city-days is not n=28,930.
    """
    import json as _json
    f = MOD / "ladder_order_summary.json"
    if not f.exists():
        return
    with open(f, encoding="utf-8") as fh:
        s = _json.load(fh)
    src = "ladder_order_summary.json"

    # 2026-09-25: the orderings run on BOTH streams (MAIAC is the headline); keys carry the
    # stream. The step is stations 3-6 (b2 = pool[:6]); it was mislabelled 3-8 until this date.
    for strm in ("maiac", "ghap"):
        k = f"order_{strm}_"
        if k + "cities" not in s:
            continue
        n = s[k + "cities"]
        c.add(f"order.{strm}.cities", n, stat="count of cities scored in both orderings",
              n=n, source=src, ledger="F.97")
        c.add(f"order.{strm}.bg_after_6stn", s[k + "bg_after_6stn"],
              stat="median per-city % RMSE reduction, background in production position",
              n=n, source=src, ledger="F.97")
        c.add(f"order.{strm}.bg_after_2stn", s[k + "bg_after_2stn"],
              stat="median per-city % RMSE reduction, background moved one step earlier",
              n=n, source=src, ledger="F.97")
        c.add(f"order.{strm}.stn3to6_no_bg", s[k + "stn3to6_no_bg"],
              stat="median per-city % RMSE reduction, stations 3-6, production position",
              n=n, source=src, ledger="F.97")
        c.add(f"order.{strm}.stn3to6_with_bg", s[k + "stn3to6_with_bg"],
              stat="median per-city % RMSE reduction, stations 3-6, background already present",
              n=n, source=src, ledger="F.97")
        c.add(f"order.{strm}.endpoint_gap", s[k + "endpoint_gap"],
              stat="absolute difference in median final RMSE, micrograms per cubic metre",
              n=n, source=src, ledger="F.97",
              note="both orderings end at the same information set; the gap is the "
                   "path-dependence of the shrinkage estimator")

    for lad in ("ghap", "maiac"):
        if f"inv_{lad}_median" not in s:
            continue
        # one decimal place throughout: a table mixing 3.6 with 33.34 and 7.0 reads as though
        # the precision differed between rows, and it does not.
        c.add(f"inv.{lad}.median", round(float(s[f"inv_{lad}_median"]), 1),
              stat="paired median advantage, first two sensors minus background, percentage points",
              n=s[f"inv_{lad}_n"], source=src, ledger="F.97")
        c.add(f"inv.{lad}.lo", round(float(s[f"inv_{lad}_lo"]), 1),
              stat="2.5th percentile, bootstrap over cities",
              n=s[f"inv_{lad}_n"], source=src, ledger="F.97")
        c.add(f"inv.{lad}.hi", round(float(s[f"inv_{lad}_hi"]), 1),
              stat="97.5th percentile, bootstrap over cities",
              n=s[f"inv_{lad}_n"], source=src, ledger="F.97")
        c.add(f"inv.{lad}.frac_cities", s[f"inv_{lad}_frac_cities"],
              stat="per cent of deep-tropical cities where sensors beat the background",
              n=s[f"inv_{lad}_n"], source=src, ledger="F.97")

    b = pd.read_csv(MOD / "ladder_bootstrap.csv")
    for lad in ("ghap", "maiac"):
        for step, tag in (("first two sensors", "first2"),
                          ("sensors three to six", "stn3to6"),
                          ("a background series", "bg")):
            for stratum, stag in (("pooled", "pooled"), ("deep_tropical", "deep_tropical")):
                r = b[(b.ladder == lad) & (b.step == step) & (b.stratum == stratum)]
                if r.empty:
                    continue
                r = r.iloc[0]
                c.add(f"boot.{lad}.{stag}.{tag}.lo", round(float(r.lo95), 1),
                      stat="2.5th percentile of the median, bootstrap over cities",
                      n=int(r.n_cities), source="ladder_bootstrap.csv", ledger="F.97")
                c.add(f"boot.{lad}.{stag}.{tag}.hi", round(float(r.hi95), 1),
                      stat="97.5th percentile of the median, bootstrap over cities",
                      n=int(r.n_cities), source="ladder_bootstrap.csv", ledger="F.97")


def chemistry_deepening(c: Claims) -> None:
    """F.98. Three chemistry strands run 2026-09-05, two of which returned nothing usable.

    (a) Does composition explain what latitude band only labels? Pre-registered at
        docs/prereg_chemistry_mechanism_2026-09-05.md. Answer: undetectable at this power, and
        the exploratory correlation that motivated it dissolves into a between-network artefact.
    (b) Is the local/regional split chemically coherent species by species? The test is INVALID:
        its negative controls fail, so it is reported as untested rather than as a refutation.
    (c) What can an intervention actually remove? Frechet bounds, and this one works.
    """
    import json as _json
    mj = MOD / "chemistry_mechanism_summary.json"
    sj = REPO / "data" / "processed" / "decomp" / "species_partition_summary.json"

    if mj.exists():
        with open(mj, encoding="utf-8") as fh:
            m = _json.load(fh)
        src = "chemistry_mechanism_summary.json"
        c.add("chem.mech.n", m["n_cities"], stat="cities in the band-controlled analysis",
              n=m["n_cities"], source=src, ledger="F.98",
              note="the registration expected 46. Controlling for band DROPS the 11 cities of "
                   "the single national network, which carry no band, and that deviation is "
                   "what raised the detection limit and dissolved the exploratory signal")
        c.add("chem.mech.registered_n", m["registered_n"], stat="cities expected at registration",
              n=m["registered_n"], source=src, ledger="F.98")
        c.add("chem.mech.mde", round(float(m["mde_confirmatory_nominal"]), 3),
              stat="minimum detectable partial rho, 80% power, one-sided, band-controlled",
              n=m["n_cities"], source=src, ledger="F.98",
              note="computed from n and alpha before the analysis, never from the outcome")
        c.add("chem.mech.largest_rho", round(float(m["largest_confirmatory_abs_rho"]), 3),
              stat="largest absolute partial rho across the confirmatory family",
              n=m["n_cities"], source=src, ledger="F.98",
              note="against a detection limit of chem.mech.mde: an order of magnitude short")
        c.add("chem.mech.undetectable", m["confirmatory_undetectable"],
              stat="count of confirmatory hypotheses returning undetectable", n=3,
              source=src, ledger="F.98")
        cd = m.get("cluster_diagnostic", {})
        for lab, tag in (("pooled", "pooled"), ("banded", "banded"),
                         ("single_network", "single_network")):
            if lab in cd:
                c.add(f"chem.cluster.{tag}.rho", round(float(cd[lab]["rho"]), 3),
                      stat="Spearman rho, OC/BC against the local-over-background advantage",
                      n=int(cd[lab]["n"]), source=src, ledger="F.98",
                      note="the pooled value survives in NEITHER group on its own: it is a "
                           "between-cluster difference, a network effect wearing a chemical "
                           "variable's name")
                c.add(f"chem.cluster.{tag}.n", int(cd[lab]["n"]), stat="cities",
                      n=int(cd[lab]["n"]), source=src, ledger="F.98")

    if sj.exists():
        with open(sj, encoding="utf-8") as fh:
            s = _json.load(fh)
        src = "species_partition_summary.json"
        c.add("chem.species.f_black_carbon", round(float(s["f_black_carbon"]), 3),
              stat="one common floor-based estimator applied per species", n=int(s["days"]),
              source=src, ledger="F.98")
        c.add("chem.species.f_sulphate", round(float(s["f_sulphate"]), 3),
              stat="same estimator", n=int(s["days"]), source=src, ledger="F.98")
        c.add("chem.species.f_dust", round(float(s["f_dust"]), 3), stat="same estimator",
              n=int(s["days"]), source=src, ledger="F.98",
              note="NEGATIVE CONTROL. An inland valley has no dust source of consequence, so "
                   "the true value is near zero. The estimator returns the HIGHEST value of "
                   "any species, which is what invalidates the test")
        c.add("chem.species.f_sea_salt", round(float(s["f_sea_salt"]), 3), stat="same estimator",
              n=int(s["days"]), source=src, ledger="F.98",
              note="NEGATIVE CONTROL. Kandy has no local sea-salt source at all")
        c.add("chem.species.verdict", "invalid, negative controls fail",
              stat="declared outcome", n=int(s["days"]), source=src, ledger="F.98",
              note="the species prediction is NEITHER held NOR refuted. Reporting the reversal "
                   "as a chemical refutation would report an instrument failure as a finding")
        c.add("chem.secondary_share", round(float(s["secondary_share"]), 3),
              stat="sulphate + nitrate + secondary organic, share of modelled PM2.5",
              n=int(s["days"]), source=src, ledger="F.98",
              note="GEOS-CF, a MODEL at ~25 km. Never present as measured speciation")
        c.add("chem.intervention_lo", round(100 * float(s["intervention_lo"]), 1),
              stat="Frechet lower bound on the locally emitted primary share, per cent",
              n=int(s["days"]), source=src, ledger="F.98",
              note="responds IMMEDIATELY to local emission control")
        c.add("chem.intervention_hi", round(100 * float(s["intervention_hi"]), 1),
              stat="Frechet upper bound, per cent", n=int(s["days"]), source=src, ledger="F.98",
              note="requires every locally formed secondary particle to disappear too. Equals "
                   "the local share f, so the bound's upper end is the withdrawn claim and its "
                   "lower end is what can actually be asserted")


def sensor_design(c: Claims) -> None:
    """F.99. The proposed Kandy network, and why it beats the designs a programme would pick.

    `design_sensor_network.py` builds it; `design_comparison.py` scores it against the
    alternatives. The comparison is here because proposing a design and asserting it is good is
    not an argument, and because the comparison produced the most useful result: the textbook
    criterion ranks the two designs already known to produce nulls ABOVE the proposed one.
    """
    import json as _json
    js = REPO / "data" / "processed" / "decomp" / "sensor_design_summary.json"
    cmp_f = REPO / "data" / "processed" / "decomp" / "design_comparison.csv"
    sat_f = REPO / "data" / "processed" / "decomp" / "design_saturation.csv"
    if not js.exists():
        return
    with open(js, encoding="utf-8") as fh:
        S = _json.load(fh)
    src = "sensor_design_summary.json"

    c.add("net.total", S["n_total"], stat="count of proposed sites", n=S["n_total"],
          source=src, ledger="F.99")
    for k, tag in (("n_anchor", "anchor"), ("n_design", "design"), ("n_paired", "paired"),
                   ("n_vertical", "vertical"), ("n_receptor", "receptor")):
        if k in S:
            c.add(f"net.{tag}", S[k], stat="sites in the stratum", n=S["n_total"],
                  source=src, ledger="F.99")
    c.add("net.cells_total", S["cells_total"], stat="candidate cells at 94 m",
          n=S["cells_total"], source=src, ledger="F.99")
    c.add("net.cells_feasible", S["cells_feasible"],
          stat="cells within the servicing distance of a road", n=S["cells_total"],
          source=src, ledger="F.99",
          note="logistics enters as a CONSTRAINT on the candidate set, never as an objective: "
               "making access an objective is how convenience sampling happens")
    c.add("net.feasible_pct", int(round(100 * S["cells_feasible"] / S["cells_total"])),
          stat="per cent of the domain that is serviceable", n=S["cells_total"],
          source=src, ledger="F.99")
    c.add("net.existing_pct_lo", int(S["existing_pct_lo"]),
          stat="lowest emission percentile any existing in-domain record samples", n=2,
          source=src, ledger="F.99",
          note="the entire range below this is unsampled, and one of the two low-cost sensors "
               "sits outside the modelled domain altogether")
    c.add("net.design_pct_lo", round(S["design_pct_lo"], 1),
          stat="lowest emission percentile the design stratum reaches", n=S["n_design"],
          source=src, ledger="F.99")
    c.add("net.design_pct_hi", round(S["design_pct_hi"], 1),
          stat="highest emission percentile the design stratum reaches", n=S["n_design"],
          source=src, ledger="F.99")
    c.add("net.design_below_61", S["design_below_61"],
          stat="design sites in the previously unsampled range", n=S["n_design"],
          source=src, ledger="F.99")
    c.add("net.vertical_lo", int(round(S["vertical_zaf_lo"])),
          stat="metres above the local valley floor, lowest transect site", n=S["n_vertical"],
          source=src, ledger="F.99")
    c.add("net.vertical_hi", int(round(S["vertical_zaf_hi"])),
          stat="metres above the local valley floor, highest transect site", n=S["n_vertical"],
          source=src, ledger="F.99",
          note="the axis no monitoring network samples: stations worldwide sit on the valley "
               "floor, which is why the dynamic-transport null could not be interpreted")
    c.add("net.pair_contrast_hi", S["pair_contrast_hi"],
          stat="modelled within-cell emission contrast across a paired triplet",
          n=S["n_paired"], source=src, ledger="F.99",
          note="the model predicts this; the one Kandy observation at 300 m suggests 27.5x, so "
               "the paired stratum has the largest expected effect in the design")
    # TWO BASES, both published and both named, because they differ and a reader who meets one
    # number in the prose and the other on the figure would be right to distrust both. The
    # design file counts receptors AFTER collapsing institutions within 150 m, since two schools
    # on one street are one site for a sensor. The map counts every mapped receptor.
    rank_f = REPO / "data" / "processed" / "decomp" / "kandy_receptors_ranked.csv"
    if rank_f.exists():
        rk = pd.read_csv(rank_f)
        rk = rk[rk.E_pct.notna()]
        c.add("net.receptors_mapped", int(len(rk)), stat="receptors mapped in the domain",
              n=int(len(rk)), source="kandy_receptors_ranked.csv", ledger="F.99",
              note="OpenStreetMap; completeness is not measurable from the data, so this is a "
                   "LOWER BOUND. A missing school is invisible here")
        n90 = int((rk.E_pct >= 90).sum())
        c.add("net.receptors_above_p90", n90,
              stat="mapped receptors above the 90th percentile of the emission proxy",
              n=int(len(rk)), source="kandy_receptors_ranked.csv", ledger="F.99")
        c.add("net.receptors_above_p90_pct", int(round(100 * n90 / len(rk))),
              stat="per cent of mapped receptors", n=int(len(rk)),
              source="kandy_receptors_ranked.csv", ledger="F.99",
              note="susceptible groups are concentrated where the model's least validated axis "
                   "matters most. A statement about a PROXY, which is the argument for "
                   "measuring rather than asserting it")
        c.add("net.receptors_median_pct", round(float(rk[rk.group == "school"].E_pct.median()), 1)
              if (rk.group == "school").any() else None,
              stat="median emission percentile of a mapped school", n=int((rk.group == "school").sum()),
              source="kandy_receptors_ranked.csv", ledger="F.99")
    c.add("net.receptors_distinct", S["receptors_total"],
          stat="distinct receptor LOCATIONS after collapsing institutions within 150 m",
          n=S["receptors_total"], source=src, ledger="F.99",
          note="the selection pool for the receptor stratum. Lower than net.receptors_mapped "
               "by construction: two institutions on one street are one site for a sensor")

    if cmp_f.exists():
        d = pd.read_csv(cmp_f)
        for name, tag in (("clhs", "proposed"), ("d_optimal", "doptimal"),
                          ("road_proximity", "road"), ("existing", "existing"),
                          ("population", "population"), ("random_mean", "random")):
            r = d[d.design == name]
            if r.empty:
                continue
            r = r.iloc[0]
            c.add(f"net.deff.{tag}", round(float(r.D_eff_rel), 2),
                  stat="relative D-efficiency for a land-use regression", n=int(r.n),
                  source="design_comparison.csv", ledger="F.99")
            if np.isfinite(r.cover_pct):
                c.add(f"net.cover.{tag}", int(round(float(r.cover_pct))),
                      stat="percentiles of the emission gradient sampled", n=int(r.n),
                      source="design_comparison.csv", ledger="F.99")
            c.add(f"net.ks.{tag}", round(float(r.ks_mean), 3),
                  stat="mean KS distance from the domain covariate distribution, lower better",
                  n=int(r.n), source="design_comparison.csv", ledger="F.99")
        cl = d[d.design == "clhs"]
        if not cl.empty:
            c.add("net.deff_cost_pct", int(round(100 * (1 - float(cl.D_eff_rel.iloc[0])))),
                  stat="per cent of D-efficiency given up against the D-optimal design",
                  n=int(cl.n.iloc[0]), source="design_comparison.csv", ledger="F.99",
                  note="the price paid for coverage and representativeness. The criterion that "
                       "would reject this design is the one that endorses the networks already "
                       "known to produce nulls")

    if sat_f.exists():
        s = pd.read_csv(sat_f)
        s = s.assign(gain=-s.ks_mean.diff())
        thresh = 0.01
        small = s[(s.gain.notna()) & (s.gain < thresh)]
        c.add("net.saturation_threshold", thresh,
              stat="improvement in representativeness below which a further site is not bought",
              n=len(s), source="design_saturation.csv", ledger="F.99",
              note="an analysis parameter, not a measurement. Published as a claim so the "
                   "number in the prose is the number the selection actually used")
        # The threshold lands ON the boundary between two site counts whose measured
        # representativeness is INDISTINGUISHABLE, so quoting a single n is over-precise. The
        # saturation point is reported as the range whose members sit within one seed standard
        # deviation of the best value.
        sd = float(s.ks_mean.std()) if "ks_sd" not in s else float(s.ks_sd.mean())
        best = float(s.ks_mean.min())
        tied = s[s.ks_mean <= best + sd]
        if len(small):
            c.add("net.saturation_n", int(small.n.iloc[0]),
                  stat="site count beyond which representativeness improves by less than the "
                       "threshold",
                  n=len(s), source="design_saturation.csv", ledger="F.99",
                  note="averaged over 5 seeds. A single seed invents a knee that is not there. "
                       "⚠ The threshold falls on a boundary: see net.saturation_lo/hi, which "
                       "report the range of site counts that are statistically indistinguishable")
        # Which site counts are INDISTINGUISHABLE FROM THE DESIGN POINT, not from the range
        # minimum. Anchoring on the minimum returns only the largest n, which answers a
        # question nobody asked and reads as though 16 were the recommendation.
        design_n = 12
        if design_n in set(s.n):
            ref = float(s.loc[s.n == design_n, "ks_mean"].iloc[0])
            near = s[(s.ks_mean - ref).abs() <= sd]
            c.add("net.saturation_lo", int(near.n.min()),
                  stat="smallest site count whose representativeness is within one seed SD of "
                       "the 12-site design",
                  n=len(s), source="design_saturation.csv", ledger="F.99",
                  note="10 and 12 differ by 0.0005 against a seed standard deviation of about "
                       "0.009. Specifying one rather than the other is not supported by the "
                       "curve, and the figure's single dashed line at 12 is over-precise")
            c.add("net.saturation_hi", int(near.n.max()),
                  stat="largest such site count", n=len(s),
                  source="design_saturation.csv", ledger="F.99")
        c.add("net.saturation_seed_sd", round(sd, 4),
              stat="seed-to-seed standard deviation of the representativeness measure",
              n=len(s), source="design_saturation.csv", ledger="F.99",
              note="the reason a single site count cannot be specified from this curve")


def campaign_power(c: Claims) -> None:
    """F.100. What the proposed campaign could detect, computed BEFORE deployment.

    The uncomfortable result, and the reason this belongs in the thesis rather than only in a
    plan: the campaign's HEADLINE question is the one it cannot answer. Matching the 46-city
    panel's detection limit in a single city would need roughly a hundred to three hundred
    fitting sites. The physics tests are the opposite, and they become the confirmatory set.
    """
    import json as _json
    f = REPO / "data" / "processed" / "decomp" / "campaign_power.json"
    if not f.exists():
        return
    with open(f, encoding="utf-8") as fh:
        P = _json.load(fh)
    src = "campaign_power.json"

    c.add("camp.n_fit", P["n_fit"], stat="sites available to fit a spatial pattern",
          n=P["n_fit"], source=src, ledger="F.100",
          note="anchor plus design plus vertical. The paired offsets are within-cell replicates "
               "rather than independent locations, and the receptor stratum is held out")
    c.add("camp.n_heldout", P["n_receptor_heldout"], stat="receptor sites held out of fitting",
          n=P["n_receptor_heldout"], source=src, ledger="F.100")

    h1 = P["h1_spatial"][str(P["n_fit"])]
    gains = [v - P["benchmark_rho"] for k, v in h1.items() if k.startswith("vs_benchmark")]
    c.add("camp.h1_gain_lo", round(min(gains), 2),
          stat="smallest detectable gain over the benchmark rank correlation, best case",
          n=P["n_fit"], source=src, ledger="F.100")
    c.add("camp.h1_gain_hi", round(max(gains), 2),
          stat="smallest detectable gain over the benchmark, worst case", n=P["n_fit"],
          source=src, ledger="F.100",
          note="against the 46-city panel's 0.130. The campaign's headline question is the one "
               "it cannot answer, and this was computed before any money was committed")
    c.add("camp.panel_limit", P["panel_detection_limit_for_comparison"],
          stat="detection limit the 46-city panel achieved, for comparison", n=46,
          source=src, ledger="F.100")
    c.add("camp.h3_vertical_mde", P["h3_vertical_mde"],
          stat="minimum detectable correlation with height, 5 transect sites", n=5,
          source=src, ledger="F.100",
          note="only a nearly perfect monotone relationship is visible, so the vertical test is "
               "registered as exploratory rather than as a test of the confinement term")
    if "168" in P["h2_ratio_precision"]:
        c.add("camp.h2_ratio_7d", P["h2_ratio_precision"]["168"],
              stat="factor to which a within-cell ratio is resolved after 7 days", n=3,
              source=src, ledger="F.100",
              note="the competing hypotheses are 1.58 and 27.5, so this test is decisive in "
                   "weeks and its power comes from HOURS averaged, not from the number of sites")
    # design assumptions behind the continuation table (seventh review: make them auditable)
    c.add("camp.alpha", P["alpha"], stat="significance level of every design test", n=1, source=src, ledger="F.100")
    c.add("camp.power", P["power"], stat="power of every design test", n=1, source=src, ledger="F.100")
    c.add("camp.benchmark_rho", P["benchmark_rho"], stat="benchmark rank correlation (built-up land cover)", n=46,
          source=src, ledger="F.100")
    c.add("camp.rpp_lo", min(P["r_pred_pred_range"]), stat="assumed correlation between the two predictors, low",
          n=1, source=src, ledger="F.100")
    c.add("camp.rpp_hi", max(P["r_pred_pred_range"]), stat="assumed correlation between the two predictors, high",
          n=1, source=src, ledger="F.100")
    c.add("camp.n_pair_locations", P["n_pair_locations"], stat="within-cell triplet locations", n=1, source=src, ledger="F.100")
    if "h2_cv_site_assumed" in P:
        c.add("camp.cv_site", P["h2_cv_site_assumed"], stat="assumed hour-to-hour coefficient of variation at a site",
              n=1, source=src, ledger="F.100")
    if "90" in P["h4_sign_test"]:
        c.add("camp.h4_nights90", round(100 * P["h4_sign_test"]["90"], 1),
              stat="per cent of nights the drainage sink must exceed the core, over 90 nights",
              n=90, source=src, ledger="F.100",
              note="the unit is the NIGHT, not the site, which is why this is well powered")


def campaign_cost(c: Claims) -> None:
    """F.101. What the campaign costs, and the re-scope that turns out not to be worth doing.

    The useful result is a negative one: the design stratum, whose justification the power
    calculation removed, costs 450 dollars to halve. The dominant line is one reference
    instrument that may not need buying at all.
    """
    import json as _json
    f = REPO / "data" / "processed" / "decomp" / "campaign_costing.json"
    if not f.exists():
        return
    with open(f, encoding="utf-8") as fh:
        K = _json.load(fh)
    src = "campaign_costing.json"

    # Currency claims are stored PRE-FORMATTED with thousands separators. Their only consumer
    # is prose, and "49900 dollars" reads as a typo where "49,900" reads as money. The
    # underlying numbers stay in campaign_costing.json for anything that needs to compute.
    def usd(x):
        return f"{int(round(x)):,}"

    c.add("cost.lcs_unit_usd", int(K["lcs_unit_usd"]),
          stat="published vendor price, one assembled low-cost outdoor monitor, USD", n=1,
          source=src, ledger="F.101",
          note="AirGradient Open Air O-1PST. Chosen because this project already holds "
               "per-device calibration coefficients for AirGradient units, not because it is "
               "cheapest: a different vendor means re-deriving a calibration already in hand")
    c.add("cost.lcs_kit_usd", int(K["lcs_kit_usd"]),
          stat="same unit as a self-assembly kit, USD", n=1, source=src, ledger="F.101")
    c.add("cost.n_lcs", K["n_lcs"], stat="low-cost units the full design requires",
          n=K["n_lcs"], source=src, ledger="F.101")
    _cc = pd.read_csv(DEC / "campaign_costing.csv")
    _dr = _cc[_cc.stratum.str.contains("drainage")]
    if len(_dr):
        c.add("cost.n_drainage", int(_dr.sites.sum()), stat="drainage-test sites (sink and core), outside the five strata",
              n=1, source="campaign_costing.csv", ledger="F.101")
    c.add("cost.spares", K["spares"],
          stat="spare units for attrition and co-location rotation", n=K["n_lcs"],
          source=src, ledger="F.101")
    c.add("cost.lcs_total_usd", usd(K["lcs_total_usd"]),
          stat="all low-cost units including spares, assembled, USD", n=K["n_lcs"],
          source=src, ledger="F.101")
    c.add("cost.ref_lo_usd", usd(int(K["ref_lo_usd"])),
          stat="lower end of the published range for a regulatory-grade monitor, USD", n=1,
          source=src, ledger="F.101",
          note="the US EPA describes regulatory monitors as costing tens of thousands of "
               "dollars. A RANGE from a public statement, never a quote")
    c.add("cost.ref_hi_usd", usd(int(K["ref_hi_usd"])), stat="upper end of that range, USD", n=1,
          source=src, ledger="F.101")
    c.add("cost.total_lo_usd", usd(K["instrument_total_lo"]),
          stat="instrument subtotal at the low end, USD", n=1, source=src, ledger="F.101",
          note="INSTRUMENTS ONLY. Mounting, power, connectivity, import duty, labour and "
               "servicing are line items with no unit price here, because none is published "
               "for Sri Lanka and a typed number would be a guess wearing a budget's clothes")
    c.add("cost.total_hi_usd", usd(K["instrument_total_hi"]),
          stat="instrument subtotal at the high end, USD", n=1, source=src, ledger="F.101")
    c.add("cost.design_saving_usd", K["design_saving_usd"],
          stat="saved by cutting the design stratum to the recommended size, USD",
          n=1, source=src, ledger="F.101",
          note="the re-scope is not worth doing on cost grounds: this is under three per cent "
               "of the low-end instrument subtotal, and the stratum it cuts is the one whose "
               "hypothesis was demoted. The dominant line is the anchor")
    c.add("cost.ks_loss_pct_8", K["ks_loss_pct_8"],
          stat="per cent of representativeness lost cutting the design stratum to 8", n=1,
          source=src, ledger="F.101")
    c.add("cost.ks_loss_pct_6", K["ks_loss_pct_6"],
          stat="per cent lost cutting it to 6", n=1, source=src, ledger="F.101",
          note="a cliff. The stratum can be trimmed but not gutted")


    # ⚠ TAG NAMES ARE HISTORICAL AND WRONG. Every claim whose key contains `stn3to8` describes
    # the step from 2 stations to SIX, because ladder() sets b2 = pool[:6]. The keys were named
    # before anyone read that line. They are not renamed, because a key rename breaks every
    # reference in one commit and the gate cannot tell a rename from a drift; the notes carry
    # the correction and the prose says "three to six". See F.102.


def station_count(c: Claims) -> None:
    """F.102. Is TWO sensors the right number, or just Kandy's number? It is Kandy's number.

    The ladder's first ground rung adds exactly two stations, and the budget spec says why:
    SENSOR_PAIR is "<= 2 local low-cost sensors (the Kandy budget)" and Bud1's note reads "the
    deployed Kandy budget". Sweeping the count from 1 to 8 shows the saturation is at ONE, so
    the headline belonged to the first station all along.

    The sweep also caught a prose error. `ladder()` sets b2 = pool[:6], so the second ground
    rung uses SIX stations, and the thesis described that step as "monitors three to eight".
    """
    import json as _json
    f = MOD / "station_count_curve.json"
    if not f.exists():
        return
    with open(f, encoding="utf-8") as fh:
        S = _json.load(fh)
    src = "station_count_curve.json"

    c.add("stn.one_gain", S["k1_gain"],
          stat="median per-city % RMSE reduction from ONE station", n=S["k1_cities"],
          source=src, ledger="F.102",
          note="against 17.8 for two. The first station does essentially all the work, and the "
               "two-station headline was the Kandy budget rather than a measured optimum")
    c.add("stn.one_lo", S["k1_lo"], stat="2.5th percentile, bootstrap over cities",
          n=S["k1_cities"], source=src, ledger="F.102")
    c.add("stn.one_hi", S["k1_hi"], stat="97.5th percentile, bootstrap over cities",
          n=S["k1_cities"], source=src, ledger="F.102")
    c.add("stn.second_adds", S["d2_median"],
          stat="paired median gain of a second station over one, percentage points",
          n=S["k1_cities"], source=src, ledger="F.102",
          note="paired within city. The second station is not a step, it is a rounding error")
    c.add("stn.max_extra", S["max_extra_over_one"],
          stat="largest paired median gain of any count from 2 to 8 over one station, "
               "percentage points",
          n=S["k1_cities"], source=src, ledger="F.102",
          note="no count from two to eight beats one station by more than this. The redundancy "
               "begins at the SECOND station, not the third")
    c.add("stn.max_extra_k", S["max_extra_at_k"],
          stat="the station count at which that largest gain occurs", n=S["k1_cities"],
          source=src, ledger="F.102")
    bb = S.get("by_band", {})
    dt = bb.get("deep_tropical")
    if dt:
        c.add("stn.dt_one_gain", dt["k1"],
              stat="median per-city % RMSE reduction from one station, deep-tropical band",
              n=dt["n"], source=src, ledger="F.102",
              note="Kandy's own band, so this is the number the recommendation rests on")
        c.add("stn.dt_second_adds", dt["second_adds"],
              stat="paired median gain of a second station, deep-tropical, percentage points",
              n=dt["n"], source=src, ledger="F.102")
        c.add("stn.dt_hi", dt["hi"], stat="upper 95% bound on that paired gain", n=dt["n"],
              source=src, ledger="F.102",
              note="the interval does not exclude a gain of this size, so the band result is "
                   "consistent with the pooled one rather than an independent confirmation")
        c.add("stn.dt_improving", dt["improving"],
              stat="deep-tropical cities where a second station gains more than 0.5 points",
              n=dt["n"], source=src, ledger="F.102")
        c.add("stn.dt_n", dt["n"], stat="deep-tropical cities in the sweep", n=dt["n"],
              source=src, ledger="F.102")
        c.add("stn.dt_diff_of_medians", dt["diff_of_medians"],
              stat="difference of medians, deep-tropical, percentage points", n=dt["n"],
              source=src, ledger="F.102",
              note="NOT the effect. Published only so the gap against the paired median is "
                   "visible: a difference of medians changes which city sits at the median "
                   "and is not what any city experienced")
    tm = bb.get("temperate")
    if tm:
        c.add("stn.temp_diff_of_medians", tm["diff_of_medians"],
              stat="difference of medians, temperate band, percentage points", n=tm["n"],
              source=src, ledger="F.102",
              note="the trap in one number. It looks like a large second-station effect and is "
                   "produced by ONE city moving 0.0 to 33.5 while another falls 17.0 to 0.1. "
                   "Paired within city the median is stn.temp_second_adds")
        c.add("stn.temp_second_adds", tm["second_adds"],
              stat="paired median gain of a second station, temperate, percentage points",
              n=tm["n"], source=src, ledger="F.102")
        c.add("stn.temp_hi", tm["hi"], stat="upper 95% bound, temperate", n=tm["n"],
              source=src, ledger="F.102",
              note="wide on n=7. The temperate band is UNDERPOWERED rather than null, and this "
                   "is the bound that says so")
        c.add("stn.temp_improving", tm["improving"],
              stat="temperate cities where a second station gains more than 0.5 points",
              n=tm["n"], source=src, ledger="F.102")
        c.add("stn.temp_n", tm["n"], stat="temperate cities in the sweep", n=tm["n"],
              source=src, ledger="F.102")

    c.add("stn.bud2_stations", S["bud2_stations_in_code"],
          stat="stations the second ground rung actually uses, from the code", n=1,
          source="modular_validation_all.py", ledger="F.102",
          note="b2 = pool[:6]. The thesis described this step as 'monitors three to eight' in "
               "several places, which is a rung two stations wider than the one that was run")


def siting(c: Claims) -> None:
    """F.103. Does deliberate siting beat convenience siting? Tested on 43 dense-network cities.

    The campaign's premise, which one city could not test, IS testable on the panel: every city
    with a dense network can be made into both designs by choosing which of its own stations to
    fit on. The answer is that deliberate siting does not measurably beat convenience siting,
    and the apparent advantage in the medians is the difference-of-medians trap again.
    """
    import json as _json
    f = MOD / "siting_experiment.json"
    if not f.exists():
        return
    with open(f, encoding="utf-8") as fh:
        S = _json.load(fh)
    src = "siting_experiment.json"
    mr = S.get("median_rho", {})
    pv = S.get("paired_vs_convenience", {}).get("clhs", {})

    c.add("site.cities", S["cities"], stat="cities with a dense enough network to test on",
          n=S["cities"], source=src, ledger="F.103")
    c.add("site.stations", S["stations"], stat="stations across those cities", n=S["cities"],
          source=src, ledger="F.103")
    for m, tag in (("clhs", "deliberate"), ("convenience", "convenience"),
                   ("spread", "spread"), ("random", "random")):
        if m in mr:
            c.add(f"site.rho_{tag}", round(float(mr[m]), 3),
                  stat="median across cities of held-out rank correlation", n=S["cities"],
                  source=src, ledger="F.103")
    if pv:
        c.add("site.paired_median", pv["median"],
              stat="paired median advantage of deliberate over convenience siting",
              n=pv["n"], source=src, ledger="F.103",
              note="NEGATIVE, while the difference of the two medians is positive. The paired "
                   "value is the effect; the difference of medians is not")
        c.add("site.paired_lo", pv["lo"], stat="2.5th percentile, bootstrap over cities",
              n=pv["n"], source=src, ledger="F.103")
        c.add("site.paired_hi", pv["hi"], stat="97.5th percentile, bootstrap over cities",
              n=pv["n"], source=src, ledger="F.103",
              note="the interval spans zero, so this is UNDETECTABLE rather than refuted, and "
                   "it does not exclude an advantage of this size")
        c.add("site.wins", pv["wins"],
              stat="cities where deliberate siting beats convenience siting", n=pv["n"],
              source=src, ledger="F.103",
              note="fewer than half, which is what makes the positive difference of medians a "
                   "compositional artefact rather than an effect")
    # The promised robustness check, and it returned nothing usable. Recorded as a claim so the
    # thesis can say so with a number rather than describing it vaguely.
    ff = MOD / "siting_experiment_fixed.csv"
    if ff.exists():
        fx = pd.read_csv(ff)
        c.add("site.fixed_median_held", int(fx.n_held.median()),
              stat="median held-out stations in the fixed-holdout robustness check",
              n=int(fx.city.nunique()), source="siting_experiment_fixed.csv", ledger="F.103",
              note="a Spearman correlation on this many points is quantised to steps of about "
                   "0.1, so every paired median collapsed to exactly zero. The check is "
                   "UNINFORMATIVE on this panel and is reported as such, not as a confirmation")
        c.add("site.fixed_quantisation", round(6 / (4 * (4 ** 2 - 1)), 2),
              stat="smallest possible step between two Spearman values at n=4", n=1,
              source="siting_experiment_fixed.csv", ledger="F.103",
              note="why the robustness check could not resolve a difference of 0.04")

    if "clhs" in mr and "convenience" in mr:
        c.add("site.diff_of_medians", round(float(mr["clhs"]) - float(mr["convenience"]), 3),
              stat="difference of medians, deliberate minus convenience", n=S["cities"],
              source=src, ledger="F.103",
              note="published ONLY so the gap against site.paired_median is visible. This is "
                   "the second time in one session that a difference of medians pointed the "
                   "opposite way to the paired median")


def colombo_donor(c: Claims) -> None:
    """F.63, re-run 2026-09-04 by scripts/colombo_donor_test.py.

    Three numbers were quoted from a test whose output was never written to a file. Re-running
    it reproduced one exactly and corrected two. The conclusion is unchanged and better founded:
    Colombo does not track Kandy well enough to serve as its regional background.
    """
    sys.path.insert(0, str(REPO / "scripts"))
    from figdata import load  # noqa: E402
    d = load("colombo_donor")
    if not d:
        return

    c.add("donor.colombo_km", d["d_km"], stat="great-circle, city centre to donor", n=1,
          source="colombo_donor_test.csv", ledger="F.63",
          note="CITY centre, the convention every panel pair uses. The two FECT sensors sit at "
               "91.7 and 96.4 km; averaging their positions would redefine the statistic")
    c.add("donor.colombo_r", d["r_daily"], stat="Pearson r, daily means on common days",
          n=d["common_days"], source="colombo_donor_test.csv", ledger="F.63",
          note="reproduces the recorded value exactly")
    c.add("donor.colombo_r_rank", d["r_rank"], stat="Spearman rho, daily",
          n=d["common_days"], source="colombo_donor_test.csv", ledger="F.63",
          note="reported so a low Pearson cannot be dismissed as a tail artefact; it is not one")
    c.add("donor.colombo_r_disattenuated", d["r_disattenuated"],
          stat="Pearson r divided by the square root of Kandy's between-sensor reliability",
          n=d["common_days"], source="colombo_donor_test.csv", ledger="F.63",
          note="the GENEROUS reading: Kandy's series is two low-cost sensors and the panel's "
               "targets are reference networks, so the raw r is attenuated. The conclusion has "
               "to survive this number, and it does")
    c.add("donor.kandy_sensor_reliability", d["sensor_reliability"],
          stat="between-sensor Pearson r on common days", n=d["common_days"],
          source="colombo_donor_test.csv", ledger="F.63",
          note="Kandy's own ceiling: no donor correlation can exceed what its sensors achieve "
               "against each other")
    c.add("donor.benchmark_median", d["benchmark_median"],
          stat="median daily target-donor r across scored panel pairs", n=d["benchmark_pairs"],
          source="colombo_donor_test.csv", ledger="F.63",
          note="the retired figure was 0.923, which is not a median of anything -- it is the "
               "single NEAREST pair's value. See donor.benchmark_nearest_r")
    c.add("donor.benchmark_median_matched", d["benchmark_median_distance_matched"],
          stat=f"median r among pairs within +/-{d['benchmark_band_km']:.0f} km of Kandy's "
               "separation", n=d["benchmark_band_pairs"],
          source="colombo_donor_test.csv", ledger="F.63",
          note="the like-for-like comparison, since donor skill decays with distance")
    c.add("donor.benchmark_nearest_r", d["nearest_pair_r"],
          stat="r of the single panel pair closest in separation to Kandy-Colombo", n=1,
          source="colombo_donor_test.csv", ledger="F.63",
          note=f"at {d['nearest_pair_km']} km. This is what the retired 0.923 actually was")
    c.add("donor.benchmark_band_pairs", d["benchmark_band_pairs"],
          stat=f"panel pairs within +/-{d['benchmark_band_km']:.0f} km of Kandy's separation",
          n=d["benchmark_pairs"], source="colombo_donor_test.csv", ledger="F.63")
    c.add("donor.colombo_rank_in_band", d["pairs_below_kandy_in_band"],
          stat="panel pairs in the distance band scoring BELOW Kandy-Colombo",
          n=d["benchmark_band_pairs"], source="colombo_donor_test.csv", ledger="F.63",
          note="zero: Kandy-Colombo is the weakest pair at comparable separation. Across all "
               "distances one pair at 285 km scores lower, so 'weakest of all 20' is wrong")


def learned_pattern(c: Claims) -> None:
    """Paper 2 / thesis Chapter 5, from the pre-registered run at osf.io/2jyfg (2026-09-04).

    Registered BEFORE the model was written: the benchmark, the detection limit, and the bar.
    The result is a null, and it is the first of six spatial nulls in this programme that
    carries a stated detection limit, which is what makes it a bounded claim rather than an
    absence of evidence.
    """
    sys.path.insert(0, str(REPO / "scripts"))
    from figdata import load  # noqa: E402

    p1, p2 = load("phase1_frame"), load("phase2_learned")
    if p1:
        c.add("phase1.best_predictor", p1["best_predictor"],
              stat="best single globally available predictor by median per-city rho",
              n=p1["cities"], source="phase1_predictor_ranking.csv", ledger="paper 2",
              note="built-up land-cover fraction at 2.4 km, a buffer COARSER than the 1 km "
                   "cell the model reports on")
        c.add("phase1.best_rho", p1["best_median_rho"],
              stat="median per-city Spearman rho", n=p1["cities"],
              source="phase1_predictor_ranking.csv", ledger="paper 2",
              note="the benchmark a learned pattern has to beat")
        # The buffer radius is encoded in the winning predictor's own name, so it is derived
        # rather than typed. It appeared as a literal "2.4 kilometres" in three places across
        # two chapters, which is three chances for it to go stale against the ranking file.
        m = re.search(r"_(\d+)$", str(p1.get("best_predictor", "")))
        if m:
            c.add("phase1.best_radius_km", round(int(m.group(1)) / 1000.0, 1),
                  stat="buffer radius of the best single predictor, km", n=p1["cities"],
                  source="phase1_predictor_ranking.csv", ledger="paper 2",
                  note="parsed from the winning predictor's name. COARSER than the 1 km cell "
                       "the model reports on, which is the point of quoting it")
        c.add("phase1.cities", p1["cities"], stat="cities with at least 8 stations",
              n=p1["cities"], source="lur_predictors.csv", ledger="paper 2")
        c.add("phase1.stations", p1["stations"], stat="stations in the frame", n=1,
              source="lur_predictors.csv", ledger="paper 2")
        c.add("phase1.min_detectable", p1["min_detectable_delta"],
              stat="smallest paired improvement detectable at 80 per cent power",
              n=p1["paired_n"], source="phase1_frame_and_power.py", ledger="paper 2",
              note="simulated on this frame BEFORE the model was built")
    if p2:
        c.add("phase2.bar", p2["bar"], stat="registered bar: benchmark plus detection limit",
              n=1, source="prereg_learned_pattern_2026-09-04.md", ledger="OSF 2jyfg",
              note="a result below this is reported as undetectable at this power, NOT as a "
                   "modest success")
        c.add("phase2.rho_learned", p2["rho_learned"],
              stat="median per-city rho, best learner, leave-one-city-out", n=p2["cities"],
              source="phase2_learned_pattern.csv", ledger="OSF 2jyfg")
        c.add("phase2.delta", p2["delta"],
              stat="median paired difference against the benchmark", n=p2["cities"],
              source="phase2_learned_pattern.csv", ledger="OSF 2jyfg")
        c.add("phase2.better_in", p2["better_in"],
              stat="cities where the learned pattern beats the benchmark", n=p2["cities"],
              source="phase2_learned_pattern.csv", ledger="OSF 2jyfg")
        c.add("phase2.p_value", p2["p_value"], stat="Wilcoxon signed-rank on paired deltas",
              n=p2["cities"], source="phase2_learned_pattern.csv", ledger="OSF 2jyfg")
        for k in ("rho_rf", "rho_mlp", "rho_ridge", "rho_baseline"):
            c.add(f"phase2.{k}", p2[k], stat="median per-city rho", n=p2["cities"],
                  source="phase2_learned_pattern.csv", ledger="OSF 2jyfg")

    g = load("phase2_gauge")
    if g:
        c.add("phase2.gauge_drift", g["worst_pattern_drift"],
              stat="worst |mean(P) - 1| across seven degenerate cases", n=g["cases"],
              source="phase2_gauge_check.py", ledger="OSF 2jyfg, L3",
              note="includes a saturated pattern and an overflow-range logit field. A learned "
                   "pattern can misplace material; it cannot create it")

    s0 = load("phase0_sector")
    if s0:
        c.add("phase0.rho_sector", s0["rho_sector"],
              stat="median per-city rho, sector-weighted emission surface", n=s0["cities"],
              source="phase0_sector_surface.csv", ledger="paper 2")
        c.add("phase0.rho_traffic", s0["rho_traffic"],
              stat="median per-city rho, production traffic surface", n=s0["cities"],
              source="phase0_sector_surface.csv", ledger="paper 2")
        c.add("phase0.dispersion_cost", s0["dispersion_cost_delta"],
              stat="median change in rho from applying the dispersion solver", n=s0["cities"],
              source="phase0_sector_surface.csv", ledger="paper 2 / F.90",
              note="negative: the step meant to place the increment removes rank")


def field_diagnostics(c: Claims) -> None:
    """§2.5, §2.6 and §5.7, from scripts/kandy_field_diagnostics.py (2026-09-04).

    🔴 WHAT THIS PASS FOUND. The manuscript carried THREE different literals for what is one
    quantity -- how often the background exceeded the total before the coherence constraint.
    §2.5 said 38.5 per cent of hours, §2.5 said 38.2 per cent of midday hours, and §2.6 said
    24.8 to 36.1 per cent averaging 29.9. Recomputed against the uncapped background retained
    on disk and the shipped anchor, it is 38.8 per cent of all hours and 53.9 per cent of midday
    hours. The first reproduces; the other two do not.

    ⚠ The historical figures were computed against background generations that have since been
    superseded -- there were three -- so they are not reproducible rather than wrong, and the
    fix is to define the quantity once and derive it once. The "after" numbers, which are what
    the argument actually rests on, reproduce exactly: the residual is under a fifth of one per
    cent and the midday inversion is zero.
    """
    sys.path.insert(0, str(REPO / "scripts"))
    from figdata import load  # noqa: E402
    d = load("kandy_diagnostics")
    if not d:
        return

    c.add("field.precap_excess_mean", d["precap_excess_mean"],
          stat="mean over years of the share of hours with B > T, uncapped background",
          n=5, source="decomp/kandy_field_diagnostics.csv", ledger="F.43 / gotcha #57",
          note="ONE definition for a quantity the manuscript previously stated three ways")
    c.add("field.precap_excess_lo", d["precap_excess_lo"], stat="min over years", n=5,
          source="decomp/kandy_field_diagnostics.csv", ledger="F.43")
    c.add("field.precap_excess_hi", d["precap_excess_hi"], stat="max over years", n=5,
          source="decomp/kandy_field_diagnostics.csv", ledger="F.43")
    c.add("field.precap_excess_midday", d["precap_excess_midday"],
          stat="mean over years of the share of MIDDAY hours with B > T, uncapped background",
          n=5, source="decomp/kandy_field_diagnostics.csv", ledger="gotcha #57",
          note="the inversion rate the increment split repairs; the manuscript said 38.2")
    c.add("field.postcap_excess_max", d["postcap_excess_max"],
          stat="worst year's share of hours with B > T after the constraint", n=5,
          source="decomp/kandy_field_diagnostics.csv", ledger="F.43",
          note="the repair, which does reproduce")
    c.add("field.postcap_inversion_midday", d["ventilated_midday_pct"],
          stat="share of midday hours still inverted after the split and the cap", n=5,
          source="decomp/kandy_field_diagnostics.csv", ledger="gotcha #57")

    # The sweep. An INDEPENDENT reimplementation, not the production code path, so it is
    # labelled as such: it lands within 0.01 of the originally reported values everywhere and
    # supports the same conclusion, which is the point of reporting it at all.
    c.add("field.f_sweep_lo", d["f_sweep_lo"],
          stat="local fraction at F_min = 0, independent reimplementation", n=5,
          source="decomp/kandy_field_diagnostics.csv", ledger="F.43",
          note="the originally reported sweep ran 0.477 to 0.502 and left no artefact; this "
               "reimplementation gives 0.482 to 0.509 and is the reproducible one")
    c.add("field.f_sweep_hi", d["f_sweep_hi"],
          stat=f"local fraction at F_min = {d['f_sweep_param_hi']}, same reimplementation", n=5,
          source="decomp/kandy_field_diagnostics.csv", ledger="F.43")
    c.add("field.f_sweep_param_hi", d["f_sweep_param_hi"], stat="top of the parameter sweep",
          n=1, source="decomp/kandy_field_diagnostics.csv", ledger="F.43")
    c.add("field.f_form_calendar", d["f_form_calendar"],
          stat="local fraction with a calendar-day minimum, the production form", n=5,
          source="decomp/kandy_field_diagnostics.csv", ledger="F.43")
    c.add("field.f_form_roll24", d["f_form_roll24"],
          stat="local fraction with a centred 24-hour rolling minimum", n=5,
          source="decomp/kandy_field_diagnostics.csv", ledger="F.43",
          note="quoting the value beats quoting a bound on the difference: a reader can see "
               "how small it is without being told")
    c.add("field.f_form_roll48", d["f_form_roll48"],
          stat="local fraction with a 48-hour rolling minimum instead of a calendar day", n=5,
          source="decomp/kandy_field_diagnostics.csv", ledger="F.43",
          note="the most sensitive constraint form tried, and the honest upper end")
    c.add("field.f_form_roll48_2", f"{float(d['f_form_roll48']):.2f}", stat="two-decimal display of field.f_form_roll48",
          n=5, source="decomp/kandy_field_diagnostics.csv", ledger="F.43")

    # Contrast by averaging window, so §5.7 compares like with like.
    c.add("field.contrast_monthly", d["contrast_monthly"],
          stat="median over months of the between-cell p90/p10 of the shipped field", n=60,
          source="decomp/kandy_contrast_by_window.csv", ledger="F.71",
          note="§5.7 was comparing an ANNUAL model contrast against observed values taken at "
               "mixed windows; this is the window-matched figure")
    c.add("field.contrast_hourly", d["contrast_hourly"],
          stat="median over hours of the between-cell p90/p10 of the shipped field", n=43824,
          source="decomp/kandy_contrast_by_window.csv", ledger="F.71")

    # How wide the sensorless tier actually is. §4.4's argument is that a linear model cannot
    # exploit this many predictors, so the width is part of the claim and not decoration.
    try:
        sys.path.insert(0, str(REPO))
        from modular_validation_all import FEATS  # noqa: E402
        geo = pd.read_csv(MOD / "bud0_static_geo.csv")
        geo_f = [x for x in geo.columns if x not in ("city", "geo_n_stations")]
        c.add("bud0c.n_features", len(FEATS) + len(geo_f) + 1,
              stat="meteorological drivers + static geography + the satellite level",
              n=1, source="modular_validation_all.FEATS + bud0_static_geo.csv", ledger="F.88",
              note="7 drivers, 60 geography columns, 1 satellite level")
        c.add("bud0c.n_geo_features", len(geo_f), stat="static-geography columns", n=1,
              source="bud0_static_geo.csv", ledger="F.88")
    except Exception:                                                   # noqa: BLE001
        pass

    # The global census behind §4.6's "cannot be sampled away". A property of the world's
    # published network, not of our panel, and now pulled rather than remembered.
    g = load("global_census")
    if g:
        for b in ("deep_tropical", "tropical", "subtropical", "temperate"):
            c.add(f"census.{b}", g[b],
                  stat=f"clusters with >= {g['min_stations']} concurrent reference PM2.5 "
                       f"stations overlapping >= {g['min_overlap_days']} days",
                  n=g["reference_locations"],
                  source="modular/global_reference_census.csv", ledger="F.53",
                  note="OpenAQ global pull, clustered at "
                       f"{g['cluster_km']:.0f} km; reference class is OpenAQ's own isMonitor flag")
        c.add("census.temperate_over_deep_tropical",
              round(g["temperate"] / max(g["deep_tropical"], 1), 1),
              stat="ratio of counts", n=g["reference_locations"],
              source="modular/global_reference_census.csv", ledger="F.53",
              note="the retired pair was 5 and 32; an independent census gives "
                   f"{g['deep_tropical']} and {g['temperate']}, so the disparity is LARGER "
                   "than previously reported, not smaller")
        c.add("census.locations_total", g["total_locations"],
              stat="OpenAQ locations reporting PM2.5, worldwide", n=1,
              source="openaq/discovery/global_locations.csv", ledger="F.53")
        c.add("census.locations_reference", g["reference_locations"],
              stat="of those, reference-grade with usable start and end dates", n=1,
              source="openaq/discovery/global_locations.csv", ledger="F.53")


def exposure_burden(c: Claims) -> None:
    """Population-weighted exposure and attributable burden, regenerated 2026-09-04.

    🔴 WHY THESE ARE HERE. The exposure and burden files were dated 2026-07-25, which is before
    both the coherence cap and the field rebuild, and the figure drawing them had been
    regenerated in September while its inputs had not. That is gotcha #86 exactly: a figure is
    a consumer like any other. Regenerating from the shipped field moved the exposure uplift
    from 7 to 9 per cent and the attributable burden from 427 to 431.

    ⚠ The burden rests on a published concentration-response function and a national mortality
    baseline, neither of which this project estimated. The value is a projection of the
    delivered field through somebody else's epidemiology, and the interval reflects only the
    published uncertainty in that function.
    """
    e = pd.read_csv(DEC / "exposure_weighting.csv")
    h = pd.read_csv(DEC / "health_burden.csv")
    if e.empty or h.empty:
        return
    last = int(h.year.max())
    er = e[e.year == last].iloc[0]
    hr = h[h.year == last].iloc[0]

    c.add("exposure.year", last, stat="most recent anchored year", n=1,
          source="decomp/exposure_weighting.csv", ledger="production")
    for col, tag, lab in [("area_mean", "area", "unweighted basin mean"),
                          ("residential", "residential", "residential-weighted"),
                          ("dynamic", "dynamic", "population-weighted, dynamic")]:
        c.add(f"exposure.{tag}", round(float(er[col]), 1),
              stat=f"{lab} concentration, micrograms per cubic metre", n=1,
              source="decomp/exposure_weighting.csv", ledger="production")
    c.add("exposure.uplift_pct", int(hr.exposure_uplift_pct),
          stat="population-weighted exposure above the unweighted area mean, per cent", n=1,
          source="decomp/health_burden.csv", ledger="production",
          note="the area mean UNDER-states exposure because population concentrates in the "
               "higher core; was 7 per cent on the pre-rebuild field")
    c.add("burden.deaths", int(hr.attributable_deaths_per_yr),
          stat="attributable deaths per year, dynamic exposure", n=1,
          source="decomp/health_burden.csv", ledger="production",
          note="projection of the delivered field through a published response function")
    c.add("burden.ci_low", int(hr.ci_low), stat="lower bound", n=1,
          source="decomp/health_burden.csv", ledger="production")
    c.add("burden.ci_high", int(hr.ci_high), stat="upper bound", n=1,
          source="decomp/health_burden.csv", ledger="production")
    c.add("burden.avoidable", int(hr.avoidable_vs_WHO_AQG5),
          stat="deaths per year avoidable against the WHO guideline", n=1,
          source="decomp/health_burden.csv", ledger="production")
    c.add("burden.fraction_pct", round(float(hr.attributable_fraction_pct), 1),
          stat="attributable fraction, per cent", n=1,
          source="decomp/health_burden.csv", ledger="production")


def nbro_pixel(c: Claims) -> None:
    """F.65, re-derived 2026-09-04 by scripts/nbro_pixel_check.py.

    The paper's only external check on the model's FIELD rather than its basin mean. The
    observed values stay cited (Nirmani et al., Table 1); everything the model contributes is
    regenerated here. The lift is the load-bearing quantity: without it the comparison reduces
    to a check on the anchor, which is calibrated to Kandy sensors and therefore not external.
    """
    sys.path.insert(0, str(REPO / "scripts"))
    from figdata import load  # noqa: E402
    d = load("nbro_pixel")
    if not d:
        return

    for y in (2021, 2022):
        c.add(f"nbro.model_pixel_{y}", d[f"model_pixel_{y}"],
              stat="annual mean of the shipped field at the station's cell", n=1,
              source="decomp/nbro_pixel_check.csv", ledger="F.65")
        c.add(f"nbro.lift_pct_{y}", d[f"lift_pct_{y}"],
              stat="pixel annual mean over basin annual mean, as a percentage", n=1,
              source="decomp/nbro_pixel_check.csv", ledger="F.65",
              note="imposed physics: emission proxy times confinement, never fitted to any "
                   "Kandy station, which is what makes the comparison out of sample")
        c.add(f"nbro.diff_pct_{y}", d[f"diff_pct_{y}"],
              stat="model pixel against the observed annual mean, as a percentage", n=1,
              source="decomp/nbro_pixel_check.csv", ledger="F.65",
              note="the observed value is EXTERNAL (Nirmani et al. Table 1) and stays cited")
    c.add("nbro.station_offset_km", d["station_offset_km"],
          stat="distance from the station to the centre of the cell it falls in", n=1,
          source="decomp/nbro_pixel_check.csv", ledger="F.65",
          note="reported so a reader can confirm the cell really contains the station")


def kandy_application(c: Claims) -> None:
    """Everything section 7 quotes about the model's own output.

    Numbers here come from the figure scripts themselves, via `figdata.emit`, or from the JSON
    and CSV artefacts those scripts read. The figure and the sentence beside it therefore
    resolve to one value, and the build breaks if they ever stop agreeing. Nothing in this
    group is typed from a console log.
    """
    sys.path.insert(0, str(REPO / "scripts"))
    from figdata import load  # noqa: E402

    # ── the field itself ──────────────────────────────────────────────────────────────────
    if (d := load("F_field")):
        c.add("kandy.background_annual", d["background_annual"], stat=f"annual mean of B, {d['year']}",
              n=8760, source="decomp/B_background_hourly_2023_v2.parquet", ledger="F.43",
              note="the POST-CAP background; the pre-cap file gives 15.3 and the retired ~25% split")
        c.add("kandy.contrast_maxmin", d["annual_contrast_maxmin"],
              stat="max/min of the annual-mean field", n=256,
              source="decomp/kandy_decomp_predictions_2023_additive_v3.parquet",
              ledger="production", note="the MODEL's contrast; its amplitude is section 6's subject")

    if (d := load("F_spatiotemporal")):
        for k in ("djf", "mam", "jja", "son"):
            c.add(f"kandy.season_{k}", d[f"season_{k.upper()}"] if f"season_{k.upper()}" in d
                  else d[f"season_{k}"], stat="basin mean over the season, 2023", n=1,
                  source="figdata/F_spatiotemporal.json", ledger="production")
        for k in ("night", "morning", "midday", "evening"):
            c.add(f"kandy.phase_{k}", d[f"phase_{k}"],
                  stat="basin mean over the diurnal window, 2023", n=1,
                  source="figdata/F_spatiotemporal.json", ledger="production")
        c.add("kandy.season_swing", d["season_swing"], stat="max/min of the seasonal means", n=4,
              source="figdata/F_spatiotemporal.json", ledger="production")
        c.add("kandy.phase_swing", d["phase_swing"], stat="max/min of the diurnal means", n=4,
              source="figdata/F_spatiotemporal.json", ledger="production")
        c.add("kandy.night_over_midday", d["night_over_midday"], stat="ratio of window means",
              n=2, source="figdata/F_spatiotemporal.json", ledger="F.38 / gotcha #54",
              note="deep night sits ABOVE the midday trough; the older 'night is the minimum' "
                   "wording was wrong and made a correct behaviour look like a defect")

    # ── temporal cycles, IN SAMPLE by construction ────────────────────────────────────────
    if (d := load("F_cycles")):
        c.add("kandy.cycles_seasonal_r", d["seasonal_r"], stat="Pearson r, monthly means",
              n=12, source="figdata/F_cycles.json", ledger="gotcha #68",
              note="IN SAMPLE: the anchor is sharpened to these sensors, so this measures the "
                   "calibration and not skill. Never difference it against an out-of-sample r.")
        c.add("kandy.cycles_diurnal_r", d["diurnal_r"], stat="Pearson r, hour-of-day means",
              n=24, source="figdata/F_cycles.json", ledger="gotcha #68",
              note="IN SAMPLE, as above")

    # ── the December 2022 episode ─────────────────────────────────────────────────────────
    if (d := load("F_episode")):
        c.add("kandy.episode_mean", d["mean_ug"], stat="basin mean over the episode",
              n=d["hours"], source="figdata/F_episode.json", ledger="production")
        c.add("kandy.episode_peak", d["peak_ug"], stat="max hourly basin mean",
              n=d["hours"], source="figdata/F_episode.json", ledger="production")

    # ── interval calibration: WIDTH against CENTRING ──────────────────────────────────────
    p = DEC / "kandy_interval_coverage.json"
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        cen = d["centring"]
        c.add("kandy.cov90", round(float(d["pooled_coverage"]) * 100, 1),
              stat="pooled coverage of the nominal 90% interval", n=int(d.get("n", 0)) or None,
              source="decomp/kandy_interval_coverage.json", ledger="F.25 / gotcha #75",
              note="a ONE-SIDED miss, not a width failure -- see the re-centred value")
        c.add("kandy.miss_below", round(float(cen["miss_below"]) * 100, 1),
              stat="fraction of hours below the lower bound", n=int(d.get("n", 0)) or None,
              source="decomp/kandy_interval_coverage.json", ledger="F.25")
        c.add("kandy.miss_above", round(float(cen["miss_above"]) * 100, 1),
              stat="fraction of hours above the upper bound", n=int(d.get("n", 0)) or None,
              source="decomp/kandy_interval_coverage.json", ledger="F.25")
        c.add("kandy.median_offset", round(float(cen["median_offset_ug"]), 2),
              stat="median model-minus-sensor offset", n=int(d.get("n", 0)) or None,
              source="decomp/kandy_interval_coverage.json", ledger="F.25")
        c.add("kandy.cov90_recentred", round(float(cen["coverage_offset_removed"]) * 100, 1),
              stat="coverage after removing each sensor's own median offset, SAME width",
              n=int(d.get("n", 0)) or None, source="decomp/kandy_interval_coverage.json",
              ledger="F.25 / gotcha #75",
              note="separates centring from width: the width was right, the field is an areal "
                   "mean and the sensors are points")

    # ── the cross-city scorecard ──────────────────────────────────────────────────────────
    p = REPO / "results/figures/multicity/validation_scorecard.csv"
    if p.exists():
        sc = pd.read_csv(p)
        col = lambda *names: next((n for n in names if n in sc.columns), None)
        cs, cd = col("seasonal", "seasonal_r"), col("diurnal", "diurnal_r")
        csp, clv = col("spatial", "spatial_rho"), col("level", "level_bias_pct")
        if cs:
            c.add("scorecard.cities", len(sc), stat="count", n=len(sc),
                  source="multicity/validation_scorecard.csv", ledger="F.9")
            c.add("scorecard.seasonal_r_lo", round(float(sc[cs].min()), 3), stat="min across cities",
                  n=len(sc), source="multicity/validation_scorecard.csv", ledger="F.9")
            c.add("scorecard.seasonal_r_hi", round(float(sc[cs].max()), 3), stat="max across cities",
                  n=len(sc), source="multicity/validation_scorecard.csv", ledger="F.9")
        if cd:
            c.add("scorecard.diurnal_r_lo", round(float(sc[cd].min()), 3), stat="min across cities",
                  n=len(sc), source="multicity/validation_scorecard.csv", ledger="F.55",
                  note="the diurnal shape transfers in the deep tropics and NOT elsewhere; the "
                       "minimum here is the evidence for that, not a coding fault")
            c.add("scorecard.diurnal_r_hi", round(float(sc[cd].max()), 3), stat="max across cities",
                  n=len(sc), source="multicity/validation_scorecard.csv", ledger="F.55")
        if csp:
            est = sc[csp].dropna()
            c.add("scorecard.spatial_estimable", len(est),
                  stat="cities with enough withheld stations to estimate a rank", n=len(sc),
                  source="multicity/validation_scorecard.csv", ledger="gotcha #69",
                  note="the rest are NaN, which is an uncomputed metric and NOT a measured null")
            c.add("scorecard.spatial_rho_hi", round(float(est.max()), 3), stat="max across cities",
                  n=len(est), source="multicity/validation_scorecard.csv", ledger="F.56")
            c.add("scorecard.spatial_rho_median", round(float(est.median()), 3),
                  stat="median across cities with an estimable rank", n=len(est),
                  source="multicity/validation_scorecard.csv", ledger="F.56")
            k = sc[sc.city.str.contains("Kathmandu", case=False, na=False)]
            if len(k):
                c.add("scorecard.kathmandu_spatial_rho", round(float(k[csp].iloc[0]), 3),
                      stat="Spearman rho, withheld stations", n=int(k["n"].iloc[0]),
                      source="multicity/validation_scorecard.csv", ledger="F.56",
                      note="the canonical value for this city. The figure script's own scoring "
                           "of a slightly different station set gives 0.428; one paper reports "
                           "one rank per city, and this is the panel-consistent one")
        if clv:
            c.add("scorecard.level_bias_median", round(float(sc[clv].median()), 1),
                  stat="median across cities", n=len(sc),
                  source="multicity/validation_scorecard.csv", ledger="F.9")
            c.add("scorecard.level_bias_hi", round(float(sc[clv].max()), 1), stat="max across cities",
                  n=len(sc), source="multicity/validation_scorecard.csv", ledger="F.9")

    # ── Kathmandu, the out-of-sample application of the same construction ─────────────────
    if (d := load("F8_kathmandu")):
        c.add("ktm.stations", d["stations"], stat="count", n=d["stations"],
              source="figdata/F8_kathmandu.json", ledger="F.9")
        c.add("ktm.scored_stations", d["scored_stations"], stat="count of WITHHELD stations",
              n=d["stations"], source="figdata/F8_kathmandu.json", ledger="F.9",
              note="two stations given, the rest withheld -- out of sample, unlike the Kandy cycles")
        c.add("ktm.seasonal_r", d["seasonal_r"], stat="Pearson r, monthly means", n=12,
              source="figdata/F8_kathmandu.json", ledger="F.9")
        c.add("ktm.diurnal_r", d["diurnal_r"], stat="Pearson r, hour-of-day means", n=24,
              source="figdata/F8_kathmandu.json", ledger="F.9")
        # NOT the spatial rank. The figure's own scoring gives 0.428 over 40 stations while the
        # canonical panel scorecard gives 0.392 over 39, because the two use different station
        # sets. Publishing both would put two ranks for one city in one paper, so the rank is
        # sourced from the scorecard alone (below) and the figure carries none on its face.
        c.add("ktm.level_bias_pct", d["level_bias_pct"], stat="percentage level bias",
              n=d["hours"], source="figdata/F8_kathmandu.json", ledger="F.9")

    # ── what the spatial nulls could have detected ────────────────────────────────────────
    p = REPO / "results/figures/multicity/reviewer_response_stats.json"
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        rows = d.get("embedding_power") or d.get("rows") or []
        if rows:
            mdr = [float(r["min_detectable_r"]) for r in rows]
            c.add("null.min_detectable_lo", round(min(mdr), 2),
                  stat="smallest detectable partial correlation at 80% power", n=len(rows),
                  source="multicity/reviewer_response_stats.json", ledger="F.59",
                  note="a null at this sample size is a statement about power, not about nature")
            c.add("null.min_detectable_hi", round(max(mdr), 2),
                  stat="largest detectable partial correlation at 80% power", n=len(rows),
                  source="multicity/reviewer_response_stats.json", ledger="F.59")


def confounds(c: Claims) -> None:
    """F.51-F.53. The three confounds the registered gates caught, computed from the scored file."""
    d = pd.read_csv(MOD / "ladder_revalidated.csv")
    x = d[d.bottom == "Bud0c"]
    dt = x[x.band == "deep_tropical"]
    if len(dt):
        c.add("confound.deep_tropical_lcs_pct",
              round(100.0 * float((dt.cls == "LCS").mean()), 0), stat="share of cities", n=len(dt),
              source="ladder_revalidated.csv", ledger="F.52",
              note="instrument class x band: the deep-tropical cell is LCS-dominated and the rest "
                   "reference-dominated. This confound CANNOT be sampled away")
    rest = x[(x.band.notna()) & (x.band != "deep_tropical")]
    if len(rest):
        c.add("confound.other_bands_lcs_pct",
              round(100.0 * float((rest.cls == "LCS").mean()), 0), stat="share of cities",
              n=len(rest), source="ladder_revalidated.csv", ledger="F.52")


def lur(c: Claims) -> None:
    """F.61. The land-use regression that isolates sample size as one attribution channel."""
    p = MOD / "lur_r2.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    c.add("lur.median_stations_per_city", round(float(d.n.median()), 0), stat="median", n=len(d),
          source="lur_r2.csv", ledger="F.61",
          note="a point-to-point LUR fails on its own terms at this many stations -- far below "
               "what such designs require, which is how sample size is isolated in section 5.5")
    c.add("lur.cities", len(d), stat="count", n=len(d), source="lur_r2.csv", ledger="F.61")
    c.add("lur.predictors", int(d.n_pred.max()), stat="max", n=len(d), source="lur_r2.csv",
          ledger="F.61")


def donor(c: Claims) -> None:
    """F.54. The independent-background check, re-run 2026-09-05 on the corrected Bud0c rung.

    SOURCE CHANGED. This read `independent_background.csv`, which was scored on the pre-F.84
    bottom rung. Both of its arms shared that defect so its recovery FRACTION was largely
    protected, but its absolute gains sat against an artificially weak baseline and could not be
    quoted beside the current ladder. It now reads the re-run.

    The recovery fraction moved 79 -> 73 on the corrected rung. So the ratio was PARTIALLY
    protected, not fully: a stronger bottom rung leaves less headroom for any background to
    recover, and the independent one loses more of it than the own-network one. The conclusion
    is unchanged and the margin is smaller.

    Only ONE recovery statistic is published, the median of per-city ratios, matching every
    other ladder gain in this project. A ratio of medians gives 78 on the same file, and
    publishing both would put two numbers for one quantity into one document.
    """
    p = MOD / "independent_background_revalidated.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    dd = d[d.status == "ok"] if "status" in d.columns else d[d.donor.notna()]
    if not len(dd):
        return
    src = "independent_background_revalidated.csv"
    c.add("donor.pairs", len(dd), stat="count", n=len(dd), source=src, ledger="F.54",
          note="cities with an admissible independent donor in the 30-300 km window")
    c.add("donor.no_donor", int((d.status == "no donor in range").sum()) if "status" in d.columns
          else None, stat="count", n=int(d.city.nunique()), source=src, ledger="F.54",
          note="reported rather than dropped: the usable subsample is biased toward regions "
               "with dense city coverage, and the deep-tropical cell is the thinnest")
    c.add("donor.median_km", int(round(float(dd.d_km.median()))), stat="median", n=len(dd),
          source=src, ledger="F.54")

    def frac(sub: pd.DataFrame) -> pd.Series:
        k = 100.0 * (sub.rmse_Bud2 - sub.rmse_Bud3_indep) / (sub.rmse_Bud2 - sub.rmse_Bud3)
        return k.replace([np.inf, -np.inf], np.nan).dropna()

    keep = frac(dd)
    if len(keep):
        c.add("donor.gain_reproduced_pct", int(round(float(keep.median()))),
              stat="median of per-city ratios", n=len(keep), source=src, ledger="F.54",
              note="share of the background rung's gain reproduced by a genuinely INDEPENDENT "
                   "network. This BOUNDS the same-network artefact from above rather than "
                   "measuring it: the donors sit 30-300 km out while the own-network ring sits "
                   "5-15 km out, so independence is confounded with distance")

    near, far = dd[dd.d_km <= dd.d_km.median()], dd[dd.d_km > dd.d_km.median()]
    for lab, sub in (("near", near), ("far", far)):
        k = frac(sub)
        if len(k):
            c.add(f"donor.reproduced_{lab}", int(round(float(k.median()))),
                  stat="median of per-city ratios within the distance half", n=len(k),
                  source=src, ledger="F.54",
                  note="recovery falls with donor distance, which is the reason the residual "
                       "gap cannot be attributed to same-network sharing")
            c.add(f"donor.km_{lab}", int(round(float(sub.d_km.median()))),
                  stat="median donor distance in the half", n=len(sub), source=src, ledger="F.54")

    dt = dd[dd.band == "deep_tropical"] if "band" in dd.columns else dd.iloc[:0]
    k = frac(dt)
    if len(k):
        c.add("donor.reproduced_deep_tropical", int(round(float(k.median()))),
              stat="median of per-city ratios, deep-tropical band", n=len(k),
              source=src, ledger="F.54",
              note="Kandy's own band, and the weakest cell in the test: n is small and its "
                   "donors are the furthest away, so the independent evidence for the "
                   "background rung is thinnest exactly where the demonstration city sits")
        c.add("donor.km_deep_tropical", int(round(float(dt.d_km.median()))),
              stat="median donor distance, deep-tropical band", n=len(dt), source=src,
              ledger="F.54")


def identifiability(c: Claims) -> None:
    """C5. P4. Report the honest cases; flag the grid artefacts rather than calling them identified."""
    p = MOD / "p4_identifiability.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    zero_width = (np.isclose(d.lo95, d.hi95)) & (d.status == "identified")
    c.add("p4.rows", len(d), stat="count", n=len(d), source="p4_identifiability.csv", ledger="F.75")
    c.add("p4.zero_width_identified", int(zero_width.sum()), stat="count", n=len(d),
          source="p4_identifiability.csv", ledger="F.75",
          note="C5 DEFECT: lo95 == hi95 is a single grid cell, not a profile-likelihood interval. "
               "These must be relabelled 'grid-limited' or the grid refined before P4 is claimed.")
    c.add("p4.unidentified", int((d.status == "UNIDENTIFIED").sum()), stat="count", n=len(d),
          source="p4_identifiability.csv", ledger="F.75",
          note="the honest results, and the interesting ones -- lead with these")
    c.add("p4.saturated", int(d.saturated.sum()), stat="count", n=len(d),
          source="p4_identifiability.csv", ledger="F.75")
    if "grid" in d.columns:
        c.add("p4.grid", int(d.grid.max()), stat="profile grid points", n=len(d),
              source="p4_identifiability.csv", ledger="C5 / plan 2026-09-01",
              note="C5: was 7. At 7 points a profile with one point under the chi2 threshold "
                   "gave lo95 == hi95 and was scored `identified`.")
    if "grid_limited" in set(d.status):
        c.add("p4.grid_limited", int((d.status == "grid-limited").sum()), stat="count", n=len(d),
              source="p4_identifiability.csv", ledger="C5 / plan 2026-09-01",
              note="profiles whose interval is narrower than the grid can resolve -- reported "
                   "as such rather than as `identified`")
    c.add("p4.identified", int((d.status == "identified").sum()), stat="count", n=len(d),
          source="p4_identifiability.csv", ledger="C5 / plan 2026-09-01",
          note="C5: 19 at grid 7, of which 11 rested on a zero-width interval")

    # s_exp carries F.77's conclusion that the panel cannot justify moving it off 1.0. At grid 7
    # that rested on zero-width intervals; the refined profiles make it a real result.
    se = d[d.param == "s_exp"]
    if len(se):
        holds = int(((se.lo95 <= 1.0) & (se.hi95 >= 1.0)).sum())
        c.add("p4.s_exp_intervals_containing_1", holds, stat="count", n=len(se),
              source="p4_identifiability.csv", ledger="F.77 / C5",
              note="every profile interval for s_exp contains 1.0, so keeping s_exp = 1.0 is "
                   "supported by an interval rather than by a grid artefact")
        c.add("p4.s_exp_median_box_fraction", round(float(se.box_fraction.median()), 3),
              stat="median", n=len(se), source="p4_identifiability.csv", ledger="F.77 / C5",
              note="the narrowest parameter in the model -- F.77's 'the one the data can "
                   "constrain' survives the grid refinement")


# ── driver ────────────────────────────────────────────────────────────────────────────────



def kandy_model_config(c: Claims) -> None:
    """Configuration constants of the deployed Kandy chain, read from the code that uses them."""
    import io
    import re
    for tag, path, name, note in (
            ("config.kappa", REPO / "src/stage1_satml/decomp/build_m_confinement.py", "KAPPA",
             "confinement amplitude; a physical prior, not fitted"),
            ("config.h_ridge_m", REPO / "src/stage1_satml/decomp/build_m_confinement.py", "H_RIDGE_M",
             "effective ridge height for the confinement trapping weight"),
            ("config.b_marine", REPO / "scripts/build_additive_field_v2.py", "B_MARINE",
             "background on six-hourly arrivals classed as marine (ug/m3)")):
        m = re.search(rf"^{name}\s*=\s*([0-9.]+)", io.open(path, encoding="utf-8").read(), re.M)
        assert m, f"{name} not found in {path}"
        c.add(tag, float(m.group(1)), stat="configuration constant", n=1,
              source=str(path.relative_to(REPO)), ledger="F.125", note=note)


def kandy_model_rung(c: Claims) -> None:
    """The deployed Kandy temporal anchor scored as a rung of the ladder (EXPLORATORY, F.125;
    spec docs/kandy_model_rung_spec_2026-10-10.md, scripts/ladder_v2_kandy_model.py)."""
    f = MOD / "ladder_v2" / "kandy_model_summary.json"
    if not f.exists():
        return
    S = json.load(open(f, encoding="utf-8"))
    c.add("v2.km.cities_scored", int(S["cities_scored"]), stat="count", n=int(S["cities_scored"]),
          source=f.name, ledger="F.125")
    for use in ("reconstruction", "prospective"):
        for scope in ("union", "confirmation"):
            for col, v in S.get(f"{use}.{scope}", {}).items():
                tag = f"v2.km.{use[:4]}.{scope[:4]}.{col}"
                c.add(tag + ".median", round(v["median"], 3), stat="median over cities of the per-city median over splits",
                      n=v["n"], source=f.name, ledger="F.125", note="exploratory")
                c.add(tag + ".lo", round(v["cluster"][0], 3), stat="2.5th percentile, cluster bootstrap over networks",
                      n=v["n"], source=f.name, ledger="F.125")
                c.add(tag + ".hi", round(v["cluster"][1], 3), stat="97.5th percentile, cluster bootstrap over networks",
                      n=v["n"], source=f.name, ledger="F.125")
                c.add(tag + ".n", v["n"], stat="cities", n=v["n"], source=f.name, ledger="F.125")
                c.add(tag + ".pos", v["positive"], stat="cities with a positive value", n=v["n"], source=f.name,
                      ledger="F.125")



def review2(c: Claims) -> None:
    """Second external review (2026-10-10, F.126): humidity scenario and the dispersion benchmark."""
    f = DEC / "rh_scenario_summary.csv"
    if f.exists():
        S = pd.read_csv(f, index_col=0)
        for row, tag in (("f", "f"), ("T_peak_trough", "peak_trough"), ("T_night_midday", "night_midday"),
                         ("T_season_swing", "season_swing"), ("cov90", "cov90"), ("cov90_recentred", "cov90_rec"),
                         ("daily_r", "daily_r"), ("daily_rmse", "daily_rmse")):
            for sc in ("production", "hourly_rh"):
                c.add(f"rh2.{sc}.{tag}", round(float(S.loc[row, sc]), 3), stat="mean over 2019-2023",
                      n=5, source=f.name, ledger="F.126", note="exploratory scenario; production is the identity")
    f = MOD / "r2b_dispersion_benchmark.csv"
    if f.exists():
        d = pd.read_csv(f); m = d[d.city == "MEDIAN"].iloc[0]; body = d[d.city != "MEDIAN"]
        for col, tag in (("rho_S", "rho_S"), ("rho_C", "rho_C"), ("rho_BU", "rho_BU"),
                         ("contrast_obs", "contrast_obs"), ("contrast_S", "contrast_S"), ("contrast_C", "contrast_C"),
                         ("C_minus_S_median", "C_minus_S"), ("BU_minus_S_median", "BU_minus_S"),
                         ("BU_minus_C_median", "BU_minus_C")):
            c.add(f"r2b.{tag}", round(float(m[col]), 3), stat="median over cities", n=len(body),
                  source=f.name, ledger="F.126")
        for k in ("C_minus_S", "BU_minus_S", "BU_minus_C"):
            c.add(f"r2b.{k}_wins", int(m[f"{k}_wins"]), stat="cities where the first arm ranks higher",
                  n=int(m[f"{k}_n"]), source=f.name, ledger="F.126")
        c.add("r2b.cities", len(body), stat="count", n=len(body), source=f.name, ledger="F.126")



def kandy_external_2026_10_11(c: Claims) -> None:
    """F.128: NBRO daily record digitised from Nirmani et al. 2025; leave-one-sensor-out; level range. EXPLORATORY."""
    f = REPO / "data" / "external" / "nbro" / "nirmani2025_kandy_check.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        for y in ("2021", "2022"):
            c.add(f"nbrod.digit.{y}.mean", round(S[y]["digitised_mean"], 1), stat="mean of digitised daily values",
                  n=S[y]["days"], source=f.name, ledger="F.128")
            c.add(f"nbrod.digit.{y}.diff_pct", S[y]["diff_pct"], stat="digitised vs published annual mean (%)",
                  n=S[y]["days"], source=f.name, ledger="F.128")
            c.add(f"nbrod.digit.{y}.days", S[y]["days"], stat="days recovered", n=S[y]["days"], source=f.name, ledger="F.128")
    f = DEC / "kandy_nbro_daily_check.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        c.add("nbrod.days", S["days"], stat="matched days", n=S["days"], source=f.name, ledger="F.128")
        for scope in ("all", "sensors_reported", "sensors_absent"):
            for arm in ("model_cell", "monthly_climatology_benchmark"):
                v = S[scope][arm]
                for k in ("r", "rmse", "bias_pct", "n"):
                    c.add(f"nbrod.{scope}.{arm}.{k}", round(v[k], 3) if k != "n" else v[k],
                          stat=f"daily {k}", n=v["n"], source=f.name, ledger="F.128")
        c.add("nbrod.monthly.r", round(S["monthly"]["r"], 3), stat="r of monthly means", n=S["monthly"]["n"],
              source=f.name, ledger="F.128")
        if "climatology_r" in S:
            for k in ("climatology_r", "monthly_r_2021", "monthly_r_2022", "anomaly_daily_r"):
                c.add(f"nbrod.{k}", round(S[k], 3), stat=k, n=S["days"], source=f.name, ledger="F.128")
    f = REPO / "data" / "processed" / "stage1_v3" / "training" / "kandy_loso_test.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        for key, tag in (("test_12451", "akurana"), ("test_33495", "hantana")):
            v = S[key]
            for lvl in ("hourly", "daily"):
                for arm in ("pred", "prior_only"):
                    c.add(f"loso.{tag}.{lvl}.{arm}.r", round(v[f"{lvl}.{arm}"]["r"], 3), stat=f"{lvl} r on the held-out sensor",
                          n=v[f"{lvl}.{arm}"]["n"], source=f.name, ledger="F.128")
            c.add(f"loso.{tag}.diurnal_r", round(v["diurnal_r.pred"], 3), stat="diurnal-cycle r", n=24,
                  source=f.name, ledger="F.128")
    f = DEC / "kandy_level_range.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        for scope in ("all", "tropical"):
            v = S[scope]
            c.add(f"lvl.{scope}.n", v["n"], stat="cities", n=v["n"], source=f.name, ledger="F.128")
            for p in ("25", "50", "75"):
                c.add(f"lvl.{scope}.bias_p{p}", v["bias_pct"][p], stat=f"satellite-level bias, {p}th percentile (%)",
                      n=v["n"], source=f.name, ledger="F.128")
            c.add(f"lvl.{scope}.iqr_lo", v["iqr_range"][0], stat="Kandy level, lower end (IQR of bias)", n=v["n"], source=f.name, ledger="F.128")
            c.add(f"lvl.{scope}.iqr_hi", v["iqr_range"][1], stat="Kandy level, upper end (IQR of bias)", n=v["n"], source=f.name, ledger="F.128")
            c.add(f"lvl.{scope}.p10p90_lo", v["p10_p90_range"][0], stat="Kandy level, lower end (p10-p90)", n=v["n"], source=f.name, ledger="F.128")
            c.add(f"lvl.{scope}.p10p90_hi", v["p10_p90_range"][1], stat="Kandy level, upper end (p10-p90)", n=v["n"], source=f.name, ledger="F.128")
            c.add(f"lvl.{scope}.who_lo", v["iqr_range_times_who"][0], stat="lower end in multiples of the WHO guideline",
                  n=v["n"], source=f.name, ledger="F.128")


def cea_reference(c: Claims) -> None:
    """F.130: the delivered field against the CEA Kandy regulatory station (AAQMS), 2019-2023; and the Attanayake
    low-cost site recomputed from the delivered field (replaces a hand-typed F.65 value). EXPLORATORY."""
    f = DEC / "kandy_cea_reference_check.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        c.add("cea.days", S["days"], stat="matched station days, 2019-2023", n=S["days"], source=f.name, ledger="F.130")
        b = S["monthly_climatology_benchmark"]
        c.add("cea.bench.r", round(b["r"], 2), stat="daily r of the station's own monthly climatology", n=b["n"],
              source=f.name, ledger="F.130")
        for arm, tag in (("delivered", "del"), ("satellite_level", "sat"), ("dispersed_previous", "disp")):
            if arm not in S:
                continue
            o = S[arm]
            for scope in ("all", "sensors_reported", "sensors_absent", "calibration_2019_2021H1", "held_out_2022_2023"):
                if scope not in o:
                    continue
                v = o[scope]
                for k, nd in (("r", 2), ("rmse", 1), ("bias_pct", 0), ("obs_mean", 1), ("model_mean", 1), ("n", None)):
                    c.add(f"cea.{tag}.{scope}.{k}", (int(round(v[k])) if nd == 0 else round(v[k], nd)) if nd is not None else v[k], stat=f"daily {k}",
                          n=v["n"], source=f.name, ledger="F.130")
            for k in ("climatology_r", "monthly_r", "anomaly_daily_r"):
                c.add(f"cea.{tag}.{k}", round(o[k], 2), stat=k, n=o["all"]["n"], source=f.name, ledger="F.130")
            for y, v in o["by_year"].items():
                for k, nd in (("r", 2), ("bias_pct", 0), ("obs_mean", 1), ("model_mean", 1), ("n", None)):
                    c.add(f"cea.{tag}.{y}.{k}", (int(round(v[k])) if nd == 0 else round(v[k], nd)) if nd is not None else v[k], stat=f"daily {k}, {y}",
                          n=v["n"], source=f.name, ledger="F.130")
        if "hourly" in S:
            H = S["hourly"]
            c.add("cea.hourly.hours", H["hours"], stat="station hours", n=H["hours"], source=f.name, ledger="F.130")
            c.add("cea.hourly.o3_peak_hour", S["hourly_o3_peak_hour_local"], stat="local hour of the ozone maximum "
                  "(3-h mean): the timestamp check", n=H["hours"], source=f.name, ledger="F.130",
                  note="platform stamps are UTC; shifted +05:30")
            # production = the delivered anchor (since F.137 its cycle is fitted to this station on 2019-01..2021-06, so
            # the all-years comparison is partly in-sample; hourly_held_out is the independent one); before_f137 = the
            # FECT-shaped anchor; hourly_rh = the humidity scenario on the FECT-shaped anchor
            for blk, pre in (("hourly", "cea.hourly"), ("hourly_held_out", "cea.hourlyho")):
                if blk not in S:
                    continue
                H = S[blk]
                for arm in [a for a in ("station", "production", "before_f137", "hourly_rh") if a in H]:
                    for k in ("peak07_over_midday", "night_over_midday"):
                        c.add(f"{pre}.{arm}.{k}", round(H[arm][k], 2), stat=f"{blk}: {k}", n=H["hours"], source=f.name,
                              ledger="F.130 / F.137")
                    for k in ("min_hour", "max_hour"):
                        c.add(f"{pre}.{arm}.{k}", H[arm][k], stat=f"{blk}: {k}", n=H["hours"], source=f.name,
                              ledger="F.130 / F.137")
                    if arm != "station":
                        c.add(f"{pre}.{arm}.shape_r", round(H[arm]["shape_r"], 2), stat=f"{blk}: diurnal-shape r vs station",
                              n=24, source=f.name, ledger="F.130 / F.137")
    f = REPO / "data" / "processed" / "stage1_v3" / "cea_level_beta.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        c.add("ceabeta.beta", round(S["beta"], 2), stat="level factor fitted to the CEA station, 2019-01..2021-06",
              n=S["days"], source=f.name, ledger="F.132")
        c.add("ceabeta.lo", round(S["ci95"][0], 2), stat="95% month-block bootstrap, lower", n=S["days"], source=f.name, ledger="F.132")
        c.add("ceabeta.hi", round(S["ci95"][1], 2), stat="95% month-block bootstrap, upper", n=S["days"], source=f.name, ledger="F.132")
        c.add("ceabeta.days", S["days"], stat="calibration days", n=S["days"], source=f.name, ledger="F.132")
        c.add("ceabeta.months", S["months"], stat="calibration months", n=S["days"], source=f.name, ledger="F.132")
    f = DEC / "kandy_cea_split_score.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        n = S["held_out_days"]
        c.add("ceasplit.days", n, stat="held-out days 2022-10..2023", n=n, source=f.name, ledger="F.132")
        c.add("ceasplit.months", S["held_out_months"], stat="held-out months", n=n, source=f.name, ledger="F.132")
        for k, tag in (("bias_reanchored", "bias_re"), ("bias_satellite", "bias_sat"), ("rmse_change_pct", "rmse_change")):
            v = S[k]
            for i, sfx in ((0, ""), (1, ".lo"), (2, ".hi")):
                c.add(f"ceasplit.{tag}{sfx}", int(round(v[i])), stat=f"{k} (point, 95% month-block bootstrap)",
                      n=n, source=f.name, ledger="F.132")
        if "level_range" in S:
            L = S["level_range"]
            c.add("ceabeta.level_lo", round(L["min_lo"], 1), stat="lowest annual basin mean at the lower end of beta's interval",
                  n=5, source=f.name, ledger="F.132")
            c.add("ceabeta.level_hi", round(L["max_hi"], 1), stat="highest annual basin mean at the upper end of beta's interval",
                  n=5, source=f.name, ledger="F.132")
            c.add("ceabeta.who_lo", round(L["who_multiple_lo"], 1), stat="lowest annual mean, lower end, in multiples of WHO 5",
                  n=5, source=f.name, ledger="F.132")
        e = S["extension_2024_2026"]
        c.add("ceasplit.ext_bias", int(round(e["bias_pct"])), stat="re-anchored extension vs station, 2024-2026 (%)",
              n=e["days"], source=f.name, ledger="F.132")
    f = DEC / "kandy_cea_attribution.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        n = S["shared_days"]
        c.add("ceaatt.days", n, stat="days with both the station and FECT Akurana", n=n, source=f.name, ledger="F.131")
        for k in ("obs", "akurana", "T_basin", "delivered"):
            c.add(f"ceaatt.mean.{k}", round(S["means"][k], 1), stat="mean on shared days", n=n, source=f.name, ledger="F.131")
        for k in ("akurana", "T_basin", "delivered"):
            c.add(f"ceaatt.pct.{k}", int(round(S["pct_vs_station"][k])), stat="per cent vs the station", n=n, source=f.name, ledger="F.131")
            c.add(f"ceaatt.r.{k}", round(S["r_vs_station"][k], 2), stat="daily r vs the station", n=n, source=f.name, ledger="F.131")
        for k, v in S["cea_over_fect"].items():
            c.add(f"ceaatt.ratio.{k}", round(v["median_ratio"], 2), stat="median daily station/sensor ratio", n=v["n"],
                  source=f.name, ledger="F.131")
            c.add(f"ceaatt.ratio.{k}.n", v["n"], stat="days", n=v["n"], source=f.name, ledger="F.131")
        for y, v in S["vand_city_vs_station"].items():
            c.add(f"ceaatt.vand.{y}.pct", int(round(v["pct"])), stat="satellite level at the city pixel vs the station (%)",
                  n=1, source=f.name, ledger="F.131")
    f = DEC / "kandy_cea_reference_check_ext.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        o = S["delivered"]
        c.add("ceaext.days", S["days"], stat="matched days 2024-2026, extension tier", n=S["days"], source=f.name, ledger="F.131")
        c.add("ceaext.bench.r", round(S["monthly_climatology_benchmark"]["r"], 2), stat="station's own monthly climatology r",
              n=S["days"], source=f.name, ledger="F.131")
        for k, nd in (("r", 2), ("bias_pct", 0), ("obs_mean", 1), ("model_mean", 1)):
            c.add(f"ceaext.all.{k}", (int(round(o["all"][k])) if nd == 0 else round(o["all"][k], nd)), stat=f"daily {k}", n=o["all"]["n"], source=f.name, ledger="F.131")
        for k in ("climatology_r", "monthly_r", "anomaly_daily_r"):
            c.add(f"ceaext.{k}", round(o[k], 2), stat=k, n=o["all"]["n"], source=f.name, ledger="F.131")
        if "hourly" in S:
            H = S["hourly"]
            c.add("ceaext.hourly.hours", H["hours"], stat="station hours", n=H["hours"], source=f.name, ledger="F.131")
            for arm in ("station", "production"):
                for k in ("peak07_over_midday", "night_over_midday"):
                    c.add(f"ceaext.hourly.{arm}.{k}", round(H[arm][k], 2), stat=k, n=H["hours"], source=f.name, ledger="F.131")
            c.add("ceaext.hourly.production.shape_r", round(H["production"]["shape_r"], 2), stat="diurnal-shape r",
                  n=24, source=f.name, ledger="F.131")
    # F.134: the local fraction measured two ways (exploratory, spec committed before scoring)
    f = DEC / "local_fraction_e1.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        cal = S["calibration_battaramulla"]
        c.add("lfs.cal.days", cal["days"], stat="co-located days, Battaramulla", n=cal["days"], source=f.name, ledger="F.134")
        c.add("lfs.cal.r", round(cal["r"], 2), stat="IQAir vs reference AAQMS daily r", n=cal["days"], source=f.name, ledger="F.134")
        for k, tag in (("primary_median_near", "e1med"), ("sens_min_near", "e1min"), ("sens_island_median", "e1isl"),
                       ("sens_uncalibrated_median_near", "e1unc")):
            v = S[k]
            c.add(f"lfs.{tag}.f", round(v["f"], 2), stat=f"urban-increment local share ({k})", n=v["days"], source=f.name, ledger="F.134")
            c.add(f"lfs.{tag}.lo", round(v["ci95"][0], 2), stat="95% month-block bootstrap, lower", n=v["days"], source=f.name, ledger="F.134")
            c.add(f"lfs.{tag}.hi", round(v["ci95"][1], 2), stat="95% month-block bootstrap, upper", n=v["days"], source=f.name, ledger="F.134")
        c.add("lfs.e1.days", S["primary_median_near"]["days"], stat="matched days", n=S["primary_median_near"]["days"], source=f.name, ledger="F.134")
        c.add("lfs.e1.months", S["primary_median_near"]["months"], stat="matched months", n=S["primary_median_near"]["days"], source=f.name, ledger="F.134")
        c.add("lfs.e1.sites", sum(1 for v in S["sites"].values() if v["near"]), stat="regional sites within 150 km", n=1, source=f.name, ledger="F.134")
        c.add("lfs.model.ext_cell", round(S["model_extension_same_days"]["f_model_cell"], 2), stat="model f at the station cell, extension, E1 days",
              n=S["model_extension_same_days"]["days"], source=f.name, ledger="F.134")
        c.add("lfs.model.del_cell_months", round(S["model_delivered_same_months"]["f_model_cell"], 2),
              stat="model f at the station cell, delivered 2019-2023, E1 months", n=1, source=f.name, ledger="F.134")
    f = DEC / "local_fraction_e2.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        for k in ("co_p5", "co_p10", "no2_p5", "no2_p10", "co_p5_heldout", "no2_p5_heldout"):
            if k not in S:
                continue
            v = S[k]
            c.add(f"lfs.e2.{k}.f", round(v["f"], 2), stat=f"tracer-intercept local share ({k})", n=v["hours"], source=f.name, ledger="F.134")
            if "ci95_exploratory" in v:
                c.add(f"lfs.e2.{k}.lo", round(v["ci95_exploratory"][0], 2), stat="95% month bootstrap, lower", n=v["hours"], source=f.name, ledger="F.134")
                c.add(f"lfs.e2.{k}.hi", round(v["ci95_exploratory"][1], 2), stat="95% month bootstrap, upper", n=v["hours"], source=f.name, ledger="F.134")
        c.add("lfs.e2.months", S["co_p5"]["months"], stat="months used", n=S["co_p5"]["hours"], source=f.name, ledger="F.134")
        c.add("lfs.e2.hours", S["co_p5"]["hours"], stat="hours used", n=S["co_p5"]["hours"], source=f.name, ledger="F.134")
        if "co_p5_heldout" in S:
            c.add("lfs.e2.heldout.months", S["co_p5_heldout"]["months"], stat="held-out months (2022-10 on)",
                  n=S["co_p5_heldout"]["hours"], source=f.name, ledger="F.134")
            c.add("lfs.model.e2_heldout_cell", round(S["model_same_hours_heldout"]["f_model_cell"], 2),
                  stat="model f at the station cell, held-out tracer hours", n=S["model_same_hours_heldout"]["hours"],
                  source=f.name, ledger="F.134")
        m = S["model_same_hours"]
        c.add("lfs.model.e2_cell", round(m["f_model_cell"], 2), stat="model f at the station cell, E2 hours", n=m["hours"], source=f.name, ledger="F.134")
        c.add("lfs.model.e2_basin", round(m["f_model_basin"], 2), stat="model basin f, E2 hours", n=m["hours"], source=f.name, ledger="F.134")
    f = DEC / "local_fraction_e3.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        c.add("lfs.e3.D", round(S["D_weather_adjusted"], 2), stat="curfew effect, weather-adjusted", n=S["curfew_days"], source=f.name, ledger="F.134")
        c.add("lfs.e3.lo", round(S["D_ci95"][0], 2), stat="95% bootstrap, lower", n=S["curfew_days"], source=f.name, ledger="F.134")
        c.add("lfs.e3.hi", round(S["D_ci95"][1], 2), stat="95% bootstrap, upper", n=S["curfew_days"], source=f.name, ledger="F.134")
        c.add("lfs.e3.raw", round(S["D_raw"], 2), stat="curfew effect, raw", n=S["curfew_days"], source=f.name, ledger="F.134")
        c.add("lfs.e3.days", S["curfew_days"], stat="curfew days", n=S["curfew_days"], source=f.name, ledger="F.134")
    f = DEC / "kandy_attanayake_pixel.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        c.add("attan.model_pixel", round(S["model_pixel"], 1), stat="delivered field at the site, 2022-11-02..2023-12-31",
              n=S["hours"], source=f.name, ledger="F.130")
        c.add("attan.diff_pct", int(round(S["diff_pct"])), stat="model vs published 19.49 (%)", n=S["hours"],
              source=f.name, ledger="F.130")


def improvement_2026_10_20(c: Claims) -> None:
    """F.139-F.141 (2026-10-20): the field against no-model baselines on held-out CEA days; interval coverage by
    pollution level; the assumed spatial pattern against a uniform field; per-year level factors."""
    f = DEC / "kandy_cea_baseline_tournament.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        n = S["n_held_out_days"]
        for arm, tag in (("field", "field"), ("clim_month", "clim"), ("geoscf_lin", "geoscf"), ("cams_ratio", "cams")):
            h = S["arms"][arm]["held_out"]
            c.add(f"ceabase.{tag}.r", round(h["r"], 2), stat=f"held-out daily r, {arm}", n=n, source=f.name, ledger="F.139")
            c.add(f"ceabase.{tag}.anom_r", round(h["anomaly_r"], 2), stat=f"held-out within-month r, {arm}", n=n,
                  source=f.name, ledger="F.139")
            c.add(f"ceabase.{tag}.rmse", round(h["rmse"], 2), stat=f"held-out daily RMSE, {arm}", n=n, source=f.name,
                  ledger="F.139")
        for arm, tag in (("clim_month", "clim"), ("geoscf_lin", "geoscf"), ("cams_ratio", "cams")):
            v = S["paired"][arm]
            for k, x in (("mean", v["mean_sq_err_advantage_of_field"]), ("lo", v["ci95"][0]), ("hi", v["ci95"][1])):
                c.add(f"ceabase.vs_{tag}.{k}", round(x, 1), stat=f"paired daily squared-error advantage of the field over "
                      f"{arm} (7-day block bootstrap)", n=n, source=f.name, ledger="F.139")
        c.add("ceabase.days", n, stat="held-out CEA days", n=n, source=f.name, ledger="F.139")
    f = DEC / "kandy_cea_interval_by_level.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        v = S["obs_above_35"]
        c.add("ceaiv.held.above35.coverage", round(v["coverage"] * 100, 1), stat="held-out hourly coverage, station "
              "above 35", n=v["n"], source=f.name, ledger="F.140")
        c.add("ceaiv.held.above35.n", v["n"], stat="held-out hours above 35", n=v["n"], source=f.name, ledger="F.140")
        v = S["by_obs_quintile"]["Q5"]
        c.add("ceaiv.held.q5.coverage", round(v["coverage"] * 100, 1), stat="held-out hourly coverage, top quintile",
              n=v["n"], source=f.name, ledger="F.140")
    f = DEC / "kandy_cea_uniform_field.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        h = S["held_out"]
        c.add("ceauni.lift_pct", round(100 * (S["lift_station_over_basin"] - 1), 1), stat="station cell over basin mean (%)",
              n=None, source=f.name, ledger="F.140")
        c.add("ceauni.held.cell_r", round(h["station_cell"]["r"], 2), stat="held-out daily r, station cell",
              n=h["station_cell"]["n"], source=f.name, ledger="F.140")
        c.add("ceauni.held.uniform_r", round(h["uniform"]["r"], 2), stat="held-out daily r, uniform field",
              n=h["uniform"]["n"], source=f.name, ledger="F.140")
        for k, x in (("mean", h["sq_err_advantage_of_pattern"]), ("lo", h["ci95"][0]), ("hi", h["ci95"][1])):
            c.add(f"ceauni.held.adv.{k}", round(x, 1), stat="paired squared-error advantage of the pattern, held out",
                  n=h["station_cell"]["n"], source=f.name, ledger="F.140")
    f = DEC / "kandy_cea_reference_check.json"
    if f.exists():
        by = json.load(open(f, encoding="utf-8"))["satellite_level"]["by_year"]
        fac = {int(y): v["obs_mean"] / v["model_mean"] for y, v in by.items()}
        c.add("ceayear.factor_min", round(min(fac.values()), 2), stat="lowest single-year obs/model factor, satellite level",
              n=None, source=f.name, ledger="F.141")
        c.add("ceayear.factor_max", round(max(fac.values()), 2), stat="highest single-year obs/model factor, satellite level",
              n=None, source=f.name, ledger="F.141")


def controlled_rh_kappa(c: Claims) -> None:
    """F.142 / F.143 (2026-10-20): controlled experiments on the confinement strength and the humidity label
    (spec docs/spec_controlled_rh_kappa_2026-10-20.md, 246a89a)."""
    E = REPO / "data" / "processed" / "experiments" / "rh_kappa_2026-10-20"
    f = E / "kappa_results.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        assert max(S["parity"].values()) < 1e-3, "kappa control arm failed parity"
        for k, tag in (("0.0", "k0"), ("0.15", "k15"), ("0.45", "k45")):
            a = S["arms"][k]
            n = a["cea_held_out"]["n"]
            c.add(f"kap.{tag}.night_contrast", round(a["night_p90_p10"], 2), stat=f"night (00-05) p90/p10, kappa {k}",
                  n=None, source=f.name, ledger="F.142")
            c.add(f"kap.{tag}.annual_contrast", round(a["annual_p90_p10"], 2), stat=f"annual p90/p10, kappa {k}",
                  n=None, source=f.name, ledger="F.142")
            c.add(f"kap.{tag}.expo_uplift", round(a["exposure_dynamic_uplift_pct"], 1),
                  stat=f"dynamic exposure over area mean (%), kappa {k}", n=None, source=f.name, ledger="F.142")
            c.add(f"kap.{tag}.cea_r", round(a["cea_held_out"]["r"], 2), stat=f"CEA held-out daily r, kappa {k}", n=n,
                  source=f.name, ledger="F.142")
            if "paired_vs_control" in a:
                v = a["paired_vs_control"]
                for kk, x in (("mean", v["mean"]), ("lo", v["ci95"][0]), ("hi", v["ci95"][1])):
                    c.add(f"kap.{tag}.paired.{kk}", round(x, 1), stat=f"paired daily squared error, kappa {k} minus 0.15",
                          n=n, source=f.name, ledger="F.142")
        att = [a["attanayake_diff_pct"] for a in S["arms"].values()]
        c.add("kap.attan_lo", int(round(max(att))), stat="Attanayake site, model vs published (%), least negative arm",
              n=None, source=f.name, ledger="F.142")
        c.add("kap.attan_hi", int(round(min(att))), stat="Attanayake site, model vs published (%), most negative arm",
              n=None, source=f.name, ledger="F.142")
        c.add("kap.kmax_over_prior", round(0.45 / 0.15), stat="largest tested kappa over the prior", n=None,
              source=f.name, ledger="F.142")
    f = E / "rh_results.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        assert all(v["T_rel_max"] < 1e-4 and v["B_max"] < 1e-3 for v in S["parity"].values()), "rh control failed parity"
        c.add("rhx.train_rows", S["n_train_rows"], stat="training hours", n=S["n_train_rows"], source=f.name, ledger="F.143")
        c.add("rhx.nomet_rows", S["n_clim_rows_without_met"], stat="labelled hours without meteorology", n=None,
              source=f.name, ledger="F.143")
        for arm, tag in (("control_const_rh", "const"), ("hourly_rh", "hourly")):
            a = S["arms"][arm]; h = a["cea_held_out"]; hh = a["held_out_hourly"]
            for k, v, nd, st in (("f", a["f_mean"], 3, "local fraction, mean of 2019-2023"),
                                  ("daily_r", h["r"], 2, "CEA held-out daily r"),
                                  ("anom_r", h["anomaly_r"], 2, "CEA held-out within-month r"),
                                  ("rmse", h["rmse"], 2, "CEA held-out daily RMSE"),
                                  ("monthclim_r", a["cea_month_climatology_r"], 2, "month-climatology r against CEA"),
                                  ("night_midday", hh["model"]["night_over_midday"], 2, "held-out hourly night/midday"),
                                  ("peak_midday", hh["model"]["peak07_over_midday"], 2, "held-out hourly 07/midday"),
                                  ("label_night_midday", a["label_night_over_midday"], 2, "label's own night/midday"),
                                  ("label_swing", a["label_season_swing"], 2, "label's highest over lowest month")):
                c.add(f"rhx.{tag}.{k}", round(v, nd), stat=f"{st}, {arm}", n=h["n"], source=f.name, ledger="F.143")
        st = S["arms"]["control_const_rh"]["held_out_hourly"]["station"]
        c.add("rhx.station.night_midday", round(st["night_over_midday"], 2), stat="station held-out night/midday",
              n=None, source=f.name, ledger="F.143")
        c.add("rhx.station.peak_midday", round(st["peak07_over_midday"], 2), stat="station held-out 07/midday",
              n=None, source=f.name, ledger="F.143")
        v = S["paired_treatment_minus_control"]
        for k, x in (("mean", v["mean"]), ("lo", v["ci95"][0]), ("hi", v["ci95"][1])):
            c.add(f"rhx.paired.{k}", round(x, 1), stat="paired daily squared error, hourly RH minus constant RH",
                  n=v["n_days"], source=f.name, ledger="F.143")
        c.add("rhx.days", v["n_days"], stat="held-out CEA days", n=v["n_days"], source=f.name, ledger="F.143")


def theory_2026_10_22(c: Claims) -> None:
    """Physical-theory tests and physics experiments (ENS4222 enrichment, specs f149ea3 / 7db1999; F.144-F.146)."""
    f = DEC / "theory_tests_2026_10_22.json"
    if f.exists():
        t = json.load(open(f, encoding="utf-8"))
        a = t["t1_ventilation"]
        for k, v, dp in (("vent_ratio", a["vent_ratio_night_over_midday"], 1), ("obs_E_ratio", a["observed_E_ratio"], 2),
                         ("obs_pm_ratio", a["obs_pm_ratio"], 2), ("implied_e_ratio", a["implied_emission_ratio"], 3),
                         ("shipped_e_ratio", a["shipped_emission_ratio"], 2), ("blh_night", a["blh_night_median"], 0),
                         ("blh_midday", a["blh_midday_median"], 0), ("ws_night", a["ws_night_median"], 1),
                         ("ws_midday", a["ws_midday_median"], 1)):
            c.add(f"thy.t1.{k}", round(v, dp) if dp else int(_bi.round(v)), stat="theory test 1 (box ventilation)",
                  source=f.name, ledger="F.144", n=None)
        for s in ("all", "day", "night"):
            e = a[f"elasticity_{s}"]
            for k, v in (("a", e["a"]), ("lo", e["ci95"][0]), ("hi", e["ci95"][1])):
                c.add(f"thy.t1.el_{s}.{k}", round(v, 2), stat=f"within hour x month elasticity of E to 1/VI ({s})",
                      n=e["n"], source=f.name, ledger="F.144")
        b = t["t2_box_closure"]
        for y in ("2019", "2022"):
            c.add(f"thy.t2.q_{y}", int(round(b[y]["Q_implied_g_s"])), stat="box-implied local emission (g/s)",
                  source=f.name, ledger="F.146", n=None)
            c.add(f"thy.t2.edgar_{y}", round(b[y]["edgar_TOTALS"]["g_s"], 1), stat="EDGAR v8.1 PM2.5 domain total (g/s)",
                  source=f.name, ledger="F.146", n=None)
            c.add(f"thy.t2.excess_{y}", round(b[y]["mean_excess"], 1), stat="mean daytime basin excess T-B (ug m-3)",
                  n=b[y]["hours"], source=f.name, ledger="F.146")
            c.add(f"thy.t2.q_prodmeans_{y}", int(_bi.round(b[y]["mean_excess"] * 1e-6 * b[y]["mean_vi"] * 15_000)),
                  stat="product of means: mean excess x mean VI x 15 km (g/s)", n=None, source=f.name, ledger="F.146")
            c.add(f"thy.t2.ratio_{y}", round(b[y]["ratio_implied_over_edgar"], 1), stat="implied / EDGAR",
                  source=f.name, ledger="F.146", n=None)
        o = t["t3_odd_oxygen"]
        c.add("thy.t3.cv_o3", round(o["set1"]["cv_o3"], 2), stat="CV of O3 diurnal profile, 2019-21", source=f.name, ledger="F.145", n=None)
        c.add("thy.t3.cv_ox", round(o["set1"]["cv_ox"], 2), stat="CV of Ox diurnal profile, 2019-21", source=f.name, ledger="F.145", n=None)
        d = o["daily"]
        for k, v in (("r_ox_B", d["r_ox_B"]), ("r_ox_E", d["r_ox_E"]), ("diff", d["diff"]),
                     ("diff_lo", d["diff_ci95"][0]), ("diff_hi", d["diff_ci95"][1])):
            c.add(f"thy.t3.{k}", round(v, 2), stat="daily Ox correlation", n=d["days"], source=f.name, ledger="F.145")
        w = t["t4_wet_removal"]
        for k in ("pm2_5", "cell", "B"):
            c.add(f"thy.t4.{k}", round(100 * w[f"effect_{k}"]), stat="wet minus dry anomaly (%)", source=f.name, ledger="F.145", n=None)
            c.add(f"thy.t4.{k}_lo", round(100 * w[f"ci95_{k}"][0]), stat="95 % lower", source=f.name, ledger="F.145", n=None)
            c.add(f"thy.t4.{k}_hi", round(100 * w[f"ci95_{k}"][1]), stat="95 % upper", source=f.name, ledger="F.145", n=None)
        a5 = t["t5_aod_physics"]
        for k, v in (("slope_H", a5["slope_logH"]), ("slope_H_lo", a5["ci95_logH"][0]), ("slope_H_hi", a5["ci95_logH"][1]),
                     ("gamma", -a5["slope_logRHgrowth"]), ("gamma_lo", -a5["ci95_logRHgrowth"][1]),
                     ("gamma_hi", -a5["ci95_logRHgrowth"][0])):
            c.add(f"thy.t5.{k}", round(v, 2), stat="log(PM/AOD) regression", n=a5["days"], source=f.name, ledger="F.146")
        c.add("thy.t5.days", a5["days"], stat="MAIAC days with CEA daily", source=f.name, ledger="F.146", n=None)
        c.add("thy.t5.eta", int(round(a5["median_eta"])), stat="median PM/AOD (ug m-3)", source=f.name, ledger="F.146", n=None)
        s6 = t["t6_units_standards"]
        for y in (2019, 2020):
            c.add(f"thy.t6.cea_{y}", round(s6[f"annual_{y}"]["cea"], 1), stat="CEA annual mean", source=f.name, ledger="F.146", n=None)
            c.add(f"thy.t6.field_{y}", round(s6[f"annual_{y}"]["field"], 1), stat="field annual mean at the cell", source=f.name, ledger="F.146", n=None)
        for s in ("set1", "set2"):
            c.add(f"thy.t6.{s}.who15_pct", round(100 * s6[s]["cea_frac_over_WHO15"]), stat="CEA days > 15", n=s6[s]["days"],
                  source=f.name, ledger="F.146")
            c.add(f"thy.t6.{s}.sl50", s6[s]["cea_days_over_SL50"], stat="CEA days > 50", n=s6[s]["days"], source=f.name, ledger="F.146")
        t7 = t["t7_time_scales"]
        c.add("thy.t7.E_efold_h", t7["E_efold_hours"], stat="e-folding lag of hourly excess anomaly (h)", source=f.name, ledger="F.145", n=None)
        c.add("thy.t7.B_efold_d", t7["B_efold_days"], stat="e-folding lag of daily background anomaly (d)", source=f.name, ledger="F.145", n=None)
        c.add("thy.t7.flush_day", round(t7["flush_h_day_median"], 1), stat="median 15 km / u, 10-16 LT (h)", source=f.name, ledger="F.145", n=None)
        c.add("thy.t7.flush_night", round(t7["flush_h_night_median"], 1), stat="median 15 km / u, 00-04 LT (h)", source=f.name, ledger="F.145", n=None)
    f = DEC / "exp_physics_2026_10_22.json"
    if f.exists():
        e = json.load(open(f, encoding="utf-8"))
        w = e["W_washout"]
        c.add("thy.w.lambda", w["lambda_per_mm"], stat="washout coefficient fitted on CEA 2019-mid 2021 (per mm)",
              source=f.name, ledger="F.145", n=None)
        for k, v in (("mean", w["paired_sqerr_advantage"]["mean"]), ("lo", w["paired_sqerr_advantage"]["ci95"][0]),
                     ("hi", w["paired_sqerr_advantage"]["ci95"][1])):
            c.add(f"thy.w.adv.{k}", round(v, 2), stat="held-out paired squared-error advantage, washout arm", n=w["held_days"],
                  source=f.name, ledger="F.145")
        s = e["S_stability"]
        c.add("thy.s.inv.slope", round(s["inversion"]["slopes"][0], 3), stat="elasticity to inversion index", source=f.name, ledger="F.144", n=None)
        c.add("thy.s.inv.lo", round(s["inversion"]["ci95"][0][0], 3), stat="95 % lower", source=f.name, ledger="F.144", n=None)
        c.add("thy.s.inv.hi", round(s["inversion"]["ci95"][0][1], 3), stat="95 % upper", source=f.name, ledger="F.144", n=None)
        c.add("thy.s.inv.r2", round(s["inversion"]["within_r2"], 3), stat="within-group R2, inversion", source=f.name, ledger="F.144", n=None)
        c.add("thy.s.vent.r2", round(s["vent"]["within_r2"], 3), stat="within-group R2, ventilation", source=f.name, ledger="F.144", n=None)
        c.add("thy.s.dth_night", round(s["dtheta_median_night"], 1), stat="median inversion index 00-04 LT (K)", n=None,
              source=f.name, ledger="F.144")
        c.add("thy.s.dth_midday", round(s["dtheta_median_midday"], 1), stat="median inversion index 12-15 LT (K)", n=None,
              source=f.name, ledger="F.144")
    # F.148: exposure uplift with and without the assumed in-vehicle factor, on the 2019-2023 mean delivered field
    try:
        sys.path.insert(0, str(REPO))
        from src.stage1_satml.decomp import exposure_weighting as ew
        Z = []
        for y in range(2019, 2024):
            fz = pd.read_parquet(DEC / f"kandy_decomp_predictions_{y}_additive_v3.parquet", columns=["lat", "lon", "pm25_q50"])
            la, lo = np.sort(fz.lat.unique()), np.sort(fz.lon.unique())
            Z.append(fz.groupby(["lat", "lon"]).pm25_q50.mean().unstack("lon").reindex(index=la, columns=lo).values)
        Zm = np.mean(Z, axis=0); wr, wa, wc = ew._microenv_weights(la, lo)
        k0 = ew.K_INVEHICLE
        for tag, k in (("with", k0), ("without", 1.0)):
            ew.K_INVEHICLE = k
            c.add(f"thy.expo.uplift_{tag}", round(100 * (ew.dynamic_exposure(Zm, wr, wa, wc) / Zm.mean() - 1), 1),
                  stat=f"dynamic exposure uplift over area mean, in-vehicle factor {k} (%)", n=None,
                  source="additive_v3 2019-2023 mean", ledger="F.148")
        ew.K_INVEHICLE = k0
    except Exception as exc:                                    # optional; never block the register
        print("F.148 exposure claims skipped:", exc)


def guide_systems_2026_10_26(c: Claims) -> None:
    """Study guide, Part 'Environmental systems science': memory of the local excess, basin stocks and times, deposition
    lifetimes and the periodic response of a first-order box (scripts/systems_part_numbers_2026_10_26.py)."""
    f = DEC / "systems_part_2026_10_26.json"
    if not f.exists():
        return
    s = json.load(open(f, encoding="utf-8"))
    m, st, d, r = s["memory"], s["stocks"], s["deposition"], s["response"]
    kw = dict(n=None, source=f.name, ledger="guide")
    c.add("sys.mem.t1_h", round(m["t1_h"], 1), stat="fast time scale of the local-excess memory (h)", **kw)
    c.add("sys.mem.w_fast_pct", int(_bi.round(100 * m["w_fast"])), stat="share of the fast process (%)", **kw)
    c.add("sys.mem.t2_d", round(m["t2_d"], 1), stat="slow time scale of the local-excess memory (d)", **kw)
    c.add("sys.mem.rmse", round(m["rmse"], 3), stat="rmse of the fast+slow fit to the autocorrelation", **kw)
    c.add("sys.mem.onebox_rmse", round(m["one_box_rmse"], 2), stat="rmse of a single flushing box", **kw)
    c.add("sys.mem.onebox_tau_h", round(m["one_box_tau_h"], 1), stat="flushing time used for the single box (h)", **kw)
    c.add("sys.mem.obs_acf_6h", round(m["obs_acf_6h"], 2), stat="observed autocorrelation at 6 h", **kw)
    c.add("sys.mem.onebox_acf_6h", round(m["one_box_acf_6h"], 2), stat="single-box autocorrelation at 6 h", **kw)
    c.add("sys.stock.T_mean", round(st["T_mean"], 1), stat="2019-2023 mean of the annual basin means", **kw)
    c.add("sys.stock.mass_mid_t", round(st["mass_mid_t"], 1), stat="PM2.5 mass in the midday basin box (t)", **kw)
    c.add("sys.stock.mass_night_t", round(st["mass_night_t"], 1), stat="PM2.5 mass in the night basin box (t)", **kw)
    c.add("sys.stock.excess_mass_t", round(st["excess_mass_mid_t"], 2), stat="local-excess mass, midday 2019 (t)", **kw)
    c.add("sys.stock.outflow_gs", int(_bi.round(st["outflow_gs"])), stat="outflow implied by flushing (g/s)", **kw)
    c.add("sys.stock.refill_h", int(_bi.round(st["refill_h"])), stat="refill time at EDGAR emission (h)", **kw)
    c.add("sys.stock.edgar_t_day", round(st["edgar_t_per_day"], 1), stat="EDGAR emission (t/day)", **kw)
    for vd in ("0.01", "0.1"):
        tag = vd.replace(".", "")
        c.add(f"sys.dep.vd{tag}.mid_d", int(_bi.round(d[f"vd_{vd}"]["mid_d"])), stat=f"H/vd, midday, vd {vd} cm/s (d)", **kw)
        c.add(f"sys.dep.vd{tag}.night_d", round(d[f"vd_{vd}"]["night_d"], 1), stat=f"H/vd, night, vd {vd} cm/s (d)", **kw)
    for k, v in r.items():
        c.add(f"sys.resp.{k}.amp", round(v["amp"], 2), stat=f"periodic response amplitude, {k}", **kw)
        c.add(f"sys.resp.{k}.lag_h", round(v["lag_h"], 1), stat=f"periodic response lag, {k} (h)", **kw)


def guide_chem_2026_10_26(c: Claims) -> None:
    """Study guide, Part 'Atmospheric chemistry': air at Kandy, OH yield, photostationary state, ammonium nitrate
    equilibrium, rain pH, diurnal gas shapes at the CEA station (scripts/chem_part_numbers_2026_10_26.py); plus the
    Katugastota PMF source shares as read from Seneviratne et al. (2017) (ledger F.66)."""
    f = DEC / "chem_part_2026_10_26.json"
    if not f.exists():
        return
    s = json.load(open(f, encoding="utf-8"))
    a, w, p, nt, r, dz = s["air"], s["water"], s["pss"], s["nitrate"], s["rain"], s["diurnal"]
    kw = dict(n=None, source=f.name, ledger="guide")
    c.add("chm.air.p_hpa", round(a["p_hpa"], 1), stat="median station pressure, CEA Kandy 2019-2023 (hPa)", **kw)
    c.add("chm.air.t_mean", round(a["t_mean_c"], 1), stat="ERA5 2 m temperature, 2019-2023 mean (C)", **kw)
    c.add("chm.air.t_cool", round(a["t_coolest_c"], 1), stat="ERA5 coolest climatological hour (C)", **kw)
    c.add("chm.air.t_warm", round(a["t_warmest_c"], 1), stat="ERA5 warmest climatological hour (C)", **kw)
    c.add("chm.air.t_cool_hour", a["t_min_hour"], stat="hour (LT) of the coolest climatological hour", **kw)
    c.add("chm.air.t_warm_hour", a["t_max_hour"], stat="hour (LT) of the warmest climatological hour", **kw)
    c.add("chm.air.n_e19", round(a["n_air_cm3"] / 1e19, 2), stat="air number density at Kandy (1e19 cm-3)", **kw)
    c.add("chm.air.density_pct", round(100 * (1 - a["density_ratio"]), 1), stat="air at Kandy less dense than 25 C, 1 atm (%)", **kw)
    for sp in ("O3", "NO2", "SO2", "CO"):
        c.add(f"chm.conv.{sp.lower()}.kandy", round(a["conv"][sp]["kandy"], 2), stat=f"ug m-3 per ppb {sp}, Kandy", **kw)
        c.add(f"chm.conv.{sp.lower()}.std", round(a["conv"][sp]["std"], 2), stat=f"ug m-3 per ppb {sp}, 25 C 1 atm", **kw)
    c.add("chm.h2o.dew", round(w["dew_c"], 1), stat="ERA5 mean dew point (C)", **kw)
    c.add("chm.h2o.pct", round(w["x_h2o_pct"], 1), stat="water vapour mole fraction at Kandy (%)", **kw)
    c.add("chm.h2o.n_e17", round(w["n_h2o"] / 1e17, 1), stat="water vapour number density (1e17 cm-3)", **kw)
    c.add("chm.h2o.f_oh_pct", round(100 * w["f_oh"], 1), stat="share of O(1D) that makes OH at Kandy (%)", **kw)
    c.add("chm.pss.k_e14", round(p["k_no_o3"] / 1e-14, 2), stat="k(NO+O3) at the Kandy mean temperature (1e-14 cm3 s-1)", **kw)
    c.add("chm.pss.ratio", round(p["no_over_no2"], 2), stat="[NO]/[NO2] at J 8e-3 s-1 and 30 ppb O3", **kw)
    c.add("chm.pss.tau_no_s", int(_bi.round(p["tau_no_s"])), stat="NO lifetime against 30 ppb O3 (s)", **kw)
    for k in ("coolest", "warmest", "mean", "t10", "t25"):
        c.add(f"chm.nit.{k}.kp", round(nt[k]["kp_nb2"], 1), stat=f"NH4NO3 Kp (nbar2), {k}", **kw)
        c.add(f"chm.nit.{k}.ppb", round(nt[k]["threshold_ppb"], 1), stat=f"sqrt(Kp) as a mixing ratio (ppb), {k}", **kw)
    c.add("chm.nit.ratio_wc", round(nt["ratio_warm_cool"], 1), stat="Kp warmest / coolest hour", **kw)
    c.add("chm.nit.ratio_10c", int(_bi.round(nt["ratio_kandy_vs_10c"])), stat="Kp Kandy mean / 10 C", **kw)
    c.add("chm.rain.ph", round(r["pH"], 2), stat="pH of CO2-equilibrated rain at Kandy pressure", **kw)
    for sp, v in dz.items():
        tag = sp.replace("_", "")
        c.add(f"chm.diu.{tag}.peak", v["peak_hour"], stat=f"CEA set 1 diurnal peak hour, {sp}", **kw)
        c.add(f"chm.diu.{tag}.min", v["min_hour"], stat=f"CEA set 1 diurnal minimum hour, {sp}", **kw)
        c.add(f"chm.diu.{tag}.range", round(v["max_over_min"], 1), stat=f"CEA set 1 diurnal max/min, {sp}", **kw)
        c.add(f"chm.diu.{tag}.cv", round(v["cv"], 2), stat=f"CEA set 1 diurnal coefficient of variation, {sp}", **kw)
        c.add(f"chm.diu.{tag}.n", v["n"], stat=f"CEA set 1 hours, {sp}", **kw)
    lit = dict(n=None, source="Seneviratne et al. 2017, AAQR 17:476-484", ledger="F.66")
    for k, v in (("traffic", 7.6), ("biomass", 14.1), ("soil", 3.8), ("seasalt", 3.2)):
        c.add(f"chm.pmf.{k}", v, stat=f"PMF share of fine mass at Katugastota 2012-14, {k} (%)", **lit)


def guide_atm_2026_10_26(c: Claims) -> None:
    """Study guide, Part 'The physical atmosphere': hydrostatics at the station, solar geometry and insolation, emission,
    moisture, lapse rates, Coriolis, boundary-layer growth (scripts/atm_part_numbers_2026_10_26.py)."""
    f = DEC / "atm_part_2026_10_26.json"
    if not f.exists():
        return
    s = json.load(open(f, encoding="utf-8"))
    h, su, em, mo, la, co, bl = (s[k] for k in ("hydro", "sun", "emit", "moist", "lapse", "coriolis", "blgrowth"))
    kw = dict(n=None, source=f.name, ledger="guide")
    c.add("atm.hydro.H_km", round(h["scale_height_m"] / 1000, 2), stat="scale height at the mean temperature (km)", **kw)
    c.add("atm.hydro.z_sta", int(_bi.round(h["z_station_m"])), stat="station altitude implied by its pressure (m)", **kw)
    c.add("atm.hydro.dz925", int(_bi.round(h["dz_925_m"])), stat="925 hPa surface above the station (m)", **kw)
    c.add("atm.hydro.z925", int(_bi.round(h["z_925_m"])), stat="925 hPa surface above sea level (m)", **kw)
    c.add("atm.hydro.p1km_pct", int(_bi.round(100 * (1 - h["p_ratio_1km"]))), stat="pressure drop over the first km (%)", **kw)
    c.add("atm.sun.zen_max", round(su["zen_noon_max"], 1), stat="largest noon zenith angle (deg)", **kw)
    c.add("atm.sun.over1", su["overhead_dates"][0], stat="first date the noon sun is overhead (MM-DD)", **kw)
    c.add("atm.sun.over2", su["overhead_dates"][1], stat="second date the noon sun is overhead (MM-DD)", **kw)
    c.add("atm.sun.toa", int(_bi.round(su["toa_annual"])), stat="annual mean TOA insolation (W m-2)", **kw)
    c.add("atm.sun.ssr", int(_bi.round(su["ssr_annual"])), stat="ERA5-Land mean net surface solar (W m-2)", **kw)
    c.add("atm.sun.ratio_pct", int(_bi.round(100 * su["ratio_annual"])), stat="net surface solar / TOA (%)", **kw)
    c.add("atm.sun.ssr_peak", int(_bi.round(su["ssr_peak"])), stat="mean net surface solar at the peak hour (W m-2)", **kw)
    c.add("atm.sun.ratio_lo_pct", int(_bi.round(100 * min(su["ratio_monthly"]))), stat="lowest monthly surface/TOA (%)", **kw)
    c.add("atm.sun.ratio_hi_pct", int(_bi.round(100 * max(su["ratio_monthly"]))), stat="highest monthly surface/TOA (%)", **kw)
    c.add("atm.emit.st4", int(_bi.round(em["sigma_t4"])), stat="sigma T^4 at the mean temperature (W m-2)", **kw)
    c.add("atm.emit.wien_sun", round(em["wien_sun_um"], 2), stat="Wien peak of the Sun (um)", **kw)
    c.add("atm.emit.wien_kandy", round(em["wien_kandy_um"], 1), stat="Wien peak at Kandy's mean temperature (um)", **kw)
    c.add("atm.moist.es", round(mo["es_mean"], 1), stat="saturation vapour pressure at the mean temperature (hPa)", **kw)
    c.add("atm.moist.cc", round(mo["cc_pct_per_k"], 1), stat="Clausius-Clapeyron sensitivity (% per K)", **kw)
    c.add("atm.moist.rh_max", int(_bi.round(mo["rh_max"])), stat="highest hourly-mean RH (%)", **kw)
    c.add("atm.moist.rh_max_hour", mo["rh_max_hour"], stat="hour of the highest hourly-mean RH", **kw)
    c.add("atm.moist.rh_min", int(_bi.round(mo["rh_min"])), stat="lowest hourly-mean RH (%)", **kw)
    c.add("atm.moist.rh_min_hour", mo["rh_min_hour"], stat="hour of the lowest hourly-mean RH", **kw)
    c.add("atm.moist.dd_night", round(mo["dd_night"], 1), stat="dew-point depression 00-05 h (K)", **kw)
    c.add("atm.moist.dd_midday", round(mo["dd_midday"], 1), stat="dew-point depression 12-15 h (K)", **kw)
    c.add("atm.lapse.dry", round(la["dry_k_km"], 1), stat="dry adiabatic lapse rate (K/km)", **kw)
    c.add("atm.lapse.moist", round(la["moist_k_km"], 1), stat="moist adiabatic lapse rate at Kandy (K/km)", **kw)
    c.add("atm.lapse.rs", round(la["rs_gkg"], 1), stat="saturation mixing ratio at Kandy (g/kg)", **kw)
    c.add("atm.lapse.night", round(la["obs_night"], 1), stat="observed 2 m -> 925 hPa lapse rate, 00-05 h (K/km)", **kw)
    c.add("atm.lapse.midday", round(la["obs_midday"], 1), stat="observed lapse rate, 12-15 h (K/km)", **kw)
    c.add("atm.lapse.N_night", round(float(np.sqrt(la["n2_night"])), 3), stat="Brunt-Vaisala frequency at night (s-1)", **kw)
    c.add("atm.lapse.Nper_night", round(float(2 * np.pi / np.sqrt(la["n2_night"]) / 60), 1), stat="buoyancy period at night (min)", **kw)
    c.add("atm.cor.f_e5", round(co["f_kandy"] / 1e-5, 2), stat="Coriolis parameter at Kandy (1e-5 s-1)", **kw)
    c.add("atm.cor.f45_e5", round(co["f_45"] / 1e-5, 1), stat="Coriolis parameter at 45 N (1e-5 s-1)", **kw)
    c.add("atm.cor.inertial_h", int(_bi.round(co["inertial_h"])), stat="inertial period at Kandy (h)", **kw)
    c.add("atm.cor.rossby", round(co["rossby"], 1), stat="Rossby number, U 5 m/s, L 100 km", **kw)
    c.add("atm.bl.h14", int(_bi.round(bl["h_enc_14"])), stat="encroachment mixed-layer depth at 14 h, assumed forcing (m)", **kw)
    c.add("atm.bl.era14", int(_bi.round(bl["blh_14"])), stat="ERA5 median mixing height at 14 h (m)", **kw)
    c.add("atm.bl.rho", round(bl["rho"], 2), stat="air density at the station (kg m-3)", **kw)


def guide_transport_2026_10_26(c: Claims) -> None:
    """Study guide, Part 'Transport and dispersion': diffusion times, Gaussian plume, traffic line source, Froude numbers,
    back-trajectory statistics (scripts/transport_part_numbers_2026_10_26.py)."""
    f = DEC / "transport_part_2026_10_26.json"
    if not f.exists():
        return
    s = json.load(open(f, encoding="utf-8"))
    di, pl, li, fr, tr = (s[k] for k in ("diffusion", "plume", "line", "froude", "traj"))
    kw = dict(n=None, source=f.name, ledger="guide")
    c.add("trn.diff.t_mol_yr", round(di["t_mol_s"] / 3.156e7, 1), stat="molecular spreading over 100 m (years)", **kw)
    c.add("trn.diff.t_turb_min", round(di["t_turb_s"] / 60, 1), stat="turbulent spreading over 100 m, K 10 (min)", **kw)
    for cls, tag in (("A-B", "day"), ("E-F", "night")):
        p = pl[cls]
        c.add(f"trn.plume.{tag}.u", round(p["u"], 1), stat=f"ERA5 median wind, {tag} (m/s)", **kw)
        c.add(f"trn.plume.{tag}.cmax", int(_bi.round(p["cmax"])), stat=f"plume max ground conc, {tag} (ug m-3 per g/s)", **kw)
        c.add(f"trn.plume.{tag}.xmax", int(_bi.round(p["xmax"])), stat=f"distance of the maximum, {tag} (m)", **kw)
        c.add(f"trn.plume.{tag}.c1km", round(p["c_1km"], 1), stat=f"ground conc at 1 km, {tag} (ug m-3 per g/s)", **kw)
        for d in ("20", "50", "100", "200"):
            c.add(f"trn.line.{tag}.{d}", round(li["conc"][cls][d], 2), stat=f"line-source increment {d} m downwind, {tag}", **kw)
    c.add("trn.plume.ratio1km", int(_bi.round(pl["E-F"]["c_1km"] / pl["A-B"]["c_1km"])), stat="night/day at 1 km", **kw)
    c.add("trn.line.tro_gs", round(li["edgar_tro_gs"], 2), stat="EDGAR road-transport PM2.5 in the domain, 2019 (g/s)", **kw)
    c.add("trn.line.rco_gs", round(li["edgar_rco_gs"], 1), stat="EDGAR residential-combustion PM2.5, 2019 (g/s)", **kw)
    c.add("trn.line.tot_gs", round(li["edgar_tot_gs"], 1), stat="EDGAR total primary PM2.5, 2019 (g/s)", **kw)
    c.add("trn.line.tro_pct", round(100 * li["tro_share"], 1), stat="road transport share of EDGAR total (%)", **kw)
    c.add("trn.line.rco_pct", int(_bi.round(100 * li["rco_share"])), stat="residential share of EDGAR total (%)", **kw)
    c.add("trn.line.road_km", int(_bi.round(li["road_km"])), stat="OSM road length in the domain (km)", **kw)
    c.add("trn.line.q", round(li["q_ug_m_s"], 1), stat="average road emission (ug m-1 s-1)", **kw)
    c.add("trn.fr.night", round(fr["fr_night"], 2), stat="Froude number U/(Nh), night", **kw)
    c.add("trn.fr.mid", round(fr["fr_mid"], 2), stat="Froude number U/(Nh), midday", **kw)
    c.add("trn.fr.n_mid", round(fr["n_mid"], 4), stat="Brunt-Vaisala frequency, midday (s-1)", **kw)
    c.add("trn.traj.n", tr["n"], stat="back-trajectory arrivals, 2018-2025", **kw)
    c.add("trn.traj.dist", int(_bi.round(tr["dist_median_km"], -1)), stat="median 72-h endpoint distance (km)", **kw)
    c.add("trn.traj.speed", round(tr["speed_median_ms"], 1), stat="implied median transport speed (m/s)", **kw)
    c.add("trn.traj.dist_djf", int(_bi.round(tr["dist_djf_km"], -1)), stat="median 72-h distance, DJF (km)", **kw)
    c.add("trn.traj.dist_jja", int(_bi.round(tr["dist_jja_km"], -1)), stat="median 72-h distance, JJA (km)", **kw)
    for sea in ("DJF", "JJA", "all"):
        for sec in ("BoB_marine", "SW_marine", "IGP_E_India", "local_recirc"):
            c.add(f"trn.traj.{sea}.{sec}", int(_bi.round(100 * tr["share"][sea].get(sec, 0.0))),
                  stat=f"share of arrivals from {sec}, {sea} (%)", **kw)
    c.add("trn.traj.ex_ne", tr["examples"]["NE"]["date"], stat="example north-east-monsoon arrival day", **kw)
    c.add("trn.traj.ex_sw", tr["examples"]["SW"]["date"], stat="example south-west-monsoon arrival day", **kw)


def guide_aerosol_2026_10_26(c: Claims) -> None:
    """Study guide, Part 'Aerosol physics': accumulation mode, particle motion, kappa-Koehler growth, Mie optics, column
    closure (scripts/aerosol_part_numbers_2026_10_26.py)."""
    f = DEC / "aerosol_part_2026_10_26.json"
    if not f.exists():
        return
    s = json.load(open(f, encoding="utf-8"))
    mo, mt, wa, mi, op = (s[k] for k in ("mode", "motion", "water", "mie", "optics"))
    kw = dict(n=None, source=f.name, ledger="guide")
    c.add("aer.mode.vmd", round(mo["vmd"], 2), stat="volume median diameter of the illustrative mode (um)", **kw)
    c.add("aer.mode.smd", round(mo["smd"], 2), stat="surface median diameter of the illustrative mode (um)", **kw)
    c.add("aer.mode.n", int(_bi.round(mo["n_cm3"], -1)), stat="particles per cm3 holding the basin mean mass", **kw)
    c.add("aer.mot.lam", round(mt["lam_um"], 3), stat="mean free path of air at Kandy (um)", **kw)
    for d, tag in (("0.01", "d001"), ("0.1", "d01"), ("0.3", "d03"), ("1.0", "d1"), ("2.5", "d25"), ("10.0", "d10")):
        v = mt["sizes"][d]
        c.add(f"aer.mot.{tag}.cc", round(v["cc"], 2), stat=f"Cunningham factor, {d} um", **kw)
        c.add(f"aer.mot.{tag}.vs_mm_h", round(v["vs"] * 3.6e6, 3 if v["vs"] < 1e-5 else 1), stat=f"settling speed, {d} um (mm/h)", **kw)
        c.add(f"aer.mot.{tag}.fall_d", int(_bi.round(v["t_fall_1km_d"])), stat=f"days to settle 1 km, {d} um", **kw)
        c.add(f"aer.mot.{tag}.x1h_mm", round(v["x_1h_m"] * 1000, 2), stat=f"Brownian distance in 1 h, {d} um (mm)", **kw)
    c.add("aer.mot.d03.fall_yr", round(mt["sizes"]["0.3"]["t_fall_1km_d"] / 365.25, 1), stat="years to settle 1 km, 0.3 um", **kw)
    c.add("aer.wat.gf_min", round(wa["gf03_min"], 2), stat="growth factor kappa 0.3, driest hourly-mean RH", **kw)
    c.add("aer.wat.gf_max", round(wa["gf03_max"], 2), stat="growth factor kappa 0.3, wettest hourly-mean RH", **kw)
    c.add("aer.wat.vol_ratio", round(wa["vol_ratio03"], 1), stat="wet-volume ratio dawn/noon, kappa 0.3", **kw)
    c.add("aer.wat.kelvin01_pct", round(100 * (wa["kelvin_01"] - 1), 1), stat="Kelvin enhancement, 0.1 um (%)", **kw)
    c.add("aer.wat.kelvin001_pct", int(_bi.round(100 * (wa["kelvin_001"] - 1))), stat="Kelvin enhancement, 0.01 um (%)", **kw)
    c.add("aer.wat.A_nm", round(wa["A_nm"], 1), stat="Kelvin length 4 sigma Mw / (R T rho_w) (nm)", **kw)
    c.add("aer.mie.d_qpeak", round(mi["d_peak_qext"], 2), stat="diameter of the first Qext peak, 550 nm, m 1.53 (um)", **kw)
    c.add("aer.mie.d_meepeak", round(mi["d_peak_mee"], 2), stat="diameter of the largest MEE, 550 nm (um)", **kw)
    c.add("aer.mie.mee_peak", round(mi["mee_s_peak"], 1), stat="largest MEE at 550 nm (m2/g)", **kw)
    c.add("aer.opt.mee_dry", round(op["mee_dry"], 1), stat="mode MEE, dry (m2 per g)", **kw)
    c.add("aer.opt.mee_wet", round(op["mee_wet"], 1), stat="mode MEE at mean RH, kappa 0.3 (m2 per g dry mass)", **kw)
    c.add("aer.opt.f_rh", round(op["f_rh"], 1), stat="humidity factor f(RH) at the mean RH", **kw)
    c.add("aer.opt.gf_mean", round(op["gf_mean"], 2), stat="growth factor at the mean RH, kappa 0.3", **kw)
    c.add("aer.opt.n_wet", round(op["n_wet"], 2), stat="refractive index of the grown particle", **kw)
    c.add("aer.opt.h_eff", int(_bi.round(op["h_eff_m"], -1)), stat="effective aerosol height from PM/AOD, wet MEE (m)", **kw)
    c.add("aer.opt.h_eff_dry", int(_bi.round(op["h_eff_dry_m"], -1)), stat="effective height with the dry MEE (m)", **kw)


def guide_ts_2026_10_26(c: Claims) -> None:
    """Study guide, Part 'Time series': variance by time scale, memory, harmonics, trend, persistence at the CEA station
    (scripts/ts_part_numbers_2026_10_26.py)."""
    f = DEC / "ts_part_2026_10_26.json"
    if not f.exists():
        return
    s = json.load(open(f, encoding="utf-8"))
    va, me, ha, tr, pe = (s[k] for k in ("variance", "memory", "harmonics", "trend", "persistence"))
    kw = dict(n=None, source=f.name, ledger="guide")
    for k in ("season", "weather", "diurnal", "within_day"):
        c.add(f"ts.var.{k}", int(_bi.round(100 * va[k])), stat=f"share of ln PM2.5 variance, {k} (%)", **kw)
    c.add("ts.var.hours", va["hours"], stat="CEA hours in the decomposition", **kw)
    c.add("ts.var.days", va["days"], stat="CEA days in the decomposition", **kw)
    c.add("ts.mem.efold", round(me["efold_d"], 1), stat="e-folding time of daily anomalies (days)", **kw)
    c.add("ts.mem.acf7", round(me["acf7"], 2), stat="observed autocorrelation at 7 days", **kw)
    c.add("ts.mem.ar1_7", round(me["ar1_7"], 2), stat="AR(1) autocorrelation at 7 days", **kw)
    c.add("ts.mem.bound", round(me["bound95"], 3), stat="95 % bound for a zero autocorrelation", **kw)
    for k in range(4):
        c.add(f"ts.harm.share{k + 1}", int(_bi.round(100 * ha["share"][k])), stat=f"diurnal variance in {k + 1} harmonics (%)", **kw)
    c.add("ts.harm.amp1", round(ha["amp"][0], 1), stat="24-h harmonic amplitude (ug m-3)", **kw)
    c.add("ts.harm.amp2", round(ha["amp"][1], 1), stat="12-h harmonic amplitude (ug m-3)", **kw)
    c.add("ts.trend.months", tr["months"], stat="months with >= 240 hours, 2019-2025", **kw)
    c.add("ts.trend.last", tr["last"], stat="last month in the trend series", **kw)
    c.add("ts.trend.sen", round(tr["sen"], 2), stat="Theil-Sen slope (ug m-3 per year)", **kw)
    c.add("ts.trend.sen_lo", round(tr["sen_lo"], 2), stat="12-month block bootstrap 2.5 %", **kw)
    c.add("ts.trend.sen_hi", round(tr["sen_hi"], 2), stat="12-month block bootstrap 97.5 %", **kw)
    c.add("ts.trend.ols", round(tr["ols"], 2), stat="OLS slope (ug m-3 per year)", **kw)
    c.add("ts.trend.mk_p", round(tr["mk_p_naive"], 3), stat="naive Mann-Kendall p (independence assumed)", **kw)
    c.add("ts.trend.rho1", round(tr["rho1_month"], 2), stat="lag-1 autocorrelation of monthly anomalies", **kw)
    c.add("ts.pers.r", round(pe["r"], 2), stat="persistence r of daily anomalies", **kw)
    c.add("ts.pers.rmse", round(pe["rmse"], 1), stat="persistence RMSE (ug m-3)", **kw)
    c.add("ts.pers.rmse_clim", round(pe["rmse_clim"], 1), stat="climatology RMSE (ug m-3)", **kw)
    c.add("ts.pers.skill", round(pe["skill"], 2), stat="persistence skill score against climatology", **kw)
    c.add("ts.pers.days", pe["days"], stat="day pairs scored", **kw)


def guide_2026_10_22(c: Claims) -> None:
    """Descriptive numbers the research study guide uses in its worked examples (CEA daily record, held-out window)."""
    f = DEC / "kandy_cea_baseline_tournament_daily.csv"
    if not f.exists():
        return
    t = pd.read_csv(f, parse_dates=["day"]).set_index("day")
    o = t.obs.dropna()
    lg = np.log(o)
    skew = float(((o - o.mean()) ** 3).mean() / o.std(ddof=0) ** 3)
    for k, v, dp in (("mean", o.mean(), 1), ("median", o.median(), 1), ("sd", o.std(), 1), ("p95", o.quantile(0.95), 1),
                     ("skew", skew, 2), ("logmean", lg.mean(), 2), ("logsd", lg.std(), 2), ("max", o.max(), 1)):
        c.add(f"guide.cea.{k}", round(float(v), dp), stat=f"CEA daily PM2.5 2019-2023, {k}", n=len(o), source=f.name,
              ledger="F.130")
    c.add("guide.cea.n", int(len(o)), stat="CEA days with a served daily mean, 2019-2023", n=None, source=f.name, ledger="F.130")
    full = t.obs.reindex(pd.date_range(t.index.min(), t.index.max(), freq="D"))
    an = (full - full.groupby(full.index.month).transform("mean")).to_numpy()
    x = an - np.nanmean(an)
    rho = float(np.nanmean(x[1:] * x[:-1]) / np.nanmean(x * x))
    n = int(np.isfinite(an).sum())
    c.add("guide.cea.rho1", round(rho, 2), stat="lag-1 autocorrelation of daily anomalies (month removed)", n=n,
          source=f.name, ledger="F.139")
    c.add("guide.cea.neff", int(_bi.round(n * (1 - rho) / (1 + rho))), stat="effective sample size n(1-rho)/(1+rho)", n=n,
          source=f.name, ledger="F.139")
    h = t[t.index > pd.Timestamp("2021-06-30")].dropna(subset=["obs", "field", "cams"])
    c.add("guide.ho.cams_raw.r", round(float(np.corrcoef(h.obs, h.cams)[0, 1]), 2), stat="held-out r, raw CAMS",
          n=len(h), source=f.name, ledger="F.139")
    c.add("guide.ho.cams_raw.bias", int(_bi.round(100 * (h.cams.mean() / h.obs.mean() - 1))), stat="held-out bias %, raw CAMS",
          n=len(h), source=f.name, ledger="F.139")
    c.add("guide.ho.field.bias", int(_bi.round(100 * (h.field.mean() / h.obs.mean() - 1))), stat="held-out bias %, field",
          n=len(h), source=f.name, ledger="F.139")
    # geography: terrain and grid (read from the arrays the model uses)
    pin = REPO / "data" / "processed" / "pinn_inputs"
    z = np.load(pin / "kandy_elev_grid_100m.npz")
    e = z["elev"].astype(float)
    for k, v in (("elev_min", np.nanmin(e)), ("elev_max", np.nanmax(e)), ("elev_p5", np.nanpercentile(e, 5)),
                 ("elev_median", np.nanmedian(e)), ("relief", np.nanmax(e) - np.nanmin(e))):
        c.add(f"guide.geo.{k}", int(_bi.round(float(v))), stat=f"SRTM 100 m grid over the 15 km domain, {k} (m)",
              n=int(np.isfinite(e).sum()), source="kandy_elev_grid_100m.npz", ledger="—")
    m = np.load(DEC / "M_confinement_kandy.npz"); s = np.load(DEC / "S_emit_kandy.npz")
    c.add("guide.geo.ncell", int(m["c"].size), stat="cells in the delivered grid", n=None, source="M_confinement_kandy.npz", ledger="—")
    c.add("guide.geo.dlat_km", round(float(np.diff(m["lats"]).mean() * 110.57), 2), stat="grid step, north-south (km)",
          n=None, source="M_confinement_kandy.npz", ledger="—")
    c.add("guide.geo.dlon_km", round(float(np.diff(m["lons"]).mean() * 111.32 * np.cos(np.radians(7.29))), 2),
          stat="grid step, east-west (km)", n=None, source="M_confinement_kandy.npz", ledger="—")
    c.add("guide.geo.dz_max", int(_bi.round(float(m["dz_grid"].max()))), stat="max height above floor on the 1 km grid (m)",
          n=None, source="M_confinement_kandy.npz", ledger="—")
    c.add("guide.geo.kappa", round(float(m["kappa"]), 2), stat="confinement strength (prior)", n=None,
          source="M_confinement_kandy.npz", ledger="F.142")
    c.add("guide.geo.hridge", int(_bi.round(float(m["H_ridge_m"]))), stat="ridge mixing-height scale (m)", n=None,
          source="M_confinement_kandy.npz", ledger="F.142")
    c.add("guide.geo.semit_min", round(float(s["S_emit"].min()), 3), stat="S_emit minimum (unit mean)", n=None,
          source="S_emit_kandy.npz", ledger="—")
    c.add("guide.geo.semit_max", round(float(s["S_emit"].max()), 3), stat="S_emit maximum (unit mean)", n=None,
          source="S_emit_kandy.npz", ledger="—")
    bj = json.loads((REPO / "data" / "processed" / "stage1_v3" / "cea_level_beta.json").read_text())
    c.add("guide.beta.obs_mean", round(float(bj["obs_mean"]), 1), stat="CEA mean over the beta window (ug m-3)",
          n=bj["days"], source="cea_level_beta.json", ledger="F.132")
    c.add("guide.beta.model_mean", round(float(bj["model_mean_beta1"]), 1),
          stat="field at the station cell with beta = 1, same days (ug m-3)", n=bj["days"], source="cea_level_beta.json",
          ledger="F.132")
    eps = json.loads((DEC / "additive_v3_eps.json").read_text())
    c.add("guide.model.eps0", round(float(eps["eps0"]), 2), stat="ventilated-hour floor eps0 (ug m-3)", n=None,
          source="additive_v3_eps.json", ledger="F.47")
    # meteorology: climatology from the model's own driver grid and IMERG, 2019-2023
    import theory_tests_2026_10_22 as tt
    g = []
    for y in tt.YEARS:
        x = pd.read_parquet(tt.GRID / f"inference_grid_{y}_s12451.parquet", columns=["datetime_utc", "blh_m", "u10", "v10", "t2m", "d2m"])
        x.index = pd.to_datetime(x.datetime_utc, utc=True).dt.tz_convert(tt.TZ).dt.tz_localize(None)
        g.append(x[~x.index.duplicated()])
    g = pd.concat(g)
    t2 = g.t2m.astype(float); t2 = t2 - 273.15 if t2.median() > 100 else t2
    d2 = g.d2m.astype(float); d2 = d2 - 273.15 if d2.median() > 100 else d2
    rh = tt.magnus_rh(t2 + 273.15, d2 + 273.15); ws = np.hypot(g.u10, g.v10)
    hr = g.index.hour
    for k, v, dp in (("t2m_mean", t2.mean(), 1), ("rh_mean", rh.mean(), 0), ("ws_mean", ws.mean(), 1),
                     ("blh_mid_median", g.blh_m[np.isin(hr, [12, 13, 14, 15])].median(), 0),
                     ("blh_night_median", g.blh_m[np.isin(hr, [0, 1, 2, 3, 4])].median(), 0)):
        c.add(f"guide.met.{k}", round(float(v), dp) if dp else int(_bi.round(float(v))), stat=f"{k}, 2019-2023 hourly",
              n=int(len(g)), source="inference_grid_{y}_s12451.parquet", ledger="—")
    r = tt.imerg_daily()
    r = r[(r.index.year >= 2019) & (r.index.year <= 2023)]
    ann = r.groupby(r.index.year).sum()
    mon = r.groupby([r.index.year, r.index.month]).sum().groupby(level=1).mean()
    c.add("guide.met.rain_annual", int(_bi.round(float(ann.mean()))), stat="IMERG mean annual rain 2019-2023 (mm)",
          n=len(ann), source="gpm_imerg_{y}.csv", ledger="—")
    c.add("guide.met.rain_wettest_mm", int(_bi.round(float(mon.max()))), stat="IMERG wettest calendar month mean (mm)",
          n=12, source="gpm_imerg_{y}.csv", ledger="—")
    c.add("guide.met.rain_driest_mm", int(_bi.round(float(mon.min()))), stat="IMERG driest calendar month mean (mm)",
          n=12, source="gpm_imerg_{y}.csv", ledger="—")
    c.add("guide.met.wet_days_pct", int(_bi.round(100 * float((r >= 1).mean()))), stat="days with >= 1 mm (%)",
          n=len(r), source="gpm_imerg_{y}.csv", ledger="—")
    # the programme test register (generated; never typed by hand)
    reg = (REPO / "docs" / "programme_test_register.md").read_text(encoding="utf-8")
    mm = re.search(r"(\d+) registrations, (\d+) predictions — (\d+) held, (\d+) refuted, (\d+) not tested, (\d+) two-sided", reg)
    if mm:
        for k, v in zip(("registrations", "predictions", "held", "refuted", "not_tested", "two_sided"), mm.groups()):
            c.add(f"guide.reg.{k}", int(v), stat=f"programme test register: {k}", n=None,
                  source="programme_test_register.md", ledger="—")


def audit_support_2026_10_21(c: Claims) -> None:
    """Values the thesis meaning audit (2026-10-21) needs as tokens: the paired same-day vs calibration effect (never a
    difference of medians, gotcha #91), the delivered marine-hour background, and the December 2022 episode at CEA."""
    f = MOD / "paper1_curve" / "curve_dryrun_score_summary.json"
    if f.exists():
        h = json.load(open(f, encoding="utf-8"))["H4"]
        for k, v in (("median", h["median"]), ("lo", h["cluster95"][0]), ("hi", h["cluster95"][1])):
            c.add(f"v2.review.k.day2_minus_cal2.{k}", round(v, 1), stat="paired per-city day2 - cal2 (points), cluster 95 %",
                  n=h["n"], source=f.name, ledger="F.124 / F.138")
    f = MOD / "ladder_v2" / "review_k_full_percity.csv"
    if f.exists():
        d = pd.read_csv(f)
        r = (d.day2_rmse / d.cal2_rmse).dropna()
        c.add("v2.review.k.day2_over_cal2", round(float(r.median()), 1), stat="median per-city ratio day2 / cal2",
              n=len(r), source=f.name, ledger="F.124")
        c.add("v2.review.k.cal_beats_day_n", int((d.cal2_rmse > d.day2_rmse).sum()), stat="cities where cal2 beats day2",
              n=len(d), source=f.name, ledger="F.124")
    import build_additive_field_v2 as bv
    sc = bv.subdaily_class()
    sc["arrival"] = pd.to_datetime(sc.arrival)
    if sc.arrival.dt.tz is not None:
        sc["arrival"] = sc.arrival.dt.tz_localize(None)
    sc = sc.set_index("arrival").marine
    vals = []
    for y in range(2019, 2024):
        b = pd.read_parquet(DEC / f"B_background_hourly_{y}_v2.parquet")
        t = pd.to_datetime(b.datetime_utc)
        t = t.dt.tz_localize(None) if t.dt.tz is not None else t
        m = t.dt.floor("6h").map(sc).fillna(False).astype(bool)
        vals.append(float(b.B[m.to_numpy()].mean()))
    c.add("bg.marine_delivered_min", round(min(vals), 1), stat="lowest annual mean delivered B on marine hours, 2019-2023",
          n=None, source="B_background_hourly_{y}_v2.parquet", ledger="F.43")
    c.add("bg.marine_delivered_max", round(max(vals), 1), stat="highest annual mean delivered B on marine hours, 2019-2023",
          n=None, source="B_background_hourly_{y}_v2.parquet", ledger="F.43")
    f = DEC / "kandy_cea_reference_check_daily.csv"
    if f.exists():
        J = pd.read_csv(f, parse_dates=["day"]).set_index("day")
        for d_, tag in (("2022-12-07", "1207"), ("2022-12-10", "1210"), ("2022-12-11", "1211")):
            c.add(f"cea.ep2022.obs_{tag}", round(float(J.loc[d_, "obs"]), 1), stat=f"CEA station daily mean {d_} (held out)",
                  n=1, source=f.name, ledger="F.130")
            c.add(f"cea.ep2022.field_{tag}", round(float(J.loc[d_, "delivered"]), 1), stat=f"field at the station cell {d_}",
                  n=1, source=f.name, ledger="F.130")


def interval_background_checks(c: Claims) -> None:
    """F.136: the shipped 90 % interval at the CEA station; the background's daily signal against the regional network."""
    for fname, P in (("kandy_cea_interval_check.json", "ceaiv"), ("kandy_cea_interval_check_pre_f137.json", "ceaiv0")):
      f = DEC / fname
      if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        for blk, tag in (("calibration_2019_2021H1", "cal"), ("held_out_2021H2_2023", "held"), ("all_2019_2023", "all"),
                         ("extension_2024_2026", "ext")):
            B = S[blk]
            a = B["all"]
            for k, nm, scale, nd in (("coverage", "coverage", 100, 1), ("below", "below", 100, 1), ("above", "above", 100, 1),
                                     ("mean_width", "width", 1, 1), ("median_offset", "offset", 1, 2),
                                     ("coverage_recentred", "recentred", 100, 1), ("width_factor_for_90", "k90", 1, 2)):
                c.add(f"{P}.{tag}.{nm}", round(a[k] * scale, nd), stat=f"hourly 90 % interval at the CEA station, {blk}: {k}",
                      n=a["n"], source=f.name, ledger="F.136" if P == "ceaiv0" else "F.136 / F.137")
            for band, short in (("night_00_05", "night"), ("morning_06_09", "morning"), ("midday_11_15", "midday"),
                                ("evening_17_20", "evening")):
                v = B["by_band"].get(band)
                if v:
                    for k in ("coverage", "below", "above"):
                        c.add(f"{P}.{tag}.{short}.{k}", round(v[k] * 100, 1), stat=f"{blk}, {band}: {k}", n=v["n"],
                              source=f.name, ledger="F.136" if P == "ceaiv0" else "F.136 / F.137")
            for s in ("DJF", "MAM", "JJA", "SON"):
                v = B["by_season"].get(s)
                if v:
                    c.add(f"{P}.{tag}.{s}.coverage", round(v["coverage"] * 100, 1), stat=f"{blk}, {s}: coverage",
                          n=v["n"], source=f.name, ledger="F.136" if P == "ceaiv0" else "F.136 / F.137")
            for k, nm in (("daily_approx", "daily"), ("posthoc_3h_mean", "h3")):
                v = B.get(k)
                if v:
                    c.add(f"{P}.{tag}.{nm}.coverage", round(v["coverage"] * 100, 1), stat=f"{blk}, {k}: coverage",
                          n=v["n"], source=f.name, ledger="F.136" if P == "ceaiv0" else "F.136 / F.137",
                          note="daily/3-h means of hourly quantiles: overstates coverage if hourly errors are not fully correlated")
                    c.add(f"{P}.{tag}.{nm}.k90", round(v["width_factor_for_90"], 2), stat=f"{blk}, {k}: width factor for 90 %",
                          n=v["n"], source=f.name, ledger="F.136" if P == "ceaiv0" else "F.136 / F.137")
    f = DEC / "background_regional_check.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        c.add("bgr.n_sites", len(S["regional_sites_near"]), stat="regional IQAir sites within 150 km outside Colombo",
              n=None, source=f.name, ledger="F.136")
        for blk, pre in (("against_regional_near", "bgr"), ("against_island_median", "bgri"), ("common_days", "bgrc")):
            for arm, v in S[blk].items():
                if not v:
                    continue
                a = {"B_method": "bmeth", "GEOS_CF": "geos", "B_ext": "bext", "T_ext_basin": "text", "K_station": "kst"}[arm]
                for k, nm, nd in (("r", "r", 2), ("anomaly_r", "anom", 2)):
                    c.add(f"{pre}.{a}.{nm}", round(v[k], nd), stat=f"{blk}: {arm} daily {k}", n=v["days"], source=f.name,
                          ledger="F.136")
                    c.add(f"{pre}.{a}.{nm}_lo", round(v[k + "_ci95"][0], nd), stat=f"{blk}: {arm} {k} 2.5 %", n=v["days"],
                          source=f.name, ledger="F.136")
                    c.add(f"{pre}.{a}.{nm}_hi", round(v[k + "_ci95"][1], nd), stat=f"{blk}: {arm} {k} 97.5 %", n=v["days"],
                          source=f.name, ledger="F.136")
                c.add(f"{pre}.{a}.days", v["days"], stat=f"{blk}: {arm} days", n=None, source=f.name, ledger="F.136")
                c.add(f"{pre}.{a}.months", v["months"], stat=f"{blk}: {arm} months", n=None, source=f.name, ledger="F.136")


def diurnal_and_widening(c: Claims) -> None:
    """F.137: the daily cycle reshaped to the CEA station (adopted by a pre-set rule) and the interval widening."""
    f = DEC / "diurnal_cea_scenario.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        for arm, tag in (("production", "fect"), ("hour", "cea"), ("season_hour", "ceas")):
            for per, pt in (("calibration", "cal"), ("held_out", "held")):
                m = S[arm][per]
                for k, nd in (("diurnal_clim_r", 3), ("night_midday_obs", 2), ("night_midday_model", 2),
                              ("morning_midday_obs", 2), ("morning_midday_model", 2), ("hourly_r", 3),
                              ("hourly_rmse", 2), ("daily_r", 3), ("daily_bias_pct", 1)):
                    c.add(f"dcs.{tag}.{pt}.{k}", round(m[k], nd), stat=f"daily-cycle scenario, {arm}, {per}: {k}",
                          n=m["n"], source=f.name, ledger="F.137",
                          note="fect = the field before F.137 (FECT-shaped cycle); cea = adopted; ceas = sensitivity")
                c.add(f"dcs.{tag}.{pt}.cov90", round(m["cov90"] * 100, 1), stat=f"{arm}, {per}: unwidened coverage",
                      n=m["n"], source=f.name, ledger="F.137")
            c.add(f"dcs.{tag}.f", round(S[arm]["f"][0], 3), stat=f"{arm}: local fraction (scenario rebuild)",
                  n=5, source=f.name, ledger="F.137")
            c.add(f"dcs.{tag}.fect_night_midday", round(S[arm]["fect"]["night_midday_T"], 2),
                  stat=f"{arm}: T night/midday (all hours)", n=None, source=f.name, ledger="F.137")
        c.add("dcs.fect_record_night_midday", round(S["production"]["fect"]["night_midday_fect"], 2),
              stat="FECT low-cost record night/midday", n=None, source=f.name, ledger="F.137")
        c.add("dcs.cea_fect_shape_r", round(S["hour"]["fect"]["r"], 2),
              stat="adopted T diurnal shape vs FECT climatology, r", n=24, source=f.name, ledger="F.137")
    f = DEC / "interval_widening.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        if not S.get("provisional"):
            c.add("iw.k", S["k"], stat="interval widening factor, fitted on CEA calibration hours", n=None,
                  source=f.name, ledger="F.137")
            for lab in ("unwidened", "widened"):
                for per, pt in (("calibration", "cal"), ("held_out", "held")):
                    m = S[lab][per]
                    for k in ("coverage", "below", "above", "daily_coverage"):
                        c.add(f"iw.{lab}.{pt}.{k}", round(m[k] * 100, 1), stat=f"{lab}, {per}: {k}", n=m["n"],
                              source=f.name, ledger="F.137")
                    c.add(f"iw.{lab}.{pt}.width", round(m["mean_width"], 1), stat=f"{lab}, {per}: mean width",
                          n=m["n"], source=f.name, ledger="F.137")


def seasonal_baseline(c: Claims) -> None:
    """F.135: null baselines for the ten-city seasonal correlation (prior alone; the two anchor stations' climatology)."""
    f = REPO / "results" / "figures" / "multicity" / "scorecard_seasonal_baseline.json"
    if not f.exists():
        return
    S = json.load(open(f, encoding="utf-8"))
    for k, tag in (("r_model", "model"), ("r_prior", "prior"), ("r_anchors", "anchors")):
        for q in ("min", "median", "max"):
            c.add(f"sb.{tag}.{q}", round(S[k][q], 3), stat=f"seasonal r of the {tag} across the ten cities ({q})",
                  n=10, source=f.name, ledger="F.135")
    c.add("sb.model_minus_prior", round(S["model_minus_prior_median"], 3), stat="median paired difference, model - prior",
          n=10, source=f.name, ledger="F.135")
    c.add("sb.model_minus_anchors", round(S["model_minus_anchors_median"], 3),
          stat="median paired difference, model - anchor climatology", n=10, source=f.name, ledger="F.135")
    c.add("sb.above_prior", S["cities_model_above_prior"], stat="cities where the model beats the prior", n=10,
          source=f.name, ledger="F.135")
    c.add("sb.above_anchors", S["cities_model_above_anchors"], stat="cities where the model beats the anchors' climatology",
          n=10, source=f.name, ledger="F.135")
    if "rd_model" in S:
        for k, tag in (("rd_model", "model"), ("rd_prior", "prior"), ("rd_anchors", "anchors")):
            for q in ("min", "median", "max"):
                c.add(f"sbd.{tag}.{q}", round(S[k][q], 3), stat=f"diurnal r of the {tag} across the ten cities ({q})",
                      n=10, source=f.name, ledger="F.135")
        c.add("sbd.model_minus_prior", round(S["diurnal_model_minus_prior_median"], 2), stat="median paired difference, diurnal",
              n=10, source=f.name, ledger="F.135")
        c.add("sbd.model_minus_anchors", round(S["diurnal_model_minus_anchors_median"], 3),
              stat="median paired difference, diurnal, model - anchors", n=10, source=f.name, ledger="F.135")
        c.add("sbd.above_prior", S["diurnal_cities_model_above_prior"], stat="cities, diurnal, model beats prior", n=10,
              source=f.name, ledger="F.135")
        c.add("sbd.above_anchors", S["diurnal_cities_model_above_anchors"], stat="cities, diurnal, model beats anchors",
              n=10, source=f.name, ledger="F.135")


def panels(c: Claims) -> None:
    """The city panels behind the thesis's results, each count read from the claim that reports on it (review 9:
    a reader meets 104, 100, 86, 72, 47, 43, 25, 23 and 10 cities and needs one table that says which is which)."""
    src = {"panel.ladder_frame": "frame.cities", "panel.km_rung": "v2.km.reco.unio.gK2_rmse.median",
           "panel.likeforlike": "v2.review.registered_loco.reco.gL2s_rmse.median",
           "panel.station_count": "v2.review.k.day2.median", "panel.confirmation": "v2.conf.reco.first2_rmse.median",
           "panel.siting": "site.cities", "panel.tropical_level": "lvl.tropical.n",
           "panel.spatial_curve": "v2.curve.full.holm_crossing", "panel.scorecard": "scorecard.cities"}
    for tag, from_tag in src.items():
        r = c.rows.get(from_tag)
        if r is None or r.get("n") is None:
            continue
        c.add(tag, int(r["n"]), stat=f"cities behind {from_tag}", n=int(r["n"]), source=r["source"], ledger=r["ledger"])


def registered_v2(c: Claims) -> None:
    """F.117-F.123 and the 2026-10-06 review (docs/review_remediation_plan_2026-10-06.md).
    New keys under `v2.*`; the older ladder keys are left in place (they state what the
    superseded files say) and docs/thesis_change_list_2026-10-06.md maps old to new."""
    L2 = MOD / "ladder_v2"

    def put(tag, v, stat, n, src, led, note=""):
        c.add(tag + ".median", v["median"], stat=stat, n=n, source=src, ledger=led, note=note)
        lo, hi = v.get("cluster", [v.get("lo"), v.get("hi")])[:2] if "cluster" in v else (v["lo"], v["hi"])
        c.add(tag + ".lo", lo, stat="2.5th percentile, two-level cluster bootstrap", n=n, source=src, ledger=led)
        c.add(tag + ".hi", hi, stat="97.5th percentile, two-level cluster bootstrap", n=n, source=src, ledger=led)

    f = L2 / "confirm_REGISTERED_summary.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8")); src = f.name
        names = {"first2_rmse": "H1 first two stations, as a calibration (% daily RMSE)",
                 "s36_rmse": "H2 stations three to six, as a calibration (points)",
                 "bg_rmse": "H3 same-network background series (%)",
                 "bgm2_rmse": "H4 background minus first two, as constructed (points)",
                 "bgm2_exceed": "H5 the same, balanced exceedance error at 15 ug/m3 (points)"}
        for arm in ("reconstruction", "prospective"):
            for key, lab in names.items():
                v = S[arm].get(f"pooled.{key}")
                if v:
                    put(f"v2.conf.{arm[:4]}.{key}", v, f"median over confirmation cities; {lab}",
                        v["n"], src, "F.117")
        m = S["reconstruction"]["moderator.bgm2_rmse"]["abs_lat"]
        put("v2.conf.m1_abslat", {"median": m["est"], "lo": m["lo"], "hi": m["hi"]},
            "M1 slope of H4 on |latitude| (points per degree), median regression", 68, src, "F.117")
        c.add("v2.conf.n_cities", S["config"]["scored"], stat="confirmation cities scored",
              n=S["config"]["scored"], source=src, ledger="F.117")
    f = L2 / "rich_REGISTERED_summary.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        v = S["reconstruction.confirmation.r1_rich_over_base"]
        put("v2.rich.bud0_gain", v, "richer sensorless rung over the base rung (% daily RMSE)", v["n"],
            f.name, "F.118")
    f = L2 / "learners_REGISTERED_summary.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        for L, lab in (("L1", "TabPFN"), ("L2", "14-day GRU"), ("L3", "HGB + ventilation physics")):
            v = S.get(f"{L}.reconstruction.confirmation.skill_vs_L0")
            if v:
                put(f"v2.learn.{L}_vs_hgb", v, f"{lab} Bud0 skill relative to gradient boosting (%)",
                    v["n"], f.name, "F.120")
    f = L2 / "fullnet_endpoints.json"
    if f.exists():
        S = json.load(open(f, encoding="utf-8"))
        for N in ("N1", "N2", "N3", "N4", "N5"):
            put(f"v2.fullnet.{N}", S[N], f"full-network ladder endpoint {N} ({S[N]['key']})", S[N]["n"],
                f.name, "F.122")

    # spatial curve, with the review's corrections
    for frame, tag, led in (("spatial_curve", "reg", "F.119"), ("spatial_curve_full", "full", "F.123")):
        a = MOD / frame / "analysis"
        p = a / "x5_erratum.json"
        if p.exists():
            S = json.load(open(p, encoding="utf-8"))
            for k in ("3", "5", "8"):
                v = S["E3"]["by_k"].get(k)
                if v:
                    put(f"v2.curve.{tag}.x5_e3_k{k}", v, f"cLHS minus random siting, kriging, k={k} (rho)",
                        v["cities"], p.name, led, note="corrects the registered pooled X5 interval (bug S1)")
        p = a / "reanalysis.json"
        if p.exists():
            S = json.load(open(p, encoding="utf-8"))
            h = S["S4_holm_crossover"]
            c.add(f"v2.curve.{tag}.holm_crossing", h["crossing"], stat="cities whose kriging beats the "
                  "built-up raster at some k after a Holm correction", n=h["cities"], source=p.name, ledger=led)
            c.add(f"v2.curve.{tag}.mde_empirical", S["S7"]["limit_with_empirical_sd"],
                  stat="detection limit with the empirical SD of per-city differences", n=S["S7"]["countries"],
                  source=p.name, ledger=led)
            t3 = S["S6_tropical_minus_other"].get("3")
            if t3:
                v = t3["dz_kriging_minus_raster_diff"]
                put(f"v2.curve.{tag}.trop_minus_other_k3", {"median": v["est"], "lo": v["lo"], "hi": v["hi"]},
                    "tropical minus other cities, kriging minus raster, Fisher-z, k=3",
                    t3["n_trop"] + t3["n_other"], p.name, led)
        p = a / "satellite_benchmark.json"
        if p.exists():
            S = json.load(open(p, encoding="utf-8"))
            for key in ("GHAP", "GHAP_minus_E1", "E3k3_minus_GHAP"):
                put(f"v2.curve.{tag}.{key.lower()}", S[key], f"satellite 1 km PM2.5 benchmark: {key} (rho)",
                    S[key]["cities"], p.name, led)

    # Kandy partition sensitivity (review K-a/K-c) and humidity (K-b)
    p = REPO / "data" / "processed" / "decomp" / "f_sensitivity.csv"
    if p.exists():
        d = pd.read_csv(p).groupby(["day", "stat"]).f.mean()
        c.add("v2.f.cap_min", float(d.min()), stat="lowest 2019-2023 mean f across cap day/statistic choices",
              n=len(d), source=p.name, ledger="F.124")
        c.add("v2.f.cap_max", float(d.max()), stat="highest 2019-2023 mean f across cap day/statistic choices",
              n=len(d), source=p.name, ledger="F.124")
        c.add("v2.f.cap_min2", f"{float(d.min()):.2f}", stat="two-decimal display of v2.f.cap_min", n=len(d),
              source=p.name, ledger="F.124")
        c.add("v2.f.cap_max2", f"{float(d.max()):.2f}", stat="two-decimal display of v2.f.cap_max", n=len(d),
              source=p.name, ledger="F.124")
    p = REPO / "data" / "processed" / "decomp" / "rh_sensitivity.csv"
    if p.exists():
        d = pd.read_csv(p).set_index("variant")
        for v in ("constant_rh80", "barkjohn_hourly_rh"):
            c.add(f"v2.rh.{v}.peak_to_trough", float(d.loc[v, "peak_to_trough"]),
                  stat="FECT normalised diurnal peak/trough ratio", n=2, source=p.name, ledger="F.124")

    # temporal anchor T(t): the DEPLOYED lag-free model's own leave-one-month-out skill (review 2026-10-07).
    # The 0.581 often quoted belongs to the lagged blend (observed-PM lags), a nowcaster, not to T(t).
    pt = REPO / "data" / "processed" / "stage1_v3" / "training" / "summary_v3_lgbm_lagfree.csv"
    if pt.exists():
        r = pd.read_csv(pt).iloc[0]
        for k, col, lab in (("r2", "r2_pooled", "R squared"), ("rmse", "rmse_pooled", "RMSE, ug/m3"),
                            ("cov90", "cov90_pooled", "90 % interval coverage before conformal correction")):
            c.add(f"v2.tanchor.lagfree.{k}", float(r[col]), stat=f"lag-free T(t), pooled hourly leave-one-month-out {lab}",
                  n=int(r["n_obs"]), source=pt.name, ledger="F.124")
    pb = REPO / "data" / "processed" / "stage1_v3" / "training" / "summary_blend_v3.csv"
    if pb.exists():
        b = pd.read_csv(pb)
        row = b[b.model.str.contains("blend", case=False)].iloc[0] if b.model.str.contains("blend", case=False).any() else b.iloc[-1]
        c.add("v2.tanchor.lagged_blend.r2", float(row["r2"]), stat="lagged blend (uses observed-PM lags; a nowcaster, "
              "not the deployed T(t)), pooled hourly leave-one-month-out R squared", n=int(row["n"]), source=pb.name,
              ledger="F.124")

    # data-QA sensitivity (2026-10-07): same-day first-two gain by network, after the CNEMC timezone/duplicate fix
    pc = L2 / "review_registered_loco_clean_percity_symmetric_reconstruction.csv"
    if pc.exists():
        d = pd.read_csv(pc, index_col=0)
        for lab, sub in (("cnemc", d[d.cluster == "CNEMC"]), ("other", d[d.cluster != "CNEMC"])):
            c.add(f"v2.review.clean.{lab}.gL2s_median", float(sub.gL2s_rmse.median()),
                  stat=f"median % daily RMSE gain, first two read daily, {lab} cities (clean data)",
                  n=int(sub.gL2s_rmse.notna().sum()), source=pc.name, ledger="F.124")

    # F.117 addendum: paired MAIAC - GHAP on background minus first two (discovery, v2 estimator, exploratory)
    pm = L2 / "maiac_s21_b5_crossfit_c18_grid_dv2_percity_reconstruction.csv"
    pg = L2 / "ghap_s21_b5_crossfit_c18_grid_dv2_percity_reconstruction.csv"
    if pm.exists() and pg.exists():
        import numpy as _np
        sys.path.insert(0, str(REPO / "scripts"))
        import ladder_v2 as _L
        m = pd.read_csv(pm, index_col=0); g = pd.read_csv(pg, index_col=0)
        j = (m.bgm2_rmse - g.bgm2_rmse).dropna()
        cl = m.cluster.reindex(j.index).astype(str).to_numpy()
        b = _L.boot_cluster(j.to_numpy(), cl, _np.random.default_rng(20260823), 4000)
        put("v2.ghap.maiac_minus_ghap_bgm2", {"median": float(j.median()), "lo": float(_np.percentile(b, 2.5)),
                                              "hi": float(_np.percentile(b, 97.5))},
            "paired MAIAC minus GHAP, background minus first two (discovery, exploratory)", len(j),
            f"{pm.name} vs {pg.name}", "F.117 addendum")
        c.add("v2.ghap.share_positive", float((j > 0).mean() * 100), stat="per cent of cities with MAIAC − GHAP > 0",
              n=len(j), source=pm.name, ledger="F.117 addendum")

    # ladder re-analysis (review L1-L3), once run
    for fr, bud in (("registered", "loco"), ("full", "loco"), ("registered", "lono"), ("registered", "loco_clean")):
        p = L2 / f"review_{fr}_{bud}_summary.json"
        if not p.exists():
            continue
        S = json.load(open(p, encoding="utf-8"))
        for arm in ("reconstruction", "prospective"):
            blk = S.get(f"{arm}.union.symmetric", {})
            for key in ("gL2s_rmse", "gBGall_rmse", "gBG2_rmse", "gM2_rmse", "BGallmL2s_rmse",
                        "BG2mL2s_rmse", "M2mL2s_rmse", "BGallmL2s_exceed"):
                v = blk.get(key)
                if v:
                    put(f"v2.review.{fr}_{bud}.{arm[:4]}.{key}", v,
                        f"same-day symmetric arm {key} (exploratory, review L1)", v["n"], p.name, "F.124")
        if bud == "loco" and fr == "full":
            pk = L2 / "review_k_full_summary.json"
            if pk.exists():
                K = json.load(open(pk, encoding="utf-8"))
                for k in range(1, 9):
                    for m in ("day", "cal"):
                        v = K.get(f"{m}{k}_rmse")
                        if v:
                            put(f"v2.review.k.{m}{k}", v, f"{k} stations, {'read daily' if m == 'day' else 'recalibration only'}"
                                " (% daily RMSE over Bud0)", v["n"], pk.name, "F.124")
                v = K.get("day2_rmse")
                if v:
                    c.add("v2.review.k.cities", v["n"], stat="cities in the station-count sweep (full networks)",
                          n=v["n"], source=pk.name, ledger="F.124")
                v = K.get("dayextra2_rmse")
                if v:
                    put("v2.review.k.day_second_over_first", v, "second daily station over the first (points)",
                        v["n"], pk.name, "F.124")
        if bud == "lono":
            v = S.get("reconstruction.confirmation.registered_all", {}).get("first2_rmse")
            if v:
                put("v2.review.lono.conf.first2_rmse", v, "confirmation cities: first two (calibration) with "
                    "leave-one-network-out Bud0", v["n"], p.name, "F.124")
            v = S.get("reconstruction.union.registered_all", {}).get("first2_rmse")
            if v:
                put("v2.review.lono.first2_rmse", v, "first two (calibration) with leave-one-network-out Bud0",
                    v["n"], p.name, "F.124")


def cluster_bootstrap(c: Claims) -> None:
    """F.104 -- cities are not independent units, so resample CLUSTERS."""
    f = MOD / "cluster_bootstrap.json"
    if not f.exists():
        return
    with open(f, encoding="utf-8") as fh:
        S = json.load(fh)
    src = "cluster_bootstrap.json"
    c.add("clust.n_clusters", S["n_clusters"],
          stat="network by country clusters holding the panel's cities",
          n=S["n_cities"], source=src, ledger="F.104")
    c.add("clust.largest_n", S["largest_cluster_n"],
          stat="cities in the largest cluster", n=S["n_cities"], source=src, ledger="F.104",
          note="one national network; resampling cities independently treats these as "
               "independent draws when they share an operator, a fleet and a pipeline")
    c.add("clust.singletons", S["singleton_clusters"],
          stat="clusters containing a single city", n=S["n_clusters"], source=src,
          ledger="F.104",
          note="why a naive intra-class correlation is inflated on this panel: a singleton has "
               "no within-cluster variance, so the statistic is quoted only over multi-city "
               "clusters")
    for key, tag in (("ghap.first two sensors", "first2"),
                     ("ghap.sensors three to six", "stn3to6"),
                     ("ghap.a background series", "bg")):
        p = S["pooled"].get(key)
        if not p:
            continue
        c.add("clust." + tag + ".median", p["median"],
              stat="median percentage RMSE reduction across cities",
              n=S["n_cities"], source=src, ledger="F.104")
        c.add("clust." + tag + ".lo", p["cluster"][0],
              stat="2.5th percentile, hierarchical bootstrap over clusters then cities",
              n=S["n_clusters"], source=src, ledger="F.104")
        c.add("clust." + tag + ".hi", p["cluster"][1],
              stat="97.5th percentile, hierarchical bootstrap over clusters then cities",
              n=S["n_clusters"], source=src, ledger="F.104")
        c.add("clust." + tag + ".widening", p["width_ratio"],
              stat="cluster interval width divided by city interval width",
              n=S["n_clusters"], source=src, ledger="F.104",
              note="above one means the city count overstates the effective sample size")
        c.add("clust." + tag + ".icc", p["icc_multi"],
              stat="fraction of between-city variance lying between clusters, computed only "
                   "over cities that have a cluster sibling",
              n=S["n_cities"], source=src, ledger="F.104")
    for lad in ("ghap", "maiac"):
        inv = S.get("inversion", {}).get(lad)
        if not inv:
            continue
        c.add("clust.inv." + lad + ".n_cities", inv["n_cities"],
              stat="deep-tropical cities carrying the inversion", n=inv["n_cities"],
              source=src, ledger="F.104")
        c.add("clust.inv." + lad + ".n_clusters", inv["n_clusters"],
              stat="clusters holding the deep-tropical cities", n=inv["n_cities"],
              source=src, ledger="F.104",
              note="the band that carries the Kandy recommendation is almost all singletons, "
                   "so clustering costs it nothing")
        c.add("clust.inv." + lad + ".lo", inv["clust_lo"],
              stat="2.5th percentile of the paired inversion, cluster bootstrap",
              n=inv["n_cities"], source=src, ledger="F.104")
        c.add("clust.inv." + lad + ".hi", inv["clust_hi"],
              stat="97.5th percentile of the paired inversion, cluster bootstrap",
              n=inv["n_cities"], source=src, ledger="F.104")


def spatial_tournament(c: Claims) -> None:
    """F.105 -- is the spatial null a property of the data, or of one model family?"""
    f = MOD / "spatial_tournament.json"
    if not f.exists():
        return
    with open(f, encoding="utf-8") as fh:
        S = json.load(fh)
    src = "spatial_tournament.json"
    fam = S["families"]
    c.add("tour.cities", S["cities"], stat="cities in the tournament", n=S["cities"],
          source=src, ledger="F.105")
    c.add("tour.stations", S["stations"], stat="stations in the tournament", n=S["cities"],
          source=src, ledger="F.105")
    c.add("tour.families", sum(1 for v in fam.values() if v.get("setting") != "oracle") - 1,
          stat="admissible model families tested against the benchmark", n=S["cities"],
          source=src, ledger="F.105")
    c.add("tour.benchmark", fam["benchmark"]["median_rho"],
          stat="median held-out rank correlation of the single best free raster",
          n=S["cities"], source=src, ledger="F.105")
    for k, tag in (("lur_stepwise", "lur"), ("gp_covariates", "gp"),
                   ("random_forest", "rf"), ("mixed_effects", "mixed")):
        v = fam.get(k)
        if not v:
            continue
        c.add("tour." + tag + ".rho", v["median_rho"],
              stat="median held-out rank correlation, leave-one-city-out", n=v.get("n"),
              source=src, ledger="F.105")
        c.add("tour." + tag + ".paired", v["paired"],
              stat="paired median advantage over the benchmark, within city", n=v["n"],
              source=src, ledger="F.105")
        c.add("tour." + tag + ".lo", v["lo"], stat="2.5th percentile, bootstrap over cities",
              n=v["n"], source=src, ledger="F.105")
        c.add("tour." + tag + ".hi", v["hi"], stat="97.5th percentile, bootstrap over cities",
              n=v["n"], source=src, ledger="F.105")
    c.add("tour.best_rho", S["best_admissible_rho"],
          stat="best median rank correlation among admissible families", n=S["cities"],
          source=src, ledger="F.105",
          note="no admissible family beats the benchmark by more than the registered "
               "detection limit of 0.130")
    for k, tag in (("kriging", "krige"), ("idw", "idw"), ("gwr_oracle", "gwr")):
        v = fam.get(k)
        if v:
            c.add("tour.oracle_" + tag, v["median_rho"],
                  stat="median rank correlation with the city's own stations visible, "
                       "leave-one-station-out",
                  n=v["n"], source=src, ledger="F.105",
                  note="ORACLE and inadmissible for a city with no monitors; reported as an "
                       "upper bound and never compared with the benchmark")


def srep_external(c: Claims) -> None:
    """F.106 -- representativeness error identified from instruments rather than from the field."""
    f = MOD / "srep_external_check.json"
    if not f.exists():
        return
    with open(f, encoding="utf-8") as fh:
        S = json.load(fh)
    src = "srep_external_check.json"
    c.add("srep.panel_cells", S["panel_cells"],
          stat="model cells holding two or more panel instruments", n=S["panel_cities"],
          source=src, ledger="F.106")
    c.add("srep.panel_stations", S["panel_stations"],
          stat="instruments in those cells", n=S["panel_cities"], source=src, ledger="F.106")
    c.add("srep.panel_cities", S["panel_cities"], stat="cities contributing such a cell",
          n=S["panel_cities"], source=src, ledger="F.106")
    c.add("srep.kandy_cells", S["kandy_cells"],
          stat="model cells at Kandy holding two or more transect sites", n=S["kandy_sites"],
          source=src, ledger="F.106")
    c.add("srep.kandy_sites", S["kandy_sites"],
          stat="transect sites falling in those cells", n=S["kandy_cells"],
          source=src, ledger="F.106")
    c.add("srep.panel_cv", S["panel_cv"],
          stat="observed within-cell coefficient of variation, median over cells",
          n=S["panel_cells"], source=src, ledger="F.106")
    c.add("srep.kandy_cv", S["kandy_cv"],
          stat="observed within-cell coefficient of variation at Kandy, median over cells",
          n=S["kandy_cells"], source=src, ledger="F.106",
          note="a LOWER bound: three of the seven sites are censored at an upper sampling limit")
    c.add("srep.model_cv", S["model_cv"],
          stat="the model estimator's implied coefficient of variation at the same locations",
          n=S["kandy_cells"], source=src, ledger="F.106")
    c.add("srep.ratio_panel", S["ratio_panel"],
          stat="observed over modelled within-cell variability, panel", n=S["panel_cells"],
          source=src, ledger="F.106")
    c.add("srep.ratio_kandy", S["ratio_kandy"],
          stat="observed over modelled within-cell variability, Kandy", n=S["kandy_cells"],
          source=src, ledger="F.106",
          note="confounded: censoring shrinks the spread, different-day PM10 sampling widens it; direction unknown")


def loss_sensitivity(c: Claims) -> None:
    """F.109 -- does the ladder's ordering survive a change of loss function?"""
    f = MOD / "loss_sensitivity.json"
    if not f.exists():
        return
    with open(f, encoding="utf-8") as fh:
        S = json.load(fh)
    src = "loss_sensitivity.json"
    c.add("loss.cities", S["cities"], stat="cities scored under all four losses",
          n=S["cities"], source=src, ledger="F.109")
    c.add("loss.stream", S.get("stream", "maiac"),
          stat="satellite stream feeding the sensorless rung", n=S["cities"],
          source=src, ledger="F.109",
          note="MAIAC, the raw retrieval the thesis quotes, not the fused product")
    c.add("loss.who_threshold", S["who_24h"],
          stat="WHO 2021 24-hour guideline used as the exceedance threshold, ug/m3",
          n=S["cities"], source=src, ledger="F.109")
    names = {"first two sensors": "first2", "stations three to six": "stn3to6",
             "a background series": "bg"}
    for step, tag in names.items():
        for L in ("rmse", "mae", "tail", "exceedance"):
            v = S["steps"].get(step + "|" + L)
            if not v or v.get("median") is None:
                continue
            c.add("loss." + tag + "." + L, v["median"],
                  stat="median percentage reduction in " + L + " across cities",
                  n=v["n"], source=src, ledger="F.109")
            c.add("loss." + tag + "." + L + ".lo", v["lo"],
                  stat="2.5th percentile, bootstrap over cities", n=v["n"],
                  source=src, ledger="F.109")
            c.add("loss." + tag + "." + L + ".hi", v["hi"],
                  stat="97.5th percentile, bootstrap over cities", n=v["n"],
                  source=src, ledger="F.109")
    for L, v in S.get("inversion", {}).items():
        c.add("loss.inv." + L, v["median"],
              stat="deep-tropical local minus background advantage under " + L
                   + ", paired within city",
              n=v["n"], source=src, ledger="F.109",
              note="positive favours local observation, negative favours the background proxy")
        c.add("loss.inv." + L + ".lo", v["lo"],
              stat="2.5th percentile, bootstrap over cities", n=v["n"], source=src,
              ledger="F.109")
        c.add("loss.inv." + L + ".hi", v["hi"],
              stat="97.5th percentile, bootstrap over cities", n=v["n"], source=src,
              ledger="F.109")


def embedding_test(c: Claims) -> None:
    """F.111 -- EO foundation-model embeddings against the registered spatial bar."""
    f = MOD / "embedding_spatial_test.json"
    if not f.exists():
        return
    with open(f, encoding="utf-8") as fh:
        S = json.load(fh)
    src = "embedding_spatial_test.json"
    c.add("emb.osf", S["osf"], stat="OSF registration lodged before the analysis",
          n=S["cities"], source=src, ledger="F.111")
    c.add("emb.cities", S["cities"], stat="cities in the scoring frame", n=S["cities"],
          source=src, ledger="F.111")
    c.add("emb.stations", S["stations"], stat="stations in the scoring frame",
          n=S["cities"], source=src, ledger="F.111")
    c.add("emb.dims", S["dims"], stat="embedding dimensions per station", n=S["cities"],
          source=src, ledger="F.111")
    c.add("emb.f27_mde_lo", 0.65,
          stat="minimum detectable partial correlation of the SUPERSEDED 3-city embedding test",
          n=17, source="ledger F.28", ledger="F.111",
          note="recorded, not recomputed: the original run is superseded")
    c.add("emb.f27_mde_hi", 0.96,
          stat="the same quantity at Kathmandu, n=6", n=6, source="ledger F.28",
          ledger="F.111")
    c.add("emb.detection_limit", S["detection_limit"],
          stat="minimum detectable paired improvement on this frame, from F.105",
          n=S["cities"], source=src, ledger="F.111")
    mr = S["median_rho"]
    for k, tag in (("benchmark", "bench"), ("embeddings", "alone"),
                   ("existing", "existing"), ("combined", "combined")):
        c.add("emb.rho_" + tag, mr[k],
              stat="median held-out rank correlation across cities, leave-one-city-out",
              n=S["cities"], source=src, ledger="F.111")
    for tag, t in S["tests"].items():
        c.add("emb." + tag.lower() + ".paired", round(float(t["median"]), 3),
              stat="paired median within city", n=t["n"], source=src, ledger="F.111",
              note="paired, not a difference of medians: unpaired this comparison changes sign")
        c.add("emb." + tag.lower() + ".lo", round(float(t["lo"]), 3),
              stat="2.5th percentile, bootstrap over cities", n=t["n"], source=src,
              ledger="F.111")
        c.add("emb." + tag.lower() + ".hi", round(float(t["hi"]), 3),
              stat="97.5th percentile, bootstrap over cities", n=t["n"], source=src,
              ledger="F.111")


def precip_ladder(c: Claims) -> None:
    """F.112 -- does wet removal belong in the ladder's bottom rung? Registered, and refuted."""
    f = MOD / "precip_ladder.json"
    if not f.exists():
        return
    with open(f, encoding="utf-8") as fh:
        S = json.load(fh)
    src = "precip_ladder.json"
    R = S["results"]
    c.add("precip.osf", S["osf"], stat="OSF registration lodged before the analysis",
          n=S["cities_scored"], source=src, ledger="F.112")
    c.add("precip.cities_passing", S["cities_passing"],
          stat="cities passing the 90 per cent coverage gate", n=48, source=src,
          ledger="F.112")
    c.add("precip.cities_excluded", S["cities_excluded"],
          stat="cities excluded by the coverage gate", n=48, source=src, ledger="F.112",
          note="the exclusion is INLAND-biased, not coastal: 18 per cent coastal against 51, "
               "median coast distance 187 km against 46")
    c.add("precip.cities_scored", S["cities_scored"],
          stat="cities scored in both arms", n=S["cities_scored"], source=src, ledger="F.112",
          note="NOT the published 48-city frame; these numbers are not comparable to the headline")
    p1 = R["P1_bottom_rung"]
    c.add("precip.p1", round(float(p1["median"]), 3),
          stat="percentage RMSE reduction at the sensorless rung from adding precipitation",
          n=p1["n"], source=src, ledger="F.112", note="REFUTED: the interval spans zero")
    c.add("precip.p1_lo", round(float(p1["lo"]), 3), stat="2.5th percentile over cities",
          n=p1["n"], source=src, ledger="F.112")
    c.add("precip.p1_hi", round(float(p1["hi"]), 3), stat="97.5th percentile over cities",
          n=p1["n"], source=src, ledger="F.112")
    names = {"first two sensors": "first2", "stations three to six": "stn3to6",
             "a background series": "bg"}
    for step, tag in names.items():
        v = R.get(step)
        if not v:
            continue
        c.add("precip." + tag + ".without", v["without"],
              stat="median percentage gain on this subset WITHOUT precipitation",
              n=S["cities_scored"], source=src, ledger="F.112")
        c.add("precip." + tag + ".with", v["with_precip"],
              stat="median percentage gain on this subset WITH precipitation",
              n=S["cities_scored"], source=src, ledger="F.112")
        b = v["paired"]
        c.add("precip." + tag + ".paired", round(float(b["median"]), 3),
              stat="paired within-city change from adding precipitation", n=b["n"],
              source=src, ledger="F.112",
              note="the paired value is the effect; unpaired, this step appears to move 7.6 points")
    p5 = R.get("P5_deep_tropical")
    if p5:
        c.add("precip.p5_without", round(float(p5["without"]["median"]), 2),
              stat="deep-tropical local minus background, without precipitation",
              n=p5["without"]["n"], source=src, ledger="F.112")
        c.add("precip.p5_with", round(float(p5["with_precip"]["median"]), 2),
              stat="deep-tropical local minus background, with precipitation",
              n=p5["with_precip"]["n"], source=src, ledger="F.112",
              note="direction holds, magnitude roughly halves")

def cea_late_2026_10_31(c: Claims) -> None:
    """F.164: the station/satellite ratio after the station's late-2022 restart; F.167: the weekly rhythm built in."""
    f = REPO / "data" / "processed" / "v6gl03" / "v6gl03_level_check.json"
    if f.exists():
        j = json.loads(f.read_text(encoding="utf-8"))["R2_2022_23_vs_2019_21"]
        c.add("ceastep.ratio", round(j["ratio"], 2), stat="station/satellite ratio, 2022-10..2023 over 2019..2021 (V6.GL.03)",
              n=j["months"], source=f.name, ledger="F.164")
        c.add("ceastep.lo", round(j["ci95_ratio"][0], 2), stat="95% bootstrap, lower", n=j["months"], source=f.name, ledger="F.164")
        c.add("ceastep.hi", round(j["ci95_ratio"][1], 2), stat="95% bootstrap, upper", n=j["months"], source=f.name, ledger="F.164")
    f = DEC / "weekly_cycle_test.json"
    if f.exists():
        j = json.loads(f.read_text(encoding="utf-8"))
        c.add("wk.held_rms_old", round(j["held_profile_rms_log"]["old"], 3), stat="held-out RMS log error, day-type x band profile, before",
              n=j["hours"]["held"], source=f.name, ledger="F.167")
        c.add("wk.held_rms_new", round(j["held_profile_rms_log"]["new"], 3), stat="held-out RMS log error, day-type x band profile, after",
              n=j["hours"]["held"], source=f.name, ledger="F.167")
        c.add("wk.rest_morning", round(j["w"]["rest|morning"], 2), stat="fitted rest-day/workday factor, morning band",
              n=j["hours"]["fit"], source=f.name, ledger="F.167")
    f = DEC / "weekly_cycle_apply.json"
    if f.exists():
        j = json.loads(f.read_text(encoding="utf-8"))["years"]
        mx = max(abs(j[y]["annual_mean_change_pct"]) for y in ("2019", "2020", "2021", "2022", "2023"))
        c.add("wk.annual_change_max", round(mx, 1), stat="largest |annual mean change| from the weekly step, 2019-2023 (%)",
              n=5, source=f.name, ledger="F.167")
    f = DEC / "year_varying_season_2026_10_26.json"
    if f.exists():
        j = json.loads(f.read_text(encoding="utf-8"))
        P = j["periods"]
        ho = P["P4_2022-10_2023-08"]
        c.add("season.ho.obs_maxmin", round(ho["monthly_maxmin"]["obs"], 2), stat="station monthly max/min, held-out window",
              n=ho["days"], source=f.name, ledger="F.155")
        c.add("season.ho.field_maxmin", round(ho["monthly_maxmin"]["V0"], 2), stat="delivered field monthly max/min, held-out window",
              n=ho["days"], source=f.name, ledger="F.155")
        c.add("season.ho.v3_maxmin", round(ho["monthly_maxmin"]["V3"], 2), stat="background-season arm monthly max/min, held-out window",
              n=ho["days"], source=f.name, ledger="F.155")
        c.add("season.2019.obs_maxmin", round(P["P1_2019"]["monthly_maxmin"]["obs"], 2), stat="station monthly max/min, 2019",
              n=P["P1_2019"]["days"], source=f.name, ledger="F.155")
        v = j["pooled"]["V3"]
        c.add("season.v3.adv", round(v["mean"], 3), stat="level-free daily squared-error advantage of V3 over the field, pooled six periods",
              n=v["n"], source=f.name, ledger="F.155")
        c.add("season.v3.adv_lo", round(v["ci95"][0], 3), stat="95% month-block bootstrap, lower", n=v["n"], source=f.name, ledger="F.155")
        c.add("season.v3.adv_hi", round(v["ci95"][1], 3), stat="95% month-block bootstrap, upper", n=v["n"], source=f.name, ledger="F.155")
        c.add("season.v3.periods", j["support"]["V3"]["periods_nonnegative"], stat="periods with a non-negative advantage",
              n=6, source=f.name, ledger="F.155")


def build() -> dict:
    d = _ladder()
    c = Claims()
    frame(c, d)
    bottom_rung(c, d)
    ladder_steps(c, d)
    by_band(c, d)
    coastal(c, d)
    stream_coverage(c, d)
    instrument_class(c, d)
    learners(c)
    colombo(c)
    spatial(c)
    s1(c)
    r2(c)
    s2(c)
    chemistry(c)
    c1_satellite(c)
    maiac_ladder(c)
    partition(c)
    kandy_field(c)
    domain_and_resolution(c)
    colombo_donor(c)
    sensor_design(c)
    campaign_power(c)
    campaign_cost(c)
    station_count(c)
    siting(c)
    chemistry_deepening(c)
    ladder_order(c)
    learned_pattern(c)
    field_diagnostics(c)
    exposure_burden(c)
    nbro_pixel(c)
    kandy_application(c)
    confounds(c)
    blh_confound(c)
    dilution(c)
    lur_extra(c)
    lur(c)
    donor(c)
    identifiability(c)
    cluster_bootstrap(c)
    registered_v2(c)
    kandy_model_config(c)
    kandy_model_rung(c)
    review2(c)
    kandy_external_2026_10_11(c)
    cea_reference(c)
    seasonal_baseline(c)
    interval_background_checks(c)
    cea_late_2026_10_31(c)
    improvement_2026_10_20(c)
    controlled_rh_kappa(c)
    audit_support_2026_10_21(c)
    theory_2026_10_22(c)
    guide_2026_10_22(c)
    guide_systems_2026_10_26(c)
    guide_chem_2026_10_26(c)
    guide_atm_2026_10_26(c)
    guide_transport_2026_10_26(c)
    guide_aerosol_2026_10_26(c)
    guide_ts_2026_10_26(c)
    diurnal_and_widening(c)
    spatial_tournament(c)
    srep_external(c)
    loss_sensitivity(c)
    embedding_test(c)
    precip_ladder(c)
    panels(c)
    return dict(
        generated=str(date.today()),
        gate="Phase 1 of docs/improvement_plan_2026-09-01.md",
        rule="No number in any document is quoted from prose. Every claim resolves here.",
        claims=c.rows,
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="recompute and diff against the stored file; exit 1 on drift")
    a = ap.parse_args()

    fresh = build()

    if a.check:
        if not OUT.exists():
            print(f"FAIL  {OUT.name} does not exist -- run without --check first")
            return 1
        stored = json.loads(OUT.read_text(encoding="utf-8"))["claims"]
        drift = []
        for tag, row in fresh["claims"].items():
            if tag not in stored:
                drift.append(f"  NEW      {tag} = {row['value']}")
            elif isinstance(row["value"], float) and isinstance(stored[tag]["value"], (int, float)):
                if not np.isclose(row["value"], stored[tag]["value"], rtol=RTOL):
                    drift.append(f"  DRIFT    {tag}: stored {stored[tag]['value']} -> fresh {row['value']}")
            elif row["value"] != stored[tag]["value"]:
                drift.append(f"  DRIFT    {tag}: stored {stored[tag]['value']} -> fresh {row['value']}")
        for tag in stored:
            if tag not in fresh["claims"]:
                drift.append(f"  DROPPED  {tag}")
        if drift:
            print(f"FAIL  {len(drift)} claim(s) disagree with {OUT.name}:")
            print("\n".join(drift))
            return 1
        print(f"OK    {len(fresh['claims'])} claims reproduce exactly")
        return 0

    OUT.write_text(json.dumps(fresh, indent=2), encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)}  --  {len(fresh['claims'])} claims\n")
    for tag, row in fresh["claims"].items():
        note = f"   # {row['note'][:64]}" if row["note"] else ""
        print(f"  {tag:<42} {str(row['value']):>12}  [{row['stat']}, n={row['n']}]{note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
