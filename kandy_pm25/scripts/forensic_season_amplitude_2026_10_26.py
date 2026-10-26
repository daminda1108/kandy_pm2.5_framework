"""Forensic, out of sample: is the field's seasonal amplitude the main held-out error, and does a CEA-fitted monthly shape fix it?
Monthly factors c_m = mean(obs)/mean(field) per calendar month on CEA 2019-01 -> 2021-06 (already an input period, F.132/F.137),
renormalised to mean 1 so the annual level (beta) is untouched; applied to held-out 2022-10-08 -> 2023-08-03. Also a 'damped'
variant: field^a scaled to keep the annual mean, a fitted on the input period (one parameter = seasonal amplitude only).
Exploratory, not registered. Paired squared error vs the delivered field and vs scaled CAMS, 7-day block bootstrap."""
import numpy as np, pandas as pd

J = pd.read_csv(r"D:\ProjectCD\kandy_pm25\data\processed\decomp\kandy_cea_baseline_tournament_daily.csv",
                parse_dates=["day"]).set_index("day").dropna(subset=["obs", "field", "cams_lin"])
T = J.loc[:"2021-06-30"]; H = J.loc["2022-10-08":"2023-08-03"].copy()

# (1) month factors
c = T.groupby(T.index.month).obs.mean() / T.groupby(T.index.month).field.mean()
w = T.groupby(T.index.month).size()
c = c / np.average(c, weights=w)                       # keep the annual level where beta put it
print("CEA/field monthly factors (input period):", c.round(2).to_dict())
H["field_monthfix"] = H.field * H.index.month.map(c).values

# (2) one-parameter amplitude damping on the month-climatology of the field: f' = f * (clim_f/mean)^(a-1)
clim = T.groupby(T.index.month).field.mean(); fmean = np.average(clim, weights=w)
def damp(d, a):
    s = d.index.month.map(clim).values / fmean
    return d.field.values * s ** (a - 1)
grid = np.linspace(0.0, 1.5, 61)
best = min(grid, key=lambda a: np.mean((T.obs.values - damp(T, a)) ** 2))
print("fitted seasonal amplitude exponent a =", round(best, 3), "(1 = as delivered, 0 = no seasonal cycle from the field)")
H["field_damped"] = damp(H, best)

# station vs field seasonal swing
for nm, d in (("input", T), ("held-out", H)):
    mo = d.groupby(d.index.month)[["obs", "field"]].mean()
    print(f"{nm:8s} max/min of monthly means: obs {mo.obs.max()/mo.obs.min():.2f}, field {mo.field.max()/mo.field.min():.2f}")

o = H.obs.values
arms = ["field", "field_monthfix", "field_damped", "cams_lin"]
print(f"\n{'arm':16s} {'r':>6s} {'RMSE':>6s} {'bias':>7s}")
for a in arms:
    p = H[a].values
    print(f"{a:16s} {np.corrcoef(o, p)[0, 1]:6.3f} {np.sqrt(np.mean((o - p) ** 2)):6.2f} {100 * (p.mean() / o.mean() - 1):+6.1f}%")

rng = np.random.default_rng(20261026)
idx = np.arange(len(H)); blocks = [idx[i:i + 7] for i in range(0, len(H), 7)]
def paired(ref, other):
    d = (o - H[other].values) ** 2 - (o - H[ref].values) ** 2
    bs = [d[np.concatenate([blocks[i] for i in rng.integers(0, len(blocks), len(blocks))])].mean() for _ in range(4000)]
    return d.mean(), *np.percentile(bs, [2.5, 97.5])
for ref in ["field_monthfix", "field_damped"]:
    for other in ["field", "cams_lin"]:
        m, lo, hi = paired(ref, other)
        print(f"{ref} better than {other:9s}: {m:+6.2f} [{lo:+6.2f}, {hi:+6.2f}]")
