"""Paper 1 v2 plumbing check (frozen plan 12.4): the real run, start to end, on a made-up panel.

Until 2026-12-28 this file had its own copy of the chain and left out the join of the input tables. Now it calls the same
functions as the real run: panel files -> p1v2_frame (join) -> p1v2_run discovery -> p1v2_power -> close -> registration file
-> confirm, with the real test engine (R). Only the panel, the input tables and the registration are made up.

Each replicate runs in a temporary folder. Replicate 0 runs twice: every score, choice and decision must come out the same.
The registered code hash is not compared here, because the check also runs before a commit; tests/test_p1v2_run.py covers that.
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "tests")]
import p1v2_arms as pa                                                 # noqa: E402
import p1v2_frame as fm                                                # noqa: E402
import p1v2_io as pio                                                  # noqa: E402
import p1v2_power as pw                                                # noqa: E402
import p1v2_run as pr                                                  # noqa: E402

# 8 discovery and 16 confirmation networks: with fewer, the engine falls back to its bootstrap (over an hour per slope)
PLACE = dict(IT=(45, 7), IR=(30, 60), BW=(-20, 20), ID=(0, 110), VE=(10, -70), CA=(50, -100), AU=(-35, 145), FI=(60, 30),
             TH=(20, 100), BR=(-5, -45), ES=(40, -5), JP=(35, 135), AR=(-30, -60), BF=(15, 0), MX=(20, -100), US=(38, -90),
             EG=(27, 30), KE=(0, 37), KZ=(48, 70), MN=(47, 105), PH=(15, 121), PE=(-10, -75), NZ=(-43, 172), PL=(52, 20))


def towns() -> dict:
    """24 networks, 30 cities; every third network is discovery. Second cities lie 100 km off, inside the 300 km zone."""
    C = {}
    for i, (a, b) in enumerate(PLACE.values()):
        for j in range(1 + (i % 4 == 0)):
            C[f"uc_{10 * i + j + 1}"] = (f"N{i}", a + 0.9 * j, b, "D" if i % 3 == 0 else "Cn")
    return C


def digest(d: pd.DataFrame, by: list) -> str:
    d = d.sort_values(by, ignore_index=True).round(10)
    return pa._hash(pd.util.hash_pandas_object(d, index=False).to_numpy())


def one(seed: int, procs: int, n_seeds: int, reps: int, curve: bool = False) -> dict:
    import test_p1v2_frame as tf
    t0, C = time.time(), towns()
    mp = pytest.MonkeyPatch()
    rng = np.random.default_rng
    try:
        mp.setattr(tf, "ISO", {c: list(PLACE)[int(v[0][1:])] for c, v in C.items()})
        mp.setattr(tf.np.random, "default_rng", lambda s=None: rng([seed, s]) if isinstance(s, int) else rng(s))
        with tempfile.TemporaryDirectory(prefix="p1v2_plumb_") as tmp:
            root = Path(tmp) / "panel"
            W = tf.build(root, C, mp)
            mp.setattr(tf.np.random, "default_rng", rng)
            ch = pr.discovery(root, W["daily"], P=W["P"], procs=procs, n_seeds=n_seeds, B=50, n_order=20)
            D = root / "discovery"
            M = pd.read_csv(root / "membership.csv")
            conf = M[M.primary & M.city.map({c: v[3] for c, v in C.items()}).eq("Cn")]
            rows = pd.read_parquet(D / "rows.parquet")
            power = pw.evaluate(rows, json.loads((D / "choice.json").read_text()), conf, "A", None, set(conf.network), reps)
            (D / "power.json").write_text(json.dumps(power, default=lambda v: v.item()))
            form = pr.curve_step(root, P=W["P"])["form"] if curve else None
            if not curve:
                (D / "curve.json").write_text("{}")
            c = pr.close(root)
            reg = Path(tmp) / "REGISTERED.json"
            reg.write_text(json.dumps(dict(osf_id="abcde", code_freeze_hash=c["code"], discovery_hash=pio.sha256(D / "choice.json"))))
            mp.setattr(pr, "check_code", lambda h: None)
            r = pr.confirm(root, procs=procs, year_daily=W["daily"], registered=reg, opener=lambda q, **kw: fm.Panel(q, W["static"], W["grids"], **kw), B=50, n_order=20)
            conf_rows = pd.read_parquet(root / "confirmation" / "rows.parquet")
            free = pd.read_parquet(D / "free.parquet")
    finally:
        mp.undo()
    want = {c for c, v in C.items() if v[3] == "Cn"}
    num = free.drop(columns=["city", "date"]).to_numpy()
    checks = dict(every_estimate_is_a_number=bool(np.isfinite(num).all()), only_confirmation_cities_scored=set(conf_rows.city) == want,
                  every_test_has_a_p_value=all(np.isfinite(v) for v in r["p"].values()), no_city_lost=all(v["used"] == v["expected"] for v in r["cities"].values()))
    k = ["city", "quantity", "arm", "lam", "k", "ref"]
    same = dict(rows=digest(rows, k), confirmation=digest(conf_rows, k), free=digest(free, ["city", "date"]),
                fstar=ch["fstar"], arm=ch["arm"], p={h: round(float(p), 8) for h, p in r["p"].items()}, rejected=r["decision"]["rejected"], form=form)
    return dict(seed=seed, seconds=round(time.time() - t0), checks=checks, result=same)


def run(out: Path, reps: int, procs: int = 1, n_seeds: int = 2, power_reps: int = 20, curve: bool = False) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    res = []
    for i in [*range(reps), 0]:
        res.append(one(20261222 + i, procs, n_seeds, power_reps, curve))
        print(json.dumps(res[-1]), flush=True)
    s = dict(replicates=res[:-1], deterministic_refit=res[-1]["result"] == res[0]["result"], ok=all(all(r["checks"].values()) for r in res))
    s["ok"] &= s["deterministic_refit"]
    (out / "plumb_summary.json").write_text(json.dumps(s, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(dict(ok=s["ok"], deterministic=s["deterministic_refit"])))
    return s
