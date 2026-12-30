"""The whole run on a made-up panel: discovery -> curve -> power -> close -> registration -> confirmation (both branches), and
planted leaks. The statistics engine is replaced by a plain t-test on network means: p1v2_meta.R has its own tests."""
import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1v2_frame as fm                                                # noqa: E402
import p1v2_free as fr                                                 # noqa: E402
import p1v2_io as pio                                                  # noqa: E402
import p1v2_meta as pm                                                 # noqa: E402
import p1v2_run as pr                                                  # noqa: E402
from test_p1v2_frame import build                                      # noqa: E402

CITIES = {"uc_1": ("N1", 45.0, 7.0, "D"), "uc_2": ("N2", 30.0, 60.0, "D"), "uc_3": ("N3", -20.0, 20.0, "D"), "uc_6": ("N5", 0.0, 110.0, "D"),
          "uc_4": ("N4", 10.0, -70.0, "Cn"), "uc_7": ("N6", 50.0, -100.0, "Cn"), "uc_8": ("N7", -35.0, 145.0, "Cn")}
FAST = dict(procs=1, B=12, n_order=4)


def plain_engine(J, n_proc=1, rscript=""):
    out = []
    for j, d in J.groupby("job", sort=False):
        m = [c for c in d.columns if c.startswith("m_") and d[c].notna().all()]
        y = (d.yi - d.margin).groupby(d.network).mean()
        e, se, df = y.mean(), y.std(ddof=1) / np.sqrt(len(y)), len(y) - 1
        if m:
            e = np.polyfit(d[d.test.iloc[0]], d.yi, 1)[0]
        p = dict(less=stats.t.cdf(e / se, df), greater=stats.t.sf(e / se, df)).get(d["alt"].iloc[0], 2 * stats.t.sf(abs(e / se), df))
        out.append(dict(job=j, est=e, se_reml=se, df_reml=df, tau2_net=float(y.var()), tau2_city=0.0, p=p, p_reml=p, err=""))
    return pd.DataFrame(out)


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    mp.setattr(pm, "run_engine", plain_engine)
    mp.setitem(fr.LGB_PARAMS, "n_estimators", 8)                       # hundreds of fits; their quality is not the point here
    W = build(tmp_path_factory.mktemp("r") / "panel", CITIES, mp)
    c = pr.discovery(W["root"], W["daily"], P=W["P"], n_seeds=1, **FAST)
    yield dict(W, choice=c, out=W["root"] / "discovery", mp=mp)
    mp.undo()


def finish(run, tmp_path, branch="A", family2="gated"):
    """A copy of the run, closed and registered."""
    root = tmp_path / "panel"
    shutil.copytree(run["root"], root)
    (root / "discovery" / "curve.json").write_text("{}")
    fam = ["H2", "H3", "H4"]
    (root / "discovery" / "power.json").write_text(json.dumps(dict(branch=branch, status={h: "family" for h in fam} | {"H1": "gate", "H-M1": "secondary"},
                                                                   family=fam, family2=family2, holm_levels=[0.0167, 0.025, 0.05])))
    c = pr.close(root)
    reg = tmp_path / "REGISTERED.json"
    reg.write_text(json.dumps(dict(osf_id="abcde", code_freeze_hash=c["code"], discovery_hash=pio.sha256(root / "discovery" / "choice.json"))))
    return root, reg


def opener(run):
    return lambda root, **kw: fm.Panel(root, run["static"], run["grids"], **kw)


def test_discovery_never_sees_a_confirmation_city(run):
    R = pd.read_parquet(run["out"] / "rows.parquet")
    d = {c for c, v in CITIES.items() if v[3] == "D"}
    assert set(R.city) == d == set(run["choice"]["discovery_cities"])
    for n in ("rows_robust.parquet", "rows_year.parquet"):
        assert set(pd.read_parquet(run["out"] / n).city) == d
    F = pd.read_parquet(run["out"] / "free.parquet")
    assert set(F.city) == set(CITIES) and np.isfinite(F.drop(columns=["city", "date"]).to_numpy()).all()       # inputs exist without a label


def test_choice_covers_every_target_network(run):
    c = run["choice"]
    assert c["fstar"] in ("F0", "F1", "F1log", "F1lin") and c["arm"] in ("M", "X") and set(c["lambda"][1]) == {v[0] for v in CITIES.values()}
    assert set(c["arms"]) == set(fr.VARIANTS) - {"F1acag", "F1plus"}                                           # no such inputs in this panel
    assert c["h3"]["networks"] == 4 and len(c["moderators"]) <= 2


