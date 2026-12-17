"""v6h_r4_sensitivity.py -- sensitivity of the frozen V6-H to the 2027 input rules (pre-lodging amendment r4; review M2,
M4). Descriptive only: no number here is a registered verdict, and nothing is fitted. Output
data/processed/experiments/v5_audit_2026-12-15/r4_sensitivity.json.

A. Real GEOS-CF v2, 2025-08-04 -> 2025-12-31 (the only period with both versions): the 2025 grid with its GEOS-CF block
   rebuilt from (i) v1 (= the stored grid), (ii) raw v2 after 2025-08-04 09:00 UTC, (iii) bridged v2 after it.
   Model changes against (i), and P1/D1 against CEA on the few months there are (gate off, descriptive).
B. Emulated v2 over the out-of-time CEA window 2024-10 -> 2025-08: pseudo-v2 = the frozen bridge inverted on v1, times
   AR(1) log noise with the sd and lag-1 autocorrelation of the bridge's own residuals on the overlap (3 seeds). Raw
   pseudo-v2 vs bridged pseudo-v2: does D1 keep its sign? Also the review's level shocks x0.75 / x1.3 passed through
   the bridge as fitted (the bridge cannot undo a level shift it did not see: they show the residual risk).
C. Combined 2027-like inputs (M4), same window: bridged pseudo-v2 + MAIAC ended + TROPOMI ended (v6h_predict rules),
   CAMS EAC4 present (the primary's rule); and the same with CAMS absent (the near-real-time situation).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import prospective_2027_score as P  # noqa: E402
import v6h_geoscf_bridge as BR  # noqa: E402
import v6h_predict as VP  # noqa: E402

V = P.V
OUT = V.EXP / "r4_sensitivity.json"
WIN_B = ("2024-10-01", "2025-08-31")
WIN_A = ("2025-08-01", "2025-12-31")


def grid(years):
    G = pd.concat([pd.read_parquet(V.GRIDS / f"inference_grid_{y}_s12451.parquet") for y in years], ignore_index=True)
    G["datetime_utc"] = pd.to_datetime(G.datetime_utc, utc=True)
    return G


def geos_raw(G):
    return pd.Series(G.geos_cf_pm25_raw.to_numpy(), index=pd.DatetimeIndex(G.datetime_utc))


def with_geos(G, raw):
    return VP.replace_geoscf(G, VP.geoscf_features(raw))


def run(G, mods, man, comp=None):
    """comp: grid whose CAMS/GEOS-CF form the blend (default G itself)."""
    s6, s5 = VP.predict(G, mods, man); C = G if comp is None else comp
    return (P.local_series(s6.t, s6.mid, "utc"), P.local_series(s5.t, s5.mid, "utc"),
            P.local_series(C.datetime_utc, C.cams_pm25_raw, None), P.local_series(C.datetime_utc, C.geos_cf_pm25_raw, None))


def summary(name, out, base6, oh, win):
    s6, s5, c, g = out
    sl = lambda s: s[(s.index >= win[0]) & (s.index <= pd.Timestamp(win[1]) + pd.Timedelta(hours=23))]
    d, bd = V.daily(sl(s6)), V.daily(sl(base6))
    J = pd.concat([d.rename("x"), bd.rename("b")], axis=1).dropna()
    wm = float(np.sqrt(((P.wm_anom(J.x) - P.wm_anom(J.b)) ** 2).mean()))
    pr = sl(s6).groupby(sl(s6).index.hour).mean()
    oh_w = P.truth_hourly(sl(oh)); od = P.counting_days(P.daily(oh_w)); n_d, n_m = P.sufficiency(od)
    row = {"scenario": name, "mean_v6h": float(sl(s6).mean()), "level_vs_base_pct": float(100 * (sl(s6).mean() / sl(base6).mean() - 1)),
           "wm_rms_vs_base": wm, "night_midday_v6h": float(pr.loc[0:4].mean() / pr.loc[12:15].mean()),
           "valid_days": n_d, "months": n_m}
    if n_m >= 3:                                   # descriptive; the registered gate is off here
        D = P.d1(sl(s6), sl(s5), oh_w, od)
        row.update(D1=D["est"], D1_ci=[D["lo"], D["hi"]], D1_interval="supported" if D["hi"] < 0 else "not supported",
                   D1_months=D["G"], night_midday_truth=D["night_midday"]["truth"], night_midday_v5=D["night_midday"]["v5"])
        try:
            oh_c = oh_w[oh_w.index.floor("D").isin(set(od.index))]
            R = P.p1(P.matched_daily(s6, oh_c, od), P.blend_from_hourly(c, g, oh_c, od), od)
            row.update(P1=R["est"], P1_ci=[R["lo"], R["hi"]], P1_months=R["G"], P1_margin=R["margin"])
        except ZeroDivisionError:
            row["P1"] = "not computable (CAMS EAC4 absent for most of the window)"
    print(json.dumps(P.rnd(row)), flush=True)
    return row


def residual_ar1(rec):
    J = BR.load_overlap()
    res = np.log(J.v1.to_numpy()) - np.log(BR.APPLY["H"](rec["params"], J.v2.to_numpy(), BR.local_hour(J.index)))
    s = pd.Series(res, index=J.index)
    return float(s.std()), float(s.autocorr(1))


def pseudo_v2(v1: pd.Series, rec, seed, sd, phi):
    """invert log v1 = a_h + b log v2, then add AR(1) noise in log space."""
    hr = BR.local_hour(v1.index); a, b = np.asarray(rec["params"]["a_h"])[hr], rec["params"]["b"]
    rng = np.random.default_rng(seed); e = np.zeros(len(v1)); s = sd * np.sqrt(1 - phi ** 2)
    for i in range(1, len(v1)):
        e[i] = phi * e[i - 1] + rng.normal(0, s)
    return pd.Series(np.exp((np.log(v1.clip(lower=0.1).to_numpy()) - a) / b - e / b), index=v1.index)


def main():
    rec = BR.load_frozen(VP.BRIDGE_SHA); man, mods = VP.manifest(), VP.boosters()
    oh, _ = P.truth_raw()
    res = {"bridge": {"chosen": rec["chosen"], "cv": rec["cv"]}}
    # A. real v2 overlap
    G = grid([2024, 2025]); v1 = geos_raw(G)
    v2 = pd.read_csv(BR.SRC / "v2_kandy_hourly.csv", parse_dates=["datetime_utc"]).set_index("datetime_utc").pm25
    v2.index = v2.index.tz_localize("UTC"); cut = pd.Timestamp(BR.V2_FIRST_HOUR_UTC, tz="UTC")
    v2 = v2[(v2.index >= cut) & (v2.index < pd.Timestamp("2026-01-01", tz="UTC"))]
    base = run(G, mods, man)
    A = [summary("A_v1_stored", base, base[0], oh, WIN_A)]
    raw = pd.concat([v1[v1.index < cut], v2]).sort_index()
    A.append(summary("A_raw_v2", run(with_geos(G, raw), mods, man), base[0], oh, WIN_A))
    brd = pd.concat([v1[v1.index < cut], BR.apply(v2, rec)]).sort_index()
    A.append(summary("A_bridged_v2", run(with_geos(G, brd), mods, man), base[0], oh, WIN_A))
    res["A_real_overlap"] = A
    # B. emulated v2 over the out-of-time window
    sd, phi = residual_ar1(rec); res["bridge_residual"] = {"sd_log": sd, "lag1": phi}
    B = [summary("B_base_v1", base, base[0], oh, WIN_B)]
    for seed in (1, 2, 3):
        pv = pseudo_v2(v1, rec, seed, sd, phi)
        B.append(summary(f"B_raw_pseudo_v2_s{seed}", run(with_geos(G, pv), mods, man), base[0], oh, WIN_B))
        B.append(summary(f"B_bridged_pseudo_v2_s{seed}", run(with_geos(G, BR.apply(pv, rec)), mods, man), base[0], oh, WIN_B))
    for k in (0.75, 1.3):
        B.append(summary(f"B_level_shock_x{k}_bridged", run(with_geos(G, BR.apply(pseudo_v2(v1, rec, 1, 0.0, 0.0) * k, rec)),
                                                                 mods, man), base[0], oh, WIN_B))
        B.append(summary(f"B_level_shock_x{k}_unbridged_v1", run(with_geos(G, v1 * k), mods, man), base[0], oh, WIN_B))
    res["B_emulated_v2"] = B
    # C. combined 2027-like inputs
    ended = {"maiac": "2024-09-30", "tropomi": "2024-09-30"}
    C = []
    for seed in (1, 2, 3):
        Gc = VP.apply_satellite_rules(with_geos(G, BR.apply(pseudo_v2(v1, rec, seed, sd, phi), rec)), ended)
        C.append(summary(f"C_2027like_eac4_s{seed}", run(Gc, mods, man), base[0], oh, WIN_B))
        Gn = Gc.copy(); Gn["cams_pm25_raw"] = np.nan; Gn["hours_since_cams_obs"] = np.nan
        C.append(summary(f"C_2027like_no_cams_s{seed}", run(Gn, mods, man, comp=Gc), base[0], oh, WIN_B))
    res["C_combined"] = C
    t = OUT.with_name(OUT.name + ".tmp"); t.write_text(json.dumps(P.rnd(res), indent=1)); os.replace(t, OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
