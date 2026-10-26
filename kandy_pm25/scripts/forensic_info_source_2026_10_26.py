"""Forensic: where does the delivered field's day-to-day signal come from? Held-out CEA days only (2022-10-08 -> 2023-08-03).
Projects the field onto raw CAMS + GEOS-CF + month (fitted on the same days -- a description, not a forecast), and asks whether
the part of the field ORTHOGONAL to reanalysis+season carries any information about the station. Bootstrap by 7-day blocks."""
import numpy as np, pandas as pd

J = pd.read_csv(r"D:\ProjectCD\kandy_pm25\data\processed\decomp\kandy_cea_baseline_tournament_daily.csv",
                parse_dates=["day"]).set_index("day").dropna(subset=["obs", "field", "cams", "geoscf"])
H = J.loc["2022-10-08":"2023-08-03"].copy()
print("held-out days:", len(H))


def design(d):
    X = pd.get_dummies(d.index.month, prefix="m", drop_first=True).astype(float).values
    return np.column_stack([np.ones(len(d)), np.log(d.cams.values), np.log(d.geoscf.values), X])


def stats(d):
    X = design(d)
    lf = np.log(d.field.values); lo = np.log(d.obs.values)
    bf = np.linalg.lstsq(X, lf, rcond=None)[0]; res_f = lf - X @ bf
    bo = np.linalg.lstsq(X, lo, rcond=None)[0]; res_o = lo - X @ bo
    r2_field_on_rean = 1 - res_f.var() / lf.var()
    partial = np.corrcoef(res_f, res_o)[0, 1]          # field info about obs beyond reanalysis+season
    # how much obs variance the reanalysis+season explains vs adding the field
    X2 = np.column_stack([X, lf]); b2 = np.linalg.lstsq(X2, lo, rcond=None)[0]
    r2_o_rean = 1 - res_o.var() / lo.var(); r2_o_both = 1 - (lo - X2 @ b2).var() / lo.var()
    return dict(r_field_cams=np.corrcoef(d.field, d.cams)[0, 1], r_field_geoscf=np.corrcoef(d.field, d.geoscf)[0, 1],
                r_obs_field=np.corrcoef(d.obs, d.field)[0, 1], r_obs_cams=np.corrcoef(d.obs, d.cams)[0, 1],
                r2_field_explained_by_rean_season=r2_field_on_rean, partial_r_field_obs=partial,
                r2_obs_rean_season=r2_o_rean, r2_obs_plus_field=r2_o_both)


point = stats(H)
rng = np.random.default_rng(20261026)
blocks = [H.iloc[i:i + 7] for i in range(0, len(H), 7)]
boot = []
for _ in range(2000):
    d = pd.concat([blocks[i] for i in rng.integers(0, len(blocks), len(blocks))])
    try:
        boot.append(stats(d))
    except Exception:
        pass
B = pd.DataFrame(boot)
for k, v in point.items():
    lo, hi = np.nanpercentile(B[k], [2.5, 97.5])
    print(f"{k:36s} {v:7.3f}  [{lo:6.3f}, {hi:6.3f}]")
