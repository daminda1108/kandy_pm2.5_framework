"""p1v2_siting_tune.py -- the ONE tuning of the derived siting thresholds (plan 8.6: "tuned once against declared labels
before the panel freeze"). Rules fixed and committed before the first run (2026-12-23):

  data      AQS and EEA sites with a declared class and an OSM layer. Site types and maps only; no PM2.5 is read.
  tuned     the five numbers of p1v2_siting.derive(); same features, same road classes, same radii, traffic first.
  score     Cohen's kappa over the three classes, computed for AQS and for EEA and averaged (equal weight, because the
            two networks define their labels differently and neither should win by site count).
  choice    grid maximum; ties go to the setting nearest the plan's values (fewest numbers changed, then smallest
            total grid steps).
  honesty   20 repeats of 5-fold cross-validation with whole cities held out; the choice is repeated inside each fold
            and scored on the pooled held-out sites. Also AQS -> EEA and EEA -> AQS.
  adoption  the tuned thresholds are used only if the held-out score beats the plan's thresholds on the same sites in
            the mean AND in at least 16 of 20 repeats. Otherwise the plan's thresholds stay.
  once      the result file is written once; a second run refuses.
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1v2_siting as ps  # noqa: E402

OUT = ps.P1 / "cache" / "siting_tuning.json"
CLASSES = ["background", "industrial", "traffic"]
GRID = dict(near_m=[10, 20, 30, 40, 50, 75, 100], len_m=[50, 100, 150, 200, 300, 400, np.inf],
            ind_share=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, np.inf], plant_km=[0.0, 0.5, 1.0, 2.0, 3.0])
PLAN = dict(near_m=50, len_m=200, ind_share=0.2, plant_km=3.0)
REPEATS, FOLDS, NEED = 20, 5, 16


def settings() -> list[dict]:
    """All grid settings, ordered so that the first maximum is the one nearest the plan."""
    G = [dict(zip(GRID, v)) for v in itertools.product(*GRID.values())]

    def far(s):
        d = [abs(GRID[k].index(s[k]) - GRID[k].index(PLAN[k])) for k in GRID]
        return sum(x > 0 for x in d), sum(d)
    return sorted(G, key=far)


def predict(m: pd.DataFrame, G: list[dict]) -> np.ndarray:
    """(settings x sites) class codes, the rule of p1v2_siting.derive()."""
    near, length, ind, plant = (m[c].to_numpy(float) for c in ("near_road_m", "road_len_m", "ind_share", "plant_km"))
    P = np.zeros((len(G), len(m)), dtype=np.int8)
    for i, s in enumerate(G):
        t = (near < s["near_m"]) | (length > s["len_m"])
        P[i] = np.where(t, 2, np.where((ind > s["ind_share"]) | (plant <= s["plant_km"]), 1, 0))
    return P


def kappa_codes(y: np.ndarray, P: np.ndarray) -> np.ndarray:
    """Cohen's kappa of every row of P against y."""
    n = len(y)
    po = (P == y).mean(1)
    pe = sum((P == k).sum(1) * (y == k).sum() for k in range(3)) / n ** 2
    return np.where(pe < 1, (po - pe) / np.where(pe < 1, 1 - pe, 1), 0.0)


def score(y, src, P, mask) -> np.ndarray:
    return np.mean([kappa_codes(y[mask & (src == s)], P[:, mask & (src == s)]) for s in ("aqs", "eea")], axis=0)


def table() -> pd.DataFrame:
    """Labelled sites with their map metrics and city key."""
    import p1v2_loaders as pl
    s = pd.concat([pl.cached_sites(x) for x in ("aqs", "eea")], ignore_index=True)
    s = s[s.siting_class.isin(CLASSES)].reset_index(drop=True)
    c = ps.classify(s, metrics=True)
    return c[c.derived.notna()].reset_index(drop=True)


def main() -> int:
    if OUT.exists():
        raise SystemExit(f"{OUT.name} exists: the thresholds are tuned once")
    T = table()
    G = settings()
    assert G[0] == PLAN
    P = predict(T, G)
    y = T.siting_class.map({c: i for i, c in enumerate(CLASSES)}).to_numpy()
    src = T.src.to_numpy()
    assert (np.array(CLASSES)[P[0]] == T.derived.to_numpy()).all()           # same rule as derive()
    full = score(y, src, P, np.ones(len(T), bool))
    best = int(full.argmax())
    cities = T.osm_key.unique()
    rep = []
    for r in range(REPEATS):
        fold = dict(zip(np.random.default_rng(1000 + r).permutation(cities), itertools.cycle(range(FOLDS))))
        f = T.osm_key.map(fold).to_numpy()
        held = np.empty(len(T), dtype=np.int8)
        for k in range(FOLDS):
            held[f == k] = P[int(score(y, src, P, f != k).argmax()), f == k]
        rep.append([float(np.mean([kappa_codes(y[src == s], held[None, src == s])[0] for s in ("aqs", "eea")])),
                    *[float(kappa_codes(y[src == s], held[None, src == s])[0]) for s in ("aqs", "eea")]])
    rep = np.array(rep)
    cross = {}
    for a, b in (("aqs", "eea"), ("eea", "aqs")):
        i = int(kappa_codes(y[src == a], P[:, src == a]).argmax())
        k = kappa_codes(y[src == b], P[:, src == b])
        cross[f"{a}->{b}"] = dict(tuned_elsewhere=float(k[i]), plan=float(k[0]))
    wins = int((rep[:, 0] > full[0]).sum())
    adopt = bool(rep[:, 0].mean() > full[0] and wins >= NEED)

    def clean(s):
        return {k: (None if np.isinf(v) else float(v)) for k, v in s.items()}

    def tab(i):
        d = pd.Series(np.array(CLASSES)[P[i]], name="derived")
        return {s: pd.crosstab(T.siting_class[src == s], d[src == s]).to_dict("index") for s in ("aqs", "eea")}
    res = dict(sites=T.src.value_counts().to_dict(), cities=len(cities), settings=len(G), plan=clean(PLAN),
               tuned=clean(G[best]), in_sample=dict(plan=float(full[0]), tuned=float(full[best])),
               in_sample_by_source={s: [float(kappa_codes(y[src == s], P[[0, best]][:, src == s])[j]) for j in (0, 1)]
                                    for s in ("aqs", "eea")},
               held_out=dict(mean=float(rep[:, 0].mean()), lo=float(rep[:, 0].min()), hi=float(rep[:, 0].max()),
                             aqs=float(rep[:, 1].mean()), eea=float(rep[:, 2].mean()), wins=wins, repeats=REPEATS),
               transfer=cross, adopt=adopt, table_plan=tab(0), table_tuned=tab(best))
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, indent=1, default=int), encoding="utf-8")
    tmp.replace(OUT)
    print(json.dumps(res, indent=1, default=int))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