def test_robustness_and_factor_tables(run):
    r = pd.read_csv(run["out"] / "robustness.csv").set_index("job")
    assert {"main", "against log 0.5", "trim", "rh", "complete_truth", "complete_input", "eqw", "valid70", "no_second_copy", "no_preliminary", "no_t640", "thetaV", "H-M1 without confounders",
            "against F1r100", "against F1std"} | {"against F0"} - {"against " + run["choice"]["fstar"]} <= set(r.index)
    assert np.isclose(r.est["against log 0.5"], r.est["main"] - np.log(0.5))
    a, b = (pd.read_parquet(run["out"] / n) for n in ("rows.parquet", "rows_robust.parquet"))
    key = ["city", "quantity", "arm", "lam", "k", "ref"]
    for v, hit in (("no_t640", "uc_1"), ("no_preliminary", "uc_2")):           # only the city with marked days has another truth, hence other scores
        m = a[a.ref == run["choice"]["fstar"]].merge(b[b.variant == v], on=key).query("quantity == 'sigT_share'")
        moved = set(m.city[~np.isclose(m.est_x, m.est_y)])
        assert hit in set(m.city) and hit in moved
    X = pd.read_parquet(run["out"] / "city_factors.parquet")
    assert set(X.index) == set(CITIES) and set(X) == set(pr.pt.G2) | set(pr.pt.G2_H4) and X.notna().all().all() and (X.dissimilarity > 0).all()


def test_one_year_scores_use_that_year(run):
    i = json.loads((run["out"] / "rows_year.json").read_text())
    pr.pw.check_year(i)
    a, b = (pd.read_parquet(run["out"] / n).query("quantity == 'theta' and arm == 'M' and k == 1 and ref == @run['choice']['fstar']").set_index("city").est
            for n in ("rows.parquet", "rows_year.parquet"))
    assert (a != b).all()


def test_a_stopped_run_continues_with_the_same_models(run, monkeypatch):
    F, m = run["F"], fm.meta(run["P"])
    monkeypatch.setattr(fr, "free_estimates", lambda *a, **k: pytest.fail("fitted again"))
    a, _ = pr.free_all(F, m, sorted(CITIES), run["choice"]["arms"], run["out"], 1, 1)
    pd.testing.assert_frame_equal(a, pd.read_parquet(run["out"] / "free.parquet"))
    with pytest.raises(SystemExit, match="done once"):
        pr.discovery(run["root"], run["daily"], P=run["P"])


def test_a_label_of_a_confirmation_city_stops_discovery(run, tmp_path, monkeypatch):
    bad = run["F"].copy()
    bad.loc[bad.city == "uc_4", "label"] = 5.0
    monkeypatch.setattr(fm, "frame", lambda *a, **k: bad)
    root = tmp_path / "panel"
    shutil.copytree(run["root"], root, ignore=shutil.ignore_patterns("discovery"))
    with pytest.raises(fr.LeakError, match="outside discovery"):
        pr.discovery(root, run["daily"], P=run["P"])


def test_curve_step(run, monkeypatch, tmp_path):
    import p1v2_curve as pc
    root = tmp_path / "panel"
    shutil.copytree(run["root"], root)
    seen = []

    class Fake:
        def stan_variable(self, p):
            return np.full(100, 0.3)
    monkeypatch.setattr(pc, "fit_or_flag", lambda D, **k: (seen.append((D["K"], D["form"])) or Fake(), None))
    monkeypatch.setattr(pc, "compare", lambda c, X=None, **k: dict(choice="exponential", fits=None, elpd={}))
    r = pr.curve_step(root, P=run["P"])
    assert r["form"] == "exponential" and all(f == 1 for _, f in seen) and r["P3"]["networks"] >= 1 and (root / "discovery" / "curve.json").exists()


