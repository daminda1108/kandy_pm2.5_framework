"""From city scores to decisions (p1v2_tests.py). Made-up numbers only."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1v2_arms as pa                                                 # noqa: E402
import p1v2_meta as pm                                                 # noqa: E402
import p1v2_spec as sp                                                 # noqa: E402
import p1v2_tests as pt                                                # noqa: E402

CITY = [(f"c{i}", f"N{i // 2}") for i in range(12)]                    # 6 networks of 2 cities


def rows(best=0.6, gain=-0.3):
    """theta_X has its minimum at lambda = best; h2, h4x, h5 and hm1 carry values that name themselves."""
    r = np.random.default_rng(0)
    out = []
    for i, (c, n) in enumerate(CITY):
        e = 0.02 * r.standard_normal()
        for f in ("F0", "F1", "F1log", "F1lin"):
            out.append((c, n, "mse_F", "F", np.nan, 0, f, dict(F0=5.0, F1=4.0, F1log=4.1, F1lin=4.2)[f] + e))
        for k in (1, 3):
            out.append((c, n, "theta", "M", np.nan, k, "F1", -0.5 - 0.1 * k + e))
            for lam in pa.LAMBDA_GRID:
                out.append((c, n, "theta", "X", lam, k, "F1", -0.5 - 0.1 * k + gain + (lam - best) ** 2 + e))
        for lam in pa.LAMBDA_GRID:
            out += [(c, n, "h2", "X", lam, 1, "", gain + (lam - best) ** 2 + e), (c, n, "hm1:via", "X", lam, 1, "F1", 0.05 + e), (c, n, "h5", "X", lam, 1, "F1", 0.01 + e)]
            out += [(c, n, f"h4x:{l3:.2f}", "X", lam, 3, "F1", -10 * lam - l3 + e) for l3 in pa.LAMBDA_GRID]
        out += [(c, n, "hm1:via", "M", np.nan, 1, "F1", 0.2 + e), (c, n, "h5", "M", np.nan, 1, "F1", 0.3 + e), (c, n, "h4", "M", np.nan, 3, "F1", -0.2 + e)]
    return pd.DataFrame(out, columns=["city", "network", "quantity", "arm", "lam", "k", "ref", "est"]).assign(vboot=0.01)


R = pt.Rows(rows())
D = [c for c, n in CITY if n in ("N0", "N1", "N2", "N3")]


def zone(n):
    return [c for c, m in CITY if m != n and c in D]


def test_discovery_choices():
    assert pt.choose_fstar(R, D).choice in ("F1", "F1log", "F1lin")
    c = pt.discovery(R, "F1", D, zone)
    assert c["arm"] == "X" and set(c["lambda"][1]) == {f"N{i}" for i in range(6)} and set(c["lambda"][1].values()) == {0.6}
    assert pt.discovery(pt.Rows(rows(gain=0.4)), "F1", D, zone)["arm"] == "M"


def test_a_network_without_k3_neighbours_takes_the_k1_weight():
    r = rows()
    r = r[(r.k != 3) | (r.city == "c0") | ~r.city.isin(D)]                                           # c0 (N0) is the only discovery city with 3 inputs
    c = pt.discovery(pt.Rows(r), "F1", D, zone)
    assert c["lambda_borrowed"] == {3: ["N0"]} and c["lambda"][3]["N0"] == c["lambda"][1]["N0"]
    assert pt.discovery(R, "F1", D, zone)["lambda_borrowed"] == {}


def test_a_zone_with_the_targets_own_city_stops():
    with pytest.raises(pm.LeakError):
        pt.discovery(R, "F1", D, lambda n: D)


@pytest.mark.parametrize("arm,h4", [("M", -0.2), ("X", None)])
def test_values_follow_the_chosen_arm_and_lambda(arm, h4):
    """Code review H5: the wrong lambda or arm was read for H-M1 and H4."""
    lam = {1: {f"N{i}": 0.5 if i < 3 else 0.8 for i in range(6)}, 3: {f"N{i}": 0.2 if i < 3 else 0.6 for i in range(6)}}
    lam = {k: {n: float(pa.LAMBDA_GRID[np.argmin(abs(pa.LAMBDA_GRID - v))]) for n, v in d.items()} for k, d in lam.items()}
    c = {"fstar": "F1", "arm": arm, "lambda": {str(k): v for k, v in lam.items()}}
    d = R.value("H4", c).set_index("city")
    want = pd.Series({ci: h4 if arm == "M" else -10 * lam[1][n] - lam[3][n] for ci, n in CITY})
    assert (abs(d.est - want) < 0.1).all() and len(d) == 12
    assert abs(R.value("H-M1", c).est.mean() - (0.2 if arm == "M" else 0.05)) < 0.03
    h2 = R.value("H2", c).set_index("city").est                                                      # H2 is about X whatever the arm
    assert (abs(h2 - pd.Series({ci: -0.3 + (lam[1][n] - 0.6) ** 2 for ci, n in CITY})) < 0.1).all()


def test_sides_and_margins():
    assert pt.TESTS == {"H1": ("less", 0.0), "H2": ("less", np.log(0.95)), "H4": ("less", np.log(0.9)), "H-M1": ("two.sided", 0.0), "H5": ("two.sided", 0.0)}


def test_jobs_report_who_left():
    r = rows()
    r = r[~((r.city == "c3") & (r.quantity == "hm1:via"))]
    conf = pd.DataFrame(CITY, columns=["city", "network"]).assign(k_city=[1, 3] * 6)
    c = {"fstar": "F1", "arm": "M", "lambda": {1: 1.0, 3: 1.0}}
    J, left = pt.jobs(pt.Rows(r), c, conf)
    assert J.groupby("job").size().to_dict() == {"H1": 12, "H2": 12, "H4": 6, "H-M1": 11}
    assert left["H-M1"]["without_value"] == ["c3"] and left["H4"]["expected"] == 6
    assert np.allclose(J.vi, 0.01)


def test_decide_keeps_the_family_that_was_fixed():
    fam = sp.confirmatory_family("B", 25, 25, 25, 0.4, 10)
    assert fam["family"] == ["H2", "H3", "H4"]
    r = pt.decide({"H1": 0.001, "H2": 0.001, "H3": 0.001, "H4": np.nan}, fam, True, {"H5": 0.01, "x": 0.5})
    assert r["rejected"] == {"H1": True, "H2": True, "H3": True, "H4": False} and r["no_p"] == ["H4"] and r["family2"] == {"H5": True, "x": False}
    assert not pt.decide({"H1": 0.001, "H2": 0.001, "H3": 0.001, "H4": 0.9}, fam, False)["rejected"]["H3"]                 # outside the band
    assert not any(pt.decide({"H1": 0.2, "H2": 0.0, "H3": 0.0, "H4": 0.0}, fam, True, {"H5": 0.0})["family2"].values())     # gate closed
    with pytest.raises(KeyError):
        pt.decide({"H1": 0.001, "H2": 0.001, "H3": 0.001}, fam, True)
    with pytest.raises(ValueError, match="dropped"):
        pt.decide({"H1": 0.001, "H2": 0.1, "H3": 0.1, "H4": 0.1}, sp.confirmatory_family("B", 25, 25, 25, 0.4, 3), True, {"H5": 0.01})


def test_h5_needs_all_its_truths():
    assert pt.h5_p(0.01, 0.03, 0.02) == 0.03 and pt.h5_p(0.01, 0.03, None) == 0.03
    assert pt.h5_p(0.01, None, 0.01) == 1.0 and pt.h5_p(0.01, np.nan, None) == 1.0 and pt.h5_p(0.01, 0.01, np.nan) == 1.0


def test_mundlak_split_adds_up():
    d = R.value("H1", {"fstar": "F1", "arm": "M", "lambda": {1: 1.0, 3: 1.0}})
    x = pd.Series(np.arange(12.0) ** 1.5, [c for c, _ in CITY])
    z = pt.mundlak(d, x)
    s = (d.city.map(x) - x.mean()) / x.std()
    assert np.allclose(z.m_between + z.m_within, s) and np.allclose(z.groupby("network").m_within.sum(), 0)
    by_net = pd.Series({c: float(int(n[1])) for c, n in CITY})
    assert "m_within" not in pt.mundlak(d, by_net)                                                   # constant inside networks: no such column


def test_moderators_need_the_stated_sign(monkeypatch):
    est = dict(closure=-0.3, relief_p95_p5=0.9, uc_log_pop=-0.4, burning_share=-0.1)
    se = dict(closure=0.15, relief_p95_p5=0.4, uc_log_pop=0.8, burning_share=0.05)

    def engine(J, n=1):
        assert (J["alt"] == "fit").all()                                                             # nothing here needs the bootstrap
        c = J.job.iloc[0].split("|")[1]
        return pd.DataFrame([dict(job=J.job.iloc[0], est=est[c], se_reml=se[c], df_reml=20, p_reml=np.nan)])
    monkeypatch.setattr(pm, "run_engine", engine)
    X = pd.DataFrame(np.random.default_rng(0).normal(size=(12, 4)), [c for c, _ in CITY], ["closure", "relief_p95_p5", "uc_log_pop", "burning_share"])
    pick, res = pt.moderators(R, {"fstar": "F1", "arm": "M", "lambda": {1: 1.0, 3: 1.0}}, X, None)
    assert pick == ["H1|closure", "H1|burning_share"] and len(res) == 4                              # wrong sign and p_sign < 0.9 are out


def test_engine_results_from_elsewhere_must_be_for_these_jobs(tmp_path):
    """The gate's engine step may run on Kaggle; its results count only for exactly the jobs that were sent."""
    import p1v2_synth as sy
    J = pd.DataFrame(dict(job=["a", "a", "b"], yi=[0.1, 1 / 3, 0.2], vi=0.01, network=["n1", "n2", "n1"], city=["c1", "c2", "c1"], alt="less",
                          margin=0.0))
    J.to_csv(tmp_path / "in0.csv.gz", index=False)
    pd.DataFrame(dict(job=["a", "b"], p=[0.1, 0.2])).to_csv(tmp_path / "engine_0.csv.gz", index=False)
    assert sy.outside_engine(tmp_path, J.iloc[::-1]).p.tolist() == [0.1, 0.2]
    with pytest.raises(SystemExit):
        sy.outside_engine(tmp_path, J.assign(yi=J.yi + 1e-6))
    pd.DataFrame(dict(job=["a"], p=[0.1])).to_csv(tmp_path / "engine_0.csv.gz", index=False)
    with pytest.raises(SystemExit):
        sy.outside_engine(tmp_path, J)
