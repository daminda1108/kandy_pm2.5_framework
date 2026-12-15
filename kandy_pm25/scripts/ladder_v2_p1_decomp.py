"""Station-count curve decomposition: representativeness, uptime, model value (EXPLORATORY).

Spec: docs/spec_p1_curve_decomposition_2026-12-15.md (sha256 01523074..., commit 83b9c19, written before scoring).
Frame, cities, splits and Bud0 cache are those of ladder_v2_review_k_fix.py --frame full; its preds() is reused.

Usage: python scripts/ladder_v2_p1_decomp.py [--splits 21] [--boot 4000]
Out:   data/processed/modular/ladder_v2/p1decomp_{percity.csv,summary.json}
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
warnings.filterwarnings("ignore")

import ladder_v2 as L                                        # noqa: E402
import ladder_v2_review_k_fix as K                           # noqa: E402
from ladder_frames import SEED                               # noqa: E402
from src.modular import shrinkage as sh                      # noqa: E402

SPEC = REPO / "docs" / "spec_p1_curve_decomposition_2026-12-15.md"
SPEC_SHA = "01523074e343ec452aff622a253b5f42514eb0da07c2200ef9e4e0f9cbc61ed9"
KS = (1, 2, 3, 5, 8)
SHRUNK = [f"{m}{k}" for m in ("raw", "day") for k in KS]


def spec_ok():
    b = SPEC.read_bytes().replace(b"\r\n", b"\n")
    h = hashlib.sha256(b).hexdigest()
    if h != SPEC_SHA:
        raise SystemExit(f"spec sha {h} != recorded {SPEC_SHA}")


def dup_pairs(s: pd.DataFrame):
    """Pairs (a, b) with >= 60 shared days, r >= 0.99 and >= 80 % identical values to 0.1."""
    W = s.pivot_table(index="date", columns="station_id", values="pm25", aggfunc="mean")
    ids, out = list(W.columns), []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            m = W[ids[i]].notna() & W[ids[j]].notna()
            if m.sum() < 60:
                continue
            a, b = W.loc[m, ids[i]], W.loc[m, ids[j]]
            if a.std() == 0 or b.std() == 0:
                continue
            if np.corrcoef(a, b)[0, 1] >= 0.99 and (np.round(a, 1) == np.round(b, 1)).mean() >= 0.80:
                out.append((ids[i], ids[j]))
    return out


def gain(r0, r):
    return 100 * (r0 - r) / r0 if r0 else np.nan


def per_split(fr, P, st_c, seed, W, city):
    """Items 1-5 of the spec for one city and split. Re-derives the k-station series with the same shuffle."""
    rng = np.random.default_rng(seed)
    ids = np.array(sorted(st_c.station_id.unique())); rng.shuffle(ids)
    n_hold = max(3, len(ids) // 3)
    pool = ids[n_hold:]
    daily = lambda k: st_c[st_c.station_id.isin(k)].groupby("date").pm25.mean()
    o, b = fr.obs.to_numpy(), fr.bud0.to_numpy()
    r0 = np.sqrt(np.mean((b - o) ** 2)); sse0 = (b - o) ** 2
    wg = W.drop(index=city, errors="ignore").median()
    row = {}
    for k in KS:
        x = daily(pool[:k]).reindex(fr.index).to_numpy()
        C = np.isfinite(x)
        N = np.where(C, x, b)
        row[f"cov{k}"] = C.mean()
        row[f"null{k}"] = gain(r0, np.sqrt(np.mean((N - o) ** 2)))
        if C.sum() >= 10:
            row[f"repr_r{k}"] = np.corrcoef(x[C], o[C])[0, 1]
            row[f"repr_ratio{k}"] = np.sqrt(np.mean((x[C] - o[C]) ** 2)) / o[C].std()
        for m in ("raw", "day"):
            a = f"{m}{k}"
            if a not in P or not np.isfinite(wg.get(a, np.nan)):
                continue
            y = sh.combine(P["Bud0"], P[a], float(wg[a]))
            g = gain(r0, np.sqrt(np.mean((y - o) ** 2)))
            row[f"{a}"] = g
            row[f"{a}_minus_null"] = g - row[f"null{k}"]
            d = sse0 - (y - o) ** 2
            row[f"{a}_covshare"] = d[C].sum() / d.sum() if d.sum() > 0 else np.nan
            if C.sum() >= 10:
                row[f"{a}_covgain"] = 100 * (1 - np.mean((y[C] - o[C]) ** 2) / np.mean(sse0[C]))
    return row


def run(st, b0, seeds, cities):
    cache = {}
    for c in cities:
        for sd in seeds:
            r = K.preds(c, st[c], b0, sd)
            if r is not None:
                cache[(c, sd)] = r
    own = []
    for (c, sd), (fr, P) in cache.items():
        obs, days = fr.obs.to_numpy(), fr.index.astype(str).to_numpy()
        own.append({"city": c, **{k: sh.optimal_weight(P["Bud0"], P[k], obs, groups=days, seed=sd).w
                                   for k in SHRUNK if k in P}})
    W = pd.DataFrame(own).set_index("city")
    rows = []
    for (c, sd), (fr, P) in cache.items():
        rows.append({"city": c, "seed": sd, **per_split(fr, P, st[c], sd, W, c)})
    S = pd.DataFrame(rows).replace([np.inf, -np.inf], np.nan)
    return S.groupby("city").median(numeric_only=True).drop(columns="seed")


def summ(C, meta, rng, nboot):
    grp = meta.loc[C.index, "cluster"].astype(str).to_numpy()
    out = {}
    for col in C.columns:
        v = C[col].to_numpy(); m = np.isfinite(v)
        if m.sum() < 5:
            continue
        bs = L.boot_cluster(v[m], grp[m], rng, nboot)
        out[col] = {"median": round(float(np.median(v[m])), 3),
                    "ci": [round(float(np.percentile(bs, 2.5)), 3), round(float(np.percentile(bs, 97.5)), 3)],
                    "n": int(m.sum())}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--splits", type=int, default=21)
    ap.add_argument("--boot", type=int, default=4000)
    a = ap.parse_args()
    spec_ok()
    import ladder_v2_fullnet as lf
    lf._point(REPO / "data" / "processed" / "modular" / "fullnet" / "mirror_full")
    import ladder_v2_confirm as lvc
    frame, meta, conf, _ = lvc.union("maiac")
    st = frame[0]
    b0 = pd.read_parquet(L.OUTD / "review_bud0_full_loco_b5.parquet"); b0["date"] = pd.to_datetime(b0.date)
    seeds = [SEED] + [SEED + 1000 * (k + 1) for k in range(a.splits - 1)]
    cities = [c for c in st if c in set(b0.city)]

    C = run(st, b0, seeds, cities)
    fam = meta.loc[C.index]
    C["family"] = np.where(fam.cluster.astype(str).str.lower().str.contains("cnemc"), "cnemc",
                           np.where(fam.frac_reference >= 0.99, "reference", "mixed"))
    C["band"] = fam.band
    C.to_csv(L.OUTD / "p1decomp_percity.csv")
    rng = np.random.default_rng(SEED)
    num = C.drop(columns=["family", "band"])
    res = {"spec_sha": SPEC_SHA, "n_cities": int(len(C)), "splits": a.splits, "all": summ(num, meta, rng, a.boot)}
    for f in ("cnemc", "reference", "mixed"):
        sub = num[C.family == f]
        res[f"family_{f}"] = {"n": int(len(sub)), **{k: round(float(sub[k].median()), 2) for k in
                              ("null1", "raw1", "day1", "day1_minus_null", "null2", "raw2", "day2", "day2_minus_null",
                               "cov1", "repr_r1") if k in sub}}
    for bnd in C.band.dropna().unique():
        sub = num[C.band == bnd]
        res[f"band_{bnd}"] = {"n": int(len(sub)), **{k: round(float(sub[k].median()), 2) for k in
                              ("null1", "raw1", "day1", "day1_minus_null", "null2", "day2") if k in sub}}

    # de-duplication sensitivity
    flagged, st2 = {}, dict(st)
    for c in cities:
        pr = dup_pairs(st[c])
        if pr:
            flagged[c] = [[str(x), str(y)] for x, y in pr]
            drop = {y for _, y in pr}
            st2[c] = st[c][~st[c].station_id.isin(drop)]
    res["dedup"] = {"cities": len(flagged), "pairs": int(sum(len(v) for v in flagged.values())), "flagged": flagged}
    if flagged:
        C2 = run(st2, b0, seeds, cities)
        for k in ("null1", "raw1", "day1", "day1_minus_null", "null2", "raw2", "day2", "day2_minus_null"):
            if k in C2 and k in num:
                res["dedup"][k] = {"before": round(float(num[k].median()), 2), "after": round(float(C2[k].median()), 2),
                                   "n_after": int(C2[k].notna().sum())}
    p = L.OUTD / "p1decomp_summary.json"; t = p.with_suffix(".tmp")
    t.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(t, p)
    for k in ("null1", "raw1", "day1", "day1_minus_null", "raw1_minus_null", "day1_covshare", "cov1", "repr_r1",
              "null2", "raw2", "day2", "day2_minus_null", "null8", "day8", "day8_minus_null"):
        if k in res["all"]:
            q = res["all"][k]; print(f"{k:18s} {q['median']:+8.3f} [{q['ci'][0]:+.3f}, {q['ci'][1]:+.3f}] n={q['n']}")
    print("dedup", {k: v for k, v in res["dedup"].items() if k != "flagged"})


if __name__ == "__main__":
    main()
