"""Power of the confirmatory tests (plan 13, 9.1): exact answers, the H-M1 rule and the refusals. Made-up values only."""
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
import p1v2_meta as pm                                                 # noqa: E402
import p1v2_power as pw                                                # noqa: E402
import p1v2_spec as sp                                                 # noqa: E402


def _has_engine():
    if shutil.which("Rscript") is None:
        return False
    return subprocess.run(["Rscript", "-e", "quit(status = !all(sapply(c('metafor','clubSandwich'), requireNamespace, quietly = TRUE)))"],
                          capture_output=True).returncode == 0


needs_r = pytest.mark.skipif(not _has_engine(), reason="R with metafor and clubSandwich")
HM1 = dict(tau_net=0.10, tau_city=0.15, v=0.13 ** 2, est=-0.05)         # the plan's old H-M1 table
CHOICE = dict(fstar="F1", arm="X", **{"lambda": {"1": 0.8, "3": 0.9}})


def exact(c, m, n, effect, alpha):
    """Two-sided power of M balanced networks of n cities: a t test on M network means."""
    se = np.sqrt((c["tau_net"] ** 2 + (c["tau_city"] ** 2 + c["v"]) / n) / m)
    q = stats.t.ppf(1 - alpha / 2, m - 1)
    return stats.nct.sf(q, m - 1, effect / se) + stats.nct.cdf(-q, m - 1, effect / se)


def scores(nets=14, per=4, seed=0, hm1_sd=0.05, v=0.004, tau=0.3):
    """Rows as score_city writes them, for every quantity the four tests read."""
    r = np.random.default_rng(seed)
    out = []
    for n in range(nets):
        u = r.normal(0, 1)
        for c in range(per):
            e = r.normal(0, 1)
            for q, arm, lam, k, ref, m, sd in (("theta", "X", 0.8, 1, "F1", -0.7, tau), ("h2", "X", 0.8, 1, "", -0.2, 0.05),
                                               ("h4x:0.90", "X", 0.8, 3, "F1", -0.4, 0.1), ("hm1:via", "X", 0.8, 1, "F1", 0.02, hm1_sd)):
                out.append(dict(city=f"c{n}_{c}", network=f"n{n}", quantity=q, arm=arm, lam=lam, k=k, ref=ref, est=m + sd * (u + e), vboot=v, vpart=0.0))
    return pd.DataFrame(out)


def conf(rows, k=3):
    return rows[["city", "network"]].drop_duplicates().assign(k_city=k, k_open=k)


def test_exact_formula_reproduces_the_plans_table():
    got = [round(exact(HM1, m, 3, 0.10, 0.0125), 2) for m in (8, 10, 12, 15, 20, 30)]
    np.testing.assert_allclose(got, [0.16, 0.22, 0.29, 0.41, 0.58, 0.82], atol=0.015)


def test_replicates_have_the_asked_variances():
    J = pw.replicates([3] * 20, HM1, 0.1, 2000, 1, "H-M1")
    J["job_net"] = J.job + J.network
    g = J.groupby("job_net").yi
    assert abs(J.yi.mean() - 0.1) < 0.005
    assert abs(g.mean().std() - np.sqrt(0.01 + (0.0225 + 0.0169) / 3)) < 0.004
    assert abs(np.sqrt(g.var().mean()) - np.sqrt(0.0225 + 0.0169)) < 0.004
    assert (J.vi == HM1["v"]).all() and (J.margin == 0).all() and set(J.alt) == {"two.sided"}


def test_redrawn_networks_keep_whole_networks_together():
    d = pd.DataFrame(dict(network=["a"] * 3 + ["b"] * 3, est=[1.0] * 3 + [3.0] * 3))
    J = pw.replicates([2] * 5, HM1, -0.2, 400, 1, "H2", d)
    assert (J.groupby(["job", "network"]).yi.nunique() == 1).all()
    assert abs(J.yi.mean() + 0.2) < 0.1 and np.allclose(J.margin, pm.H2_MARGIN)


def test_the_right_rows_are_read():
    r = scores()
    assert np.isclose(pw.quantity(r, "H4", CHOICE).est.mean(), r[r.quantity == "h4x:0.90"].est.mean())
    assert len(pw.quantity(r, "H-M1", CHOICE)) == 56
    with pytest.raises(ValueError, match="two values"):
        pw.quantity(pd.concat([r, r]), "H1", CHOICE)


def test_branch_b_needs_one_year_scores():
    r = scores()
    with pytest.raises(ValueError, match="one year"):
        pw.evaluate(r, CHOICE, conf(r), "B")