def test_confirmation_needs_the_registration_and_runs_once(run, tmp_path, monkeypatch):
    monkeypatch.setattr(pr, "check_code", lambda c: None)
    root, reg = finish(run, tmp_path)
    kw = dict(daily=run["daily"], opener=opener(run), **FAST)
    with pytest.raises(pio.SealedError):
        pr.confirm(root, registered=tmp_path / "none.json", **kw)
    f = root / "discovery" / "free.parquet"
    old = f.read_bytes()
    f.write_bytes(old + b"x")
    with pytest.raises(SystemExit, match="changed since"):
        pr.confirm(root, registered=reg, **kw)
    f.write_bytes(old)
    r = pr.confirm(root, registered=reg, **kw)
    assert set(pd.read_parquet(root / "confirmation" / "rows.parquet").city) == {"uc_4", "uc_7", "uc_8"}
    assert set(r["p"]) == {"H1", "H2", "H4", "H-M1", "H3"} and r["H3"]["cities"] == 3 and set(r["decision"]["rejected"]) == {"H1", "H2", "H3", "H4"}
    assert "H5" in r["family2_p"] and all(v["used"] == v["expected"] for k, v in r["cities"].items() if k != "H4"), r["cities"]
    with pytest.raises(SystemExit, match="scored once"):
        pr.confirm(root, registered=reg, **kw)


DAYS = pr.year_days("2027-04-01", "2028-03-31")


def year_folder(run, root, y, feeds="provisional", quiet=()):
    """The data window's first 396 days, moved to 2027. quiet: cities whose stations stop after 100 days."""
    (y / "daily").mkdir(parents=True)
    (y / "sealed").mkdir()
    shutil.copy(root / "assignment.json", y / "assignment.json")
    n, sha, shift = len(DAYS), {}, DAYS[0] - fm.DATES[0]
    for c, v in CITIES.items():
        g = pd.read_parquet(root / ("daily" if v[3] == "D" else "sealed") / pio.file_name(c))
        g = g[g.date < fm.DATES[n]].assign(date=lambda d: d.date + shift)
        if c in quiet:
            g = g[g.date < DAYS[100]]
        p = y / ("daily" if v[3] == "D" else "sealed") / pio.file_name(c)
        g.to_parquet(p)
        sha[f"daily/{p.name}"] = pio.sha256(p)
    pd.DataFrame(dict(cycle=["50R1", "51R1"], start=["2026-05-12", "2027-10-01"])).to_csv(y / "cams_cycles.csv", index=False)
    sha["cams_cycles.csv"] = pio.sha256(y / "cams_cycles.csv")
    (y / "manifest.json").write_text(json.dumps(dict(sha256=sha, feeds=feeds)))
    D = run["daily"]
    D = D[D.date < fm.DATES[n]].assign(date=lambda d: d.date + shift, cams_cycle=1).reset_index(drop=True)
    return dict(year_panel=y, year_daily=D, year_harmonised=D.assign(cams_pm25=D.cams_pm25 * 0.5))


def test_the_2027_year_uses_saved_models_and_frozen_cuts(run, tmp_path, monkeypatch):
    monkeypatch.setattr(pr, "check_code", lambda c: None)
    root, reg = finish(run, tmp_path, "B", "dropped")
    Y = year_folder(run, root, tmp_path / "year", quiet=("uc_6",))
    D = Y["year_daily"]
    hole = DAYS[200]                                                                         # one day without its weather in one city
    D.loc[(D.city == "uc_1") & (D.date == hole), "era5_t2m"] = np.nan
    kw = dict(daily=run["daily"], registered=reg, opener=opener(run), days=DAYS, **FAST)
    with pytest.raises(pio.SealedError, match="closed until"):
        pr.confirm(root, today=dt.date(2027, 5, 1), **Y, **kw)
    kw["today"] = dt.date(2028, 8, 1)
    with pytest.raises(ValueError, match="held at 49R1"):
        pr.confirm(root, **(Y | dict(year_daily=D.assign(cams_cycle=2))), **kw)
    with pytest.raises(SystemExit, match="provisional feeds first"):
        pr.confirm(root, part="rescore", **Y, **kw)
    monkeypatch.setattr(fr, "fit", lambda *a, **k: pytest.fail("something was fitted on 2027"))
    used, orig = [], fm.ventilation
    monkeypatch.setattr(fm, "ventilation", lambda F, s, c=None, r=False: used.append(c) or orig(F, s, c, r))
    r = pr.confirm(root, **Y, **kw)
    rows = pd.read_parquet(root / "confirmation" / "rows.parquet")
    assert set(rows.city) == set(CITIES) - {"uc_6"} and r["cities_left_out"] == ["uc_6"] and all(c is not None for c in used)
    assert r["H3"]["cities"] == 3 and r["family2_p"] is None and r["decision"] is not None       # H3 only on networks discovery never saw
    assert r["days_without_an_input"] == {"uc_1": 1}
    S = {s["info"]["city"]: s["info"]["partitions"][0]["valid_days"] for s in pd.read_pickle(root / "confirmation" / "scores.pkl")}
    assert max(S.values()) <= 366
    rob = pd.read_csv(root / "confirmation" / "robustness.csv").set_index("job")
    assert {"cycle_50R1", "cycle_51R1", "cams_harmonised", "thetaV", "no_t640"} <= set(rob.index)
    assert abs(rob.est["cams_harmonised"] - rob.est["main"]) > 1e-6
    # the validated round: its own folder, the first scores stay
    first = (root / "confirmation" / "result.json").read_bytes()
    with pytest.raises(SystemExit, match="not scored on the provisional"):
        pr.confirm(root, part="rescore", **Y, **kw)
    V = year_folder(run, root, tmp_path / "valid", "validated")
    v = pr.confirm(root, part="rescore", **V, **kw)
    assert v["decision"] is None and (root / "confirmation" / "result.json").read_bytes() == first and (root / "rescored" / "result.json").exists()


