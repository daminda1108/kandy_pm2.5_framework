"""Tests for the V6-H 2027 prospective test, pre-lodging amendment r4 (2026-12-17).
One or more tests per defect of docs/audit_2026-12-16/review_v6h_2027_model.md (F1, F2, M1-M8, m2, m3, m4, m6).
Fast: no booster is run except in the reference test, which is marked slow (set V6H_SLOW=1 to include it)."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
# The V6-H code reads the stored lag-free feature list and the frozen objects at import; both live under results/ and
# data/, which are not redistributed. In a clean clone (CI) the module is skipped with this reason instead of failing.
_NEEDS = [REPO / "results" / "models" / "stage1_v3" / "lgbm_lagfree_features.json",
          REPO / "data" / "processed" / "experiments" / "v5_audit_2026-12-15" / "frozen_v6h" / "MANIFEST.json"]
if not all(p.exists() for p in _NEEDS):
    pytest.skip("requires the local V6-H model files and frozen objects (not redistributed)", allow_module_level=True)
import prospective_2027_score as P  # noqa: E402
import pull_cea_kandy_aqms as PULL  # noqa: E402
import v6h_geoscf_bridge as BR  # noqa: E402
import v6h_predict as VP  # noqa: E402

V = P.V
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ---------- helpers ----------
def synth_truth(start, end, months_ok, seed=0, prof=None):
    """hourly local truth; full days in the months listed in months_ok, empty elsewhere."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, pd.Timestamp(end) + pd.Timedelta(hours=23), freq="h")
    idx = idx[idx.to_period("M").astype(str).isin(months_ok)]
    prof = np.asarray(prof if prof is not None else json.loads(P.PHASE_REF.read_text())["pm25_profile_mean1"])
    day = np.exp(rng.normal(0, 0.3, len(idx) // 24 + 1))[np.arange(len(idx)) // 24]
    return pd.Series(20 * prof[idx.hour] * day * np.exp(rng.normal(0, 0.05, len(idx))), index=idx)


# ---------- F1 / frozen objects ----------
def test_f1_manifest_and_frozen_shas():
    assert sha(P.FROZEN / "MANIFEST.json") == P.MANIFEST_SHA == VP.MANIFEST_SHA
    man = json.loads((P.FROZEN / "MANIFEST.json").read_text())
    assert man["revision"].startswith("r3") and len(man["hour_factors_local_full"]) == 24
    assert sha(VP.REF_V6H) == man["reference_predictions"]["sha256"]
    assert sha(VP.REF_V5) == VP.REF_V5_SHA
    assert sha(BR.FROZEN_JSON) == P.BRIDGE_SHA == VP.BRIDGE_SHA
    assert sha(P.PHASE_REF) == P.PHASE_REF_SHA
    assert sha(REPO / "scripts" / "v6h_predict.py") == P.PREDICTOR_SHA


@pytest.mark.skipif(os.environ.get("V6H_SLOW") != "1", reason="runs the boosters on 2019-2025 (minutes)")
def test_f1_m6_reference_reproduced_by_operational_predictor():
    out = VP.reference_check()
    assert out["v6h_max_abs_diff"] < 1e-9 and out["v5_max_abs_diff"] < 1e-9


# ---------- F2 / M1 sufficiency and window extension ----------
def test_f2_short_record_is_not_scorable():
    oh = synth_truth("2027-01-01", "2027-12-31", ["2027-01", "2027-02"])
    s = pd.Series(1.0, index=oh.index)
    r = P.score_window(s, s, s, s, oh, ("2027-01-01", "2027-12-31"))
    assert r["status"] == "NOT SCORABLE" and "P1" not in r


def test_m1_end_is_first_sufficient_eligible_month():
    months = ["2027-01", "2027-03", "2027-05", "2027-07", "2027-09", "2027-11", "2027-12", "2028-02", "2028-03"]
    oh = synth_truth("2027-01-01", "2028-06-30", months)
    last = pd.Timestamp("2028-06-30 23:00")
    r = P.choose_end(oh, "2028-07-15", last)
    assert r["status"] == "end fixed" and r["end"] == "2028-02-29"               # 7 months in 2027, 8th in Feb 2028
    assert [t["end"] for t in r["trail"]] == ["2027-12-31", "2028-01-31", "2028-02-29"]


def test_m1_pending_then_not_scorable():
    oh = synth_truth("2027-01-01", "2028-06-30", ["2027-01", "2027-02", "2027-03"])
    last = pd.Timestamp("2028-06-30 23:00")
    assert P.choose_end(oh, "2028-02-10", last)["status"] == "PENDING"             # 2028-02-29 not yet covered
    assert P.choose_end(oh, "2028-07-15", last)["status"] == "NOT SCORABLE"
    assert P.ENDS[0] == "2027-12-31" and P.ENDS[-1] == "2028-06-30" and len(P.ENDS) == 7


def test_m1_cams_coverage_gates_the_end():
    oh = synth_truth("2027-01-01", "2027-12-31", [f"2027-{m:02d}" for m in range(1, 13)])
    r = P.choose_end(oh, "2028-07-15", pd.Timestamp("2027-11-30 23:00"))          # EAC4 not yet to Dec
    assert r["status"] == "PENDING" and r["next_end"] == "2027-12-31"


# ---------- M2 bridge ----------
def test_m2_bridge_frozen_and_verified_band():
    rec = BR.load_frozen(P.BRIDGE_SHA)
    assert rec["v2"] == {"collection": "NASA/GEOS-CF/v2/ana/tavg1hr", "band": "PM25_RH35",
                         "first_hour_utc": "2025-08-04 09:00"}
    assert rec["chosen"] == min(("Q", "H", "QH"), key=lambda c: rec["cv"][c]["cv_log_rmse"])
    assert rec["overlap_hours"] >= 60 * 24
    for n, h in rec["inputs_sha256"].items():
        assert sha(BR.SRC / n) == h


def test_m2_bridge_restores_the_v1_daily_cycle():
    rec = BR.load_frozen(); J = BR.load_overlap(); hr = BR.local_hour(J.index)
    y = BR.apply(J.v2.tz_localize(None) if J.v2.index.tz is not None else J.v2, rec)
    assert BR.profile_err(y.to_numpy(), J.v1.to_numpy(), hr) < 0.1 * BR.profile_err(J.v2.to_numpy(), J.v1.to_numpy(), hr)


def test_m2_splice_uses_v1_then_bridged_v2_and_training_features():
    rec = BR.load_frozen()
    idx = pd.date_range("2025-12-30", "2026-01-05", freq="h", tz="UTC")
    v1 = pd.Series(40.0, index=idx[idx <= pd.Timestamp(rec["v1"]["last_hour_utc"], tz="UTC")])
    v2 = pd.Series(30.0, index=idx)
    s = VP.spliced_geoscf(v1, v2, rec)
    cut = pd.Timestamp(rec["v1"]["last_hour_utc"], tz="UTC")
    assert (s[s.index <= cut] == 40.0).all()
    assert np.allclose(s[s.index > cut], BR.apply(v2[v2.index > cut], rec))


def test_m2_geoscf_features_match_the_training_builder():
    G = pd.read_parquet(V.GRIDS / "inference_grid_2025_s12451.parquet")
    raw = pd.concat([pd.read_csv(REPO / f"data/raw/geos_cf/kandy_geos_cf_{y}.csv") for y in (2024, 2025)])
    f = VP.geoscf_features(pd.Series(raw.PM25_RH35_GCC.to_numpy(), index=pd.to_datetime(raw.datetime, utc=True)))
    M = G.assign(datetime_utc=pd.to_datetime(G.datetime_utc, utc=True)).merge(f, on="datetime_utc", suffixes=("", "_n"))
    for c in ("c_prior_scaled", "geos_cf_dt_1h", "geos_cf_dt_3h", "geos_cf_anom_24h", "hours_since_geos_obs"):
        a, b = M[c].to_numpy(float), M[c + "_n"].to_numpy(float)
        ok = ~np.isnan(a) & ~np.isnan(b)
        assert ok.mean() > 0.99 and np.abs(a[ok] - b[ok]).max() < 1e-6, c


# ---------- M3 ended satellites ----------
def test_m3_ended_stream_rule():
    G = pd.read_parquet(V.GRIDS / "inference_grid_2024_s12451.parquet").head(24 * 10)
    out = VP.apply_satellite_rules(G, {"maiac": "2024-01-04", "tropomi": None})
    t = pd.to_datetime(out.datetime_utc, utc=True)
    after = (t >= pd.Timestamp("2024-01-05", tz="UTC")).to_numpy()
    for c in ("aod_maiac", "hours_since_aod_overpass"):
        assert out.loc[after, c].isna().all()
        pd.testing.assert_series_equal(out.loc[~after, c], G.loc[~after, c], check_dtype=False)
    for c in ("tropomi_no2_mol_m2", "hours_since_no2_overpass", "no2_blh_ratio"):
        pd.testing.assert_series_equal(out[c], G[c])


def test_m3_streams_cover_every_satellite_feature():
    feats = json.loads((REPO / "results/models/stage1_v3/lgbm_lagfree_features.json").read_text())["features"]
    sat = {c for c in feats if "aod" in c or "no2" in c or "tropomi" in c}
    declared = {c for s in VP.STREAMS.values() for c in s["value"] + [s["counter"]]}
    assert sat == declared


# ---------- M5 decision rule ----------
def _p1(est, se, margin, df=11):
    r = {"est": est, "se": se, "df": df, "lo": est - 2.2 * se, "hi": est + 2.2 * se, "margin": margin}
    r.update(p_vs_margin=P.p_upper_below(r, margin), p_below_0=P.p_upper_below(r, 0.0),
             p_above_margin=1 - P.p_upper_below(r, margin))
    return r


def _d1(est, se, df=11):
    r = {"est": est, "se": se, "df": df, "lo": est - 2.2 * se, "hi": est + 2.2 * se}
    r["p_below_0"] = P.p_upper_below(r, 0.0)
    return r


def test_m5_holm_governs_and_superiority_is_sequential():
    d = P.decide(_p1(-0.05, 0.005, 0.01), _d1(-0.01, 0.001))
    assert d["P1_verdict"] == "better" and d["D1_verdict"] == "supported"
    d = P.decide(_p1(-0.002, 0.004, 0.012), _d1(-0.01, 0.001))
    assert d["P1_verdict"] == "non-inferior"
    d = P.decide(_p1(0.006, 0.007, 0.012), _d1(-0.01, 0.001))
    assert d["P1_verdict"] == "inconclusive"
    d = P.decide(_p1(0.05, 0.005, 0.012), _d1(0.002, 0.001))
    assert d["P1_verdict"] == "worse" and d["D1_verdict"] == "not supported"
    # Holm: the larger p is not multiplied, the smaller is doubled
    adj, mult = P.holm({"a": 0.01, "b": 0.04})
    assert adj == {"a": 0.02, "b": 0.04} and mult == {"a": 2, "b": 1}


def test_m5_superiority_never_better_than_noninferiority():
    d = P.decide(_p1(-0.004, 0.003, 0.0005), _d1(-0.01, 0.001))
    assert d["holm_adjusted"]["P1_superiority"] >= d["holm_adjusted"]["P1_noninferiority"]


# ---------- M6 time-zone guard and whole UTC years (m4) ----------
def test_m6_tz_guard():
    aware = pd.date_range("2027-01-01", periods=3, freq="h", tz="Asia/Colombo")
    s = P.local_series(aware, [1, 2, 3], None)
    assert str(s.index[0]) == "2027-01-01 00:00:00"
    with pytest.raises(SystemExit):
        P.local_series(aware.tz_localize(None), [1, 2, 3], None)
    s2 = P.local_series(pd.DatetimeIndex(["2026-12-31 18:30"]), [1.0], "utc")
    assert str(s2.index[0]) == "2027-01-01 00:00:00"


def test_m4_whole_utc_years_required():
    g = lambda a, b: pd.DataFrame({"datetime_utc": pd.date_range(a, b, freq="h", tz="UTC")})
    VP.check_utc_years(pd.concat([g("2026-01-01", "2026-12-31 23:00"), g("2027-01-01", "2027-03-01")]))
    with pytest.raises(SystemExit):
        VP.check_utc_years(g("2027-01-01 05:00", "2027-12-31 23:00"))
    with pytest.raises(SystemExit):
        VP.check_utc_years(pd.concat([g("2026-01-01", "2026-06-30"), g("2027-01-01", "2027-03-01")]))


# ---------- M7 truth pull ----------
def _rows(src):
    return pd.DataFrame({"pm2_5": [10.0, 11.0], "pm10": [None, None], "o3": [1, 1], "co": [1, 1], "no2": [1, 1],
                         "so2": [1, 1], "created_at": ["2026-01-01 00:00:00", "2026-01-01 01:00:00"],
                         "source_set": [src, src], "t_local": ["2026-01-01 00:00:00", "2026-01-01 01:00:00"]})


def test_m7_revision_check_refuses_lost_or_changed_rows():
    old = _rows("live"); new = old.copy()
    assert PULL.revision_check(old, new, "2026-02-01").empty
    new.loc[0, "pm2_5"] = 99.0
    assert len(PULL.revision_check(old, new, "2026-02-01")) == 1
    assert len(PULL.revision_check(old, new.iloc[1:], "2026-02-01")) == 1
    assert PULL.revision_check(old, new, "2025-12-31").empty                    # inside the re-fetch window: allowed


def test_m7_live_takes_precedence_over_manual():
    h = pd.concat([_rows("live"), _rows("set5").assign(t_local=["2026-01-01 00:30:00", "2026-01-01 05:00:00"])])
    keep, ov = PULL.precedence(h.reset_index(drop=True))
    assert len(ov) == 1 and ov.iloc[0].t_local == "2026-01-01 00:30:00"
    assert set(keep.source_set) == {"live", "set5"} and len(keep) == 3


def test_m7_rebuild_from_cache_reproduces_the_stored_record():
    h, ov = PULL.build_from_cache(pd.Timestamp.today().strftime("%Y-%m-%d"))
    old = pd.read_csv(PULL.CSV)
    assert PULL.revision_check(old, h, "2100-01-01").empty and len(ov) == 0


def test_m7_no_unbounded_default_range():
    src = (REPO / "scripts" / "pull_cea_kandy_aqms.py").read_text(encoding="utf-8")
    assert 'default="2023-12-31"' not in src and "os.replace" in src


# ---------- M8 phase guard ----------
def test_m8_phase_check_passes_on_reference_and_refuses_shift():
    months = [f"2027-{m:02d}" for m in range(1, 13)]
    oh = synth_truth("2027-01-01", "2027-12-31", months)
    assert P.phase_check(oh)["status"] == "pass"
    for k in (5, 6, -5, -6):
        sh = oh.copy(); sh.index = sh.index + pd.Timedelta(hours=k)
        assert P.phase_check(sh)["status"] == "PHASE CHECK FAILED", k
    sh = oh.copy(); sh.index = sh.index + pd.Timedelta(hours=1)
    assert P.phase_check(sh)["status"] == "pass"


def test_m8_phase_check_on_2019_2023_record():
    oh, _ = P.truth_raw()
    h = P.truth_hourly(oh[(oh.index >= "2019-01-01") & (oh.index < "2024-01-01")])
    r = P.phase_check(h)
    assert r["status"] == "pass" and r["pooled_lag_h"] == 0


def test_m8_identifier_guard():
    c = pd.DataFrame({"source_set": ["live", "live", "set1"], "identifier": ["1791570600", "1756900800", "x.xlsx"],
                      "created_at": ["2026-10-10 00:00:00", "2025-09-03 12:29:59", "2019-01-03 10:30:00"]})
    off = P.ident_offset_h(c)
    assert off.iloc[0] == 5.5 and abs(off.iloc[1] - 5.5) > 1 and np.isnan(off.iloc[2])


def test_m8_truth_loader_equals_v5_loader_on_2019_2023():
    a = V.cea_hourly(); b, info = P.truth_raw()
    w = lambda s: s[(s.index >= "2019-01-01") & (s.index < "2024-01-01")]
    assert w(a).equals(w(b))
    assert info["live_excluded_ident"] / info["live_rows"] < P.IDENT_MAX_EXCLUDED


# ---------- minors ----------
def test_m2minor_stuck_run_with_one_gap_is_caught_and_retention():
    idx = pd.date_range("2027-01-01", periods=30, freq="h")
    h = pd.Series(np.arange(30, dtype=float) + 1, index=idx)
    h.iloc[10:18] = 99.0
    h = h.drop(idx[13])                                                      # one missing hour inside the run
    out = P.truth_hourly(h)
    assert not (out == 99.0).any() and len(out) == len(h) - 7
    clean = pd.Series(np.arange(30, dtype=float) + 1, index=idx)
    assert len(P.truth_hourly(clean)) == 30


def test_m3minor_matched_hours():
    idx = pd.date_range("2027-01-01", periods=24, freq="h")
    x = pd.Series(np.where(idx.hour < 6, 100.0, 10.0), index=idx)
    oh = pd.Series(1.0, index=idx[6:])                                        # truth misses the night
    od = pd.Series(1.0, index=[pd.Timestamp("2027-01-01")])
    assert P.matched_daily(x, oh, od).iloc[0] == 10.0


def test_parity_verdicts_reproduced():
    r = json.loads((V.EXP / "prospective_2027_parity.json").read_text())
    exp = {"pre": ("non-inferior", "supported"), "post": ("inconclusive", "supported"), "all": ("non-inferior", "supported")}
    for w, (v1, v2) in exp.items():
        dc = r[w]["rules"]["decision"]
        assert (dc["P1_verdict"], dc["D1_verdict"]) == (v1, v2)
        assert dc["interval_verdicts_descriptive"] == {"P1": v1, "D1": v2}
    assert abs(r["pre"]["rules"]["D1"]["est"] - (-0.0125)) < 5e-4
    assert abs(r["post"]["rules"]["D1"]["est"] - (-0.0105)) < 5e-4