def test_run_refuses_scores_of_a_sealed_city(tmp_path, monkeypatch):
    r = scores(2, 2)
    r.to_parquet(tmp_path / "rows.parquet")
    conf(r).assign(primary=True).to_csv(tmp_path / "membership.csv", index=False)
    (tmp_path / "assignment.json").write_text(json.dumps(dict(branch="A", cities={c: "D" if c != "c0_0" else "Cn" for c in r.city.unique()})))
    monkeypatch.setattr(sys, "argv", ["x", "run", "--scores", str(tmp_path), "--panel", str(tmp_path)])
    with pytest.raises(SystemExit, match="not a discovery city"):
        pw.main()


@needs_r
@pytest.mark.parametrize("m,effect", [(20, 0.10), (20, 0.0)])
def test_engine_power_matches_the_exact_answer(m, effect):
    r = pw.power(pw.replicates([3] * m, HM1, effect, 300, 7, "H-M1"), 0.0125, 2)
    want = exact(HM1, m, 3, effect, 0.0125)
    assert r["no_p"] == 0 and abs(r["power"] - want) < 3.5 * np.sqrt(max(want * (1 - want), 0.01) / 300), (r, want)


@needs_r
@pytest.mark.parametrize("sd,v,status", [(0.02, 0.002, "family"), (0.35, 0.05, "secondary")])
def test_hm1_rule_reads_the_spread_not_the_effect(sd, v, status):
    a, y = scores(20, 3, hm1_sd=sd, v=v), scores(20, 3, hm1_sd=sd, v=v)
    r = pw.evaluate(a, CHOICE, conf(a), "B", y, unseen=set(), reps=16, n_proc=2)
    assert r["status"]["H-M1"] == status and ("H-M1" in r["family"]) == (status == "family")
    assert r["status"]["H3"] == "secondary" and "H3" not in r["power"] and r["status"]["H2"] == "family"
    assert r["holm_levels"] == sp.holm_levels(len(r["family"]))
    assert r["power"]["H1"]["discovery"]["power"] == 1.0


@needs_r
def test_closed_cities_lower_the_power_and_the_smaller_number_decides(monkeypatch):
    def quick(J, level, n_proc=3):                                       # the decision, not the engine: the closed formula on the job's own set
        one = J[J.job == J.job.iloc[0]]
        m, n = one.network.nunique(), one.city.nunique() / one.network.nunique()
        d = J.groupby(["job", "network"]).yi
        c = dict(tau_net=0.0, tau_city=np.sqrt(d.mean().var() * n), v=0.0)
        return dict(power=float(exact(c, m, n, J.yi.mean(), level)), reps=J.job.nunique())
    monkeypatch.setattr(pw, "power", quick)
    a, y = scores(20, 3, hm1_sd=0.08, v=0.004), scores(20, 3, hm1_sd=0.08, v=0.004)
    C = conf(a)
    same = pw.evaluate(a, CHOICE, C, "B", y, unseen=set(), reps=400, n_proc=2)
    assert same["power"] == same["power_after_closures"] and same["hm1_rule"] == same["hm1_rule_after_closures"]
    net = C.network.str[1:].astype(int)
    C.loc[net >= 5, "k_open"] = 0                                        # 15 networks closed
    C.loc[net == 4, "k_open"] = 1                                        # this one can no longer have three inputs
    r = pw.evaluate(a, CHOICE, C, "B", y, unseen=set(), reps=400, n_proc=2)
    assert r["counts"] == dict(cities=60, networks=20, p3_networks=20, unseen_networks=0)
    assert r["counts_after_closures"] == dict(cities=15, networks=5, p3_networks=4, unseen_networks=0)
    big, small = r["hm1_rule"]["1.0"]["power"], r["hm1_rule_after_closures"]["1.0"]["power"]
    assert small < sp.HM1_MIN_POWER <= big
    assert same["status"]["H-M1"] == "family" and r["status"]["H-M1"] == "secondary"
    assert {k: v for k, v in r["status"].items() if k != "H-M1"} == {k: v for k, v in same["status"].items() if k != "H-M1"}   # only this rule reads it
    assert r["hm1_rule"] == same["hm1_rule"]
    C["k_open"] = 0
    none = pw.evaluate(a, CHOICE, C, "B", y, unseen=set(), reps=400, n_proc=2)
    assert none["power_after_closures"] == {} and none["status"]["H-M1"] == "secondary"


def test_branch_b_needs_the_open_cities():
    r = scores()
    with pytest.raises(ValueError, match="k_open"):
        pw.evaluate(r, CHOICE, conf(r).drop(columns="k_open"), "B", r)


@needs_r
def test_h3_coverage_is_near_nominal():
    c = dict(est=-0.7, tau_net=0.4, tau_city=0.3, v=0.01)
    r = pw.h3_power([3] * 20, [3] * 20, c, 0.01, 0.0167, 60, 2)
    assert 0.72 < r["coverage"] < 0.88 and 0 <= r["power"] <= 1
