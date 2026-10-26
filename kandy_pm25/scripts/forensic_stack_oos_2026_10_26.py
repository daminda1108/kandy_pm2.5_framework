"""Forensic, out of sample: does a simple combination of the field with scaled reanalysis beat both on held-out CEA days?
Weights fitted ONLY on CEA 2019-01 -> 2021-06 (already an input period for beta and the daily cycle, F.132/F.137), scored on
2022-10-08 -> 2023-08-03. Exploratory (not registered). Paired squared-error differences, 7-day block bootstrap."""
import numpy as np, pandas as pd

J = pd.read_csv(r"D:\ProjectCD\kandy_pm25\data\processed\decomp\kandy_cea_baseline_tournament_daily.csv",
                parse_dates=["day"]).set_index("day").dropna(subset=["obs", "field", "cams", "geoscf"])
T = J.loc[:"2021-06-30"]; H = J.loc["2022-10-08":"2023-08-03"].copy()
print("fit days", len(T), "held-out days", len(H))


def X(d, cols):
    m = pd.get_dummies(d.index.month).reindex(columns=range(1, 13), fill_value=0).astype(float).values[:, 1:]
    return np.column_stack([np.ones(len(d))] + [np.log(d[c].values) for c in cols] + [m])


arms = {"cams+season": ["cams"], "cams+geoscf+season": ["cams", "geoscf"], "field+season": ["field"],
        "field+cams+season": ["field", "cams"], "field+cams+geoscf+season": ["field", "cams", "geoscf"]}
pred = {}
for a, cols in arms.items():
    Xt = X(T, cols); b = np.linalg.lstsq(Xt, np.log(T.obs.values), rcond=None)[0]
    res = np.log(T.obs.values) - Xt @ b
    pred[a] = np.exp(X(H, cols) @ b + res.var() / 2)            # lognormal back-transform
pred["field (as delivered)"] = H.field.values
pred["cams_lin (F.139 best)"] = H.cams_lin.values
o = H.obs.values
rows = []
for a, p in pred.items():
    rows.append((a, np.corrcoef(o, p)[0, 1], np.sqrt(np.mean((o - p) ** 2)), np.mean(p) / np.mean(o) - 1))
print(f"{'arm':28s} {'r':>6s} {'RMSE':>6s} {'bias':>7s}")
for a, r, e, bias in rows:
    print(f"{a:28s} {r:6.3f} {e:6.2f} {100*bias:+6.1f}%")

rng = np.random.default_rng(20261026)
idx = np.arange(len(H)); blocks = [idx[i:i + 7] for i in range(0, len(H), 7)]
ref = "field+cams+season"
for other in ["cams_lin (F.139 best)", "cams+season", "field (as delivered)", "field+season"]:
    d = (o - pred[other]) ** 2 - (o - pred[ref]) ** 2              # >0 means the combination is better
    bs = [d[np.concatenate([blocks[i] for i in rng.integers(0, len(blocks), len(blocks))])].mean() for _ in range(4000)]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    print(f"{ref} better than {other:24s}: {d.mean():+6.2f} [{lo:+6.2f}, {hi:+6.2f}]  (wins {100*(d>0).mean():.0f}% of days)")