def test_the_held_out_cities_are_a_secondary_check_in_branch_b(run, tmp_path, monkeypatch):
    monkeypatch.setattr(pr, "check_code", lambda c: None)
    root, reg = finish(run, tmp_path, "B", "dropped")
    r = pr.confirm(root, part="secondary", daily=run["daily"], registered=reg, opener=opener(run), **FAST)
    assert set(pd.read_parquet(root / "secondary" / "rows.parquet").city) == {"uc_4", "uc_7", "uc_8"} and r["decision"] is None
    j = json.loads((root / "secondary" / "result.json").read_text())
    assert j["scored_on"] == "window" and j["part"] == "secondary" and not (root / "confirmation").exists()


def test_the_2027_year_is_a_replication_in_branch_a(run, tmp_path, monkeypatch):
    monkeypatch.setattr(pr, "check_code", lambda c: None)
    root, reg = finish(run, tmp_path, "A")
    Y = year_folder(run, root, tmp_path / "year")
    monkeypatch.setattr(pio, "frozen_on", lambda: dt.date(2027, 3, 1))                           # the days come from the freeze date
    r = pr.confirm(root, part="secondary", daily=run["daily"], registered=reg, opener=opener(run), today=dt.date(2028, 8, 1), **Y, **FAST)
    assert set(pd.read_parquet(root / "secondary" / "rows.parquet").city) == {"uc_4", "uc_7", "uc_8"} and r["decision"] is None
    assert json.loads((root / "secondary" / "result.json").read_text())["scored_on"] == "year"


def test_the_list_of_cams_cycles_must_cover_the_year():
    t = lambda *r: pd.DataFrame(r, columns=["cycle", "start"])                                 # noqa: E731
    v = pr.cycle_views(t(("50R1", "2026-05-12"), ("51R1", "2027-10-01"), ("52R1", "2029-01-01")), DAYS)
    assert set(v) == {"cycle_50R1", "cycle_51R1"} and (v["cycle_50R1"] ^ v["cycle_51R1"]).all() and v["cycle_51R1"].sum() == (DAYS >= "2027-10-01").sum()
    for bad in (t(("51R1", "2027-10-01")), t(("51R1", "2027-10-01"), ("50R1", "2026-05-12"))):
        with pytest.raises(ValueError):
            pr.cycle_views(bad, DAYS)


def test_code_check_and_close(run, tmp_path):
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=Path(__file__).parent, capture_output=True, text=True).stdout.strip()
    with pytest.raises(SystemExit, match="differs"):
        pr.check_code("0" * 40)
    root, _ = finish(run, tmp_path)
    c = json.loads((root / "discovery" / "choice.json").read_text())
    assert c["closed"] and c["code"] == head and set(c["files"]) == set(pr.CHOICE_FILES)
    with pytest.raises(SystemExit, match="already closed"):
        pr.close(root)


def test_eea_countries_can_be_grouped_by_region():
    d = pd.DataFrame(dict(city=["a", "b", "c", "d"], network=["EEA|DE", "EEA|FR", "EEA|PL", "AQS|US"], est=1.0))
    assert pr.regional(d, pd.Series(dict(a="DE", b="FR", c="PL", d="US"))).network.tolist() == ["EEA Western Europe"] * 2 + ["EEA Eastern Europe", "AQS|US"]
