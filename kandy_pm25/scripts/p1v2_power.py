"""p1v2_power.py -- power of the confirmatory tests, from the discovery results (frozen plan 13, 9.1; Amendment 3 F1-F7).

For each test: variance components of the discovery cities (the engine's REML fit), then replicates of the realised
confirmation set (its networks and its cities per network) pushed through the registered engine p1v2_meta.R. Power = share
of replicates with p <= the level the test faces first. The H-M1 rule reads variances only: its effect is fixed at 0.10.

  effects      H1, H2, H4: the discovery estimate, which tends to be too large; H4 also the planned 19 % gain; H-M1 0.10
  one year     Branch B tests on the 2027 year, so its city variance comes from the discovery cities scored on one year
               (`year`, the days YEAR_IN_WINDOW), not from the whole window
  closures     Branch B: once for all cities and once for those whose stations are still open at the end of the data
  second look  networks redrawn from discovery instead of a normal distribution (the H2 gain is skewed)

  python scripts/p1v2_power.py run --scores DIR [--panel DIR]      DIR: rows.parquet, rows_year.parquet, choice.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1v2_meta as pm                                                 # noqa: E402
import p1v2_spec as sp                                                 # noqa: E402
import p1v2_tests as pt                                                # noqa: E402

P1 = Path(__file__).resolve().parents[1] / "data" / "processed" / "p1v2"
SEED = 20261227
H4_PLAN = float(np.log(0.81))
HM1_EFFECT = 0.10
YEAR_IN_WINDOW = ("2025-04-01", "2026-03-31")        # the same months as the 2027 year
ALT = {t: pt.TESTS[t] for t in ("H1", "H2", "H4", "H-M1")}


def quantity(rows, test: str, choice: dict) -> pd.DataFrame:
    """The per-city values a test uses, for the arm and lambdas chosen on discovery."""
    return (rows if isinstance(rows, pt.Rows) else pt.Rows(rows)).value(test, choice)


def check_year(info: dict) -> None:
    """The one-year scores must cover the year they are meant for (written by p1v2_run.py beside the rows)."""
    if tuple(info.get("scored", ())) != YEAR_IN_WINDOW:
        raise SystemExit(f"rows_year.parquet covers {info.get('scored')}, not {YEAR_IN_WINDOW}")


def components(d: pd.DataFrame, n_proc: int = 1) -> dict:
    r = pm.run_engine(pm.make_job("c", d, "two.sided"), n_proc).iloc[0]
    if not np.isfinite(r.est):
        raise RuntimeError(f"no variance components: {r.err}")
    return dict(est=float(r.est), tau_net=float(np.sqrt(r.tau2_net)), tau_city=float(np.sqrt(r.tau2_city)), v=float(d.vboot.mean()),
                networks=int(d.network.nunique()), cities=len(d))


def replicates(sizes, c: dict, effect: float, reps: int, seed: int, test: str, d: pd.DataFrame | None = None) -> pd.DataFrame:
    """Engine jobs. sizes: cities per confirmation network. d given: networks and cities redrawn from it, moved to `effect`."""
    rng = np.random.default_rng([SEED, seed])
    sizes = np.asarray(sizes, int)
    net = np.repeat(np.arange(len(sizes)), sizes)
    n = len(net)
    alt, margin = ALT[test]
    if d is None:
        y = effect + c["tau_net"] * rng.standard_normal((reps, len(sizes)))[:, net] + \
            np.sqrt(c["tau_city"] ** 2 + c["v"]) * rng.standard_normal((reps, n))
    else:
        by = [g.est.to_numpy() for _, g in d.groupby("network")]
        shift = effect - np.mean([b.mean() for b in by])
        y = np.array([np.concatenate([rng.choice(by[i], m) for i, m in zip(rng.integers(len(by), size=len(sizes)), sizes)])
                      for _ in range(reps)]) + shift
    return pd.DataFrame(dict(job=np.repeat([f"r{i:05d}" for i in range(reps)], n), yi=y.ravel(), vi=c["v"],
                             network=np.tile(net, reps).astype(str), city=np.tile(np.arange(n), reps).astype(str), alt=alt, margin=margin))


def power(J: pd.DataFrame, level: float, n_proc: int = 3) -> dict:
    """A replicate without a p-value counts as not rejected and is reported."""
    r = pm.run_engine(J, n_proc)
    p = float((r.p <= level).mean())
    return dict(power=round(p, 4), mc_se=round(float(np.sqrt(p * (1 - p) / len(r))), 4), no_p=int(r.p.isna().sum()), reps=len(r),
                level=level)


def h3_power(sizes_d, sizes_c, c: dict, v_c: float, level: float, reps: int, n_proc: int = 3) -> dict:
    """Success = p <= level and coverage inside the band, with the interval rebuilt from a new discovery set each time."""
    rng = np.random.default_rng([SEED, 3])
    J = replicates(sizes_d, c, c["est"], reps, 33, "H1")
    F = pm.run_engine(J.assign(alt="two.sided"), n_proc).set_index("job")
    net = np.repeat(np.arange(len(sizes_c)), sizes_c)
    ok, cov = 0, []
    for _, r in F.iterrows():
        y = c["est"] + c["tau_net"] * rng.standard_normal(len(sizes_c))[net] + np.sqrt(c["tau_city"] ** 2 + v_c) * rng.standard_normal(len(net))
        lo, hi = pm.h3_pi(r, len(sizes_d), np.full(len(net), v_c))
        t = pm.h3_test(pd.DataFrame(dict(network=net, hit=(y >= lo) & (y <= hi))))
        ok += t["p"] <= level and t["in_band"]
        cov.append(t["coverage"])
    return dict(power=round(ok / reps, 4), coverage=round(float(np.mean(cov)), 3), reps=reps, level=level)


def of_set(conf: pd.DataFrame, comp: dict, rows, year, choice: dict, first: float, unseen: set, reps: int, n_proc: int) -> dict:
    """Power of every test on one confirmation set."""
    s1 = conf.groupby("network").size().to_numpy()
    s3 = conf[conf.k_city >= 3].groupby("network").size().to_numpy()
    never = conf[conf.network.isin(unseen)].groupby("network").size().to_numpy()
    out = {}
    if len(s1) >= 2:
        out["H1"] = {"discovery": power(replicates(s1, comp["H1"], comp["H1"]["est"], reps, 2, "H1"), sp.ALPHA, n_proc)}
    for t, s, effects in (("H2", s1, {"discovery": comp["H2"]["est"]}), ("H4", s3, {"discovery": comp["H4"]["est"], "19 % gain": H4_PLAN})):
        if len(s) < 2:
            continue
        d = quantity(rows, t, choice)
        out[t] = {n: power(replicates(s, comp[t], e, reps, 4, t), first, n_proc) for n, e in effects.items()}
        # Branch B: the spread between redrawn cities must be that of one year, so it is taken from the one-year scores
        z = d if year is None else quantity(year, t, choice)
        out[t]["discovery, networks redrawn"] = power(replicates(s, comp[t], comp[t]["est"], reps, 5, t, z), first, n_proc)
    if len(never) >= 2:
        out["H3"] = {"calibrated": h3_power(quantity(rows, "H1", choice).groupby("network").size().to_numpy(), never,
                                            dict(comp["H1"], v=comp["H1"].get("v_window", comp["H1"]["v"])), comp["H1"]["v"], first, reps, n_proc)}
    return out


def hm1_power(conf: pd.DataFrame, c: dict, reps: int, n_proc: int) -> dict:
    """{multiple of the discovery spread: power at |delta| = 0.10}. The rule reads 1.0; the others show how firm it is."""
    s = conf.groupby("network").size().to_numpy()
    if len(s) < 2:
        return {m: dict(power=0.0, networks=len(s)) for m in (0.7, 1.0, 1.4)}
    return {m: power(replicates(s, dict(c, tau_net=m * c["tau_net"], tau_city=m * c["tau_city"]), HM1_EFFECT, reps, 1, "H-M1"), sp.HM1_POWER_ALPHA, n_proc)
            for m in (0.7, 1.0, 1.4)}


def evaluate(rows: pd.DataFrame, choice: dict, conf: pd.DataFrame, branch: str, year: pd.DataFrame | None = None,
             unseen: set | None = None, reps: int = 1000, n_proc: int = 3) -> dict:
    """conf: city, network, k_city of the confirmation set; Branch B also k_open (p1v2_truth.k_open). unseen: networks no discovery fit
    has seen (H3, family 2).
    Branch B tests on 2027, when some stations have closed (Amendment 11, reading 29): power is given for all cities and for those
    still open at the end of the data, and the H-M1 rule reads the smaller of the two. The other family rules keep the counts at
    the panel freeze, as the plan says."""
    if branch == "B" and year is None:
        raise ValueError("Branch B tests on one year: give the discovery scores of one year")
    if branch == "B" and "k_open" not in conf:
        raise ValueError("Branch B needs k_open, the cities still open at the end of the data")
    unseen = set(conf.network) if unseen is None else set(unseen)
    rows, year = pt.Rows(rows), None if year is None else pt.Rows(year)
    comp = {}
    for t in ALT:
        comp[t] = components(quantity(rows, t, choice))
        if year is not None:
            comp[t]["v_window"], comp[t]["v"] = comp[t]["v"], float(quantity(year, t, choice).vboot.mean())
    sets = {"": conf}
    if branch == "B":
        sets["_after_closures"] = conf[conf.k_open >= 1].assign(k_city=lambda d: d.k_open)
    rule = {n: hm1_power(c, comp["H-M1"], reps, n_proc) for n, c in sets.items()}

    def count(c):
        return dict(cities=len(c), networks=int(c.network.nunique()), p3_networks=int(c[c.k_city >= 3].network.nunique()),
                    unseen_networks=int(c[c.network.isin(unseen)].network.nunique()))
    n = {k: count(c) for k, c in sets.items()}
    fam = sp.confirmatory_family(branch, n[""]["networks"], n[""]["p3_networks"], n[""]["unseen_networks"],
                                 min(r[1.0]["power"] for r in rule.values()), n[""]["unseen_networks"])
    first = fam["holm_levels"][0] if fam["family"] else sp.ALPHA
    out = dict(branch=branch, components=comp, status=fam["status"], family=fam["family"], family2=fam["family2"], holm_levels=fam["holm_levels"])
    for k, c in sets.items():
        out |= {f"counts{k}": n[k], f"hm1_rule{k}": {str(m): v for m, v in rule[k].items()},
                f"power{k}": of_set(c, comp, rows, year, choice, first, unseen, reps, n_proc)}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run"])
    ap.add_argument("--scores", type=Path, required=True)
    ap.add_argument("--panel", type=Path, default=P1 / "panel")
    ap.add_argument("--reps", type=int, default=1000)
    a = ap.parse_args()
    A = json.loads((a.panel / "assignment.json").read_text(encoding="utf-8"))
    M = pd.read_csv(a.panel / "membership.csv")
    M = M[M.primary & (M.k_city >= 1)]
    if A["branch"] == "B" and "k_open" not in M:
        raise SystemExit("membership.csv has no k_open: draw the truth sets again (p1v2_truth.py build)")
    rows = pd.read_parquet(a.scores / "rows.parquet")
    role = M.city.map(A["cities"])
    if not set(rows.city) <= {c for c, r in A["cities"].items() if r == "D"}:
        raise SystemExit("the scores hold a city that is not a discovery city")
    rows = rows[rows.city.isin(M.city)]                                       # the capped cities, as in the confirmation
    y = a.scores / "rows_year.parquet"
    if A["branch"] == "B":
        check_year(json.loads((a.scores / "rows_year.json").read_text(encoding="utf-8")))
    R = evaluate(rows, json.loads((a.scores / "choice.json").read_text(encoding="utf-8")), M if A["branch"] == "B" else M[role == "Cn"],
                 A["branch"], pd.read_parquet(y) if A["branch"] == "B" else None, set(A["cn"]["networks"]), a.reps)
    out = a.scores / "power.json"
    t = out.with_name(out.name + ".tmp")
    t.write_text(json.dumps(R, indent=1), encoding="utf-8", newline="\n")
    os.replace(t, out)
    print(json.dumps(R, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
