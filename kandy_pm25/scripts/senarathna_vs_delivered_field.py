"""Delivered field (additive_v3, 2019) at the NIFS pixel vs Senarathna et al. 2024 (KOALA, NIFS, 2019).

Refresh of decomp_vs_senarathna.py, which still reads the retired multiplicative v1 field and places NIFS at
(7.2675, 80.5985). This uses the verified NIFS site 7.2839 N / 80.6322 E (gotcha #51) and the shipped field
(level re-anchored to CEA, F.132; daily cycle refitted to CEA, F.137). KOALA is a consistency anchor, not a
validation (hard rule): it is a valley-floor point and the field is a 1 km area mean.

Outputs: results/figures/kandy_decomp/2019/vs_senarathna_delivered_{diurnal,monthly}.{png,pdf}
         data/processed/decomp/vs_senarathna_delivered_2019.json
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.stage1_satml.evaluation.compare_senarathna_v3 import (  # noqa: E402
    SENARATHNA_HOURLY, SENARATHNA_MONTHLY, MONTH_LABELS)

NIFS = (7.2839, 80.6322)
FIELD = ROOT / "data/processed/decomp/kandy_decomp_predictions_2019_additive_v3.parquet"
FIG = ROOT / "results/figures/kandy_decomp/2019"
OUT = ROOT / "data/processed/decomp/vs_senarathna_delivered_2019.json"


def boot_r(a, b, n=5000, seed=20261026):
    rng = np.random.default_rng(seed); a, b = np.asarray(a), np.asarray(b)
    rs = [np.corrcoef(a[i], b[i])[0, 1] for i in (rng.integers(0, len(a), len(a)) for _ in range(n))]
    return [round(float(x), 3) for x in np.nanpercentile(rs, [2.5, 97.5])]


def main():
    df = pd.read_parquet(FIELD, columns=["time", "lat", "lon", "pm25_q50", "pm25_q05", "pm25_q95"])
    lats, lons = np.sort(df.lat.unique()), np.sort(df.lon.unique())
    la, lo = lats[np.abs(lats - NIFS[0]).argmin()], lons[np.abs(lons - NIFS[1]).argmin()]
    px = df[(df.lat == la) & (df.lon == lo)].copy()
    px["t"] = px.time.dt.tz_convert("Asia/Colombo")
    px = px[px.t.dt.year == 2019]
    print(f"NIFS pixel {la:.4f} N {lo:.4f} E, {len(px)} hours")

    hr = px.groupby(px.t.dt.hour)[["pm25_q50", "pm25_q05", "pm25_q95"]].mean()
    mo = px.groupby(px.t.dt.month)[["pm25_q50", "pm25_q05", "pm25_q95"]].mean()
    sh = np.array([SENARATHNA_HOURLY[h] for h in range(24)])
    sm = np.array([SENARATHNA_MONTHLY[m] for m in range(1, 13)])
    # Senarathna tables are regression levels (reference category + coefficient); compare shape by r and
    # by normalised profile, level by annual means
    res = {
        "pixel": [float(la), float(lo)], "n_hours": int(len(px)),
        "diurnal_r": round(float(np.corrcoef(hr.pm25_q50, sh)[0, 1]), 3), "diurnal_r_ci95": boot_r(hr.pm25_q50, sh),
        "monthly_r": round(float(np.corrcoef(mo.pm25_q50, sm)[0, 1]), 3), "monthly_r_ci95": boot_r(mo.pm25_q50, sm),
        "field_peak_hours": [int(hr.pm25_q50.loc[0:11].idxmax()), int(hr.pm25_q50.loc[12:23].idxmax())],
        "koala_peak_hours": [int(np.argmax(sh[:12])), 12 + int(np.argmax(sh[12:]))],
        "field_trough_hour": int(hr.pm25_q50.idxmin()), "koala_trough_hour": int(np.argmin(sh)),
        "field_night_over_midday": round(float(hr.pm25_q50.loc[0:4].mean() / hr.pm25_q50.loc[12:14].mean()), 3),
        "koala_night_over_midday": round(float(sh[0:5].mean() / sh[12:15].mean()), 3),
        "field_peak_month": int(mo.pm25_q50.idxmax()), "koala_peak_month": int(np.argmax(sm) + 1),
        "field_annual_mean_nifs": round(float(px.pm25_q50.mean()), 2), "koala_annual_mean": 24.52,
        "note": "KOALA is a valley-floor point, the field a 1 km area mean; consistency anchor only. "
                "Senarathna tables are regression levels; r compares shape. Bootstrap CIs resample the 24 hours / "
                "12 months and are indicative only (n tiny, autocorrelated).",
    }
    OUT.write_text(json.dumps(res, indent=2)); print(json.dumps(res, indent=2))

    FIG.mkdir(parents=True, exist_ok=True)
    for name, x, f, ref, lab, xl in (("diurnal", range(24), hr, sh, [f"{h:02d}" for h in range(24)], "Local hour"),
                                     ("monthly", range(12), mo, sm, MONTH_LABELS, "Month")):
        fig, ax = plt.subplots(figsize=(6.0, 3.4))
        ax.fill_between(x, f.pm25_q05, f.pm25_q95, color="#f4a582", alpha=0.35, lw=0, label="Field 90 % interval")
        ax.plot(x, f.pm25_q50, color="#b2182b", lw=2, label="Delivered field at NIFS (q50)")
        ax.plot(x, ref, color="#2166ac", lw=2, ls="--", marker="o", ms=3, label="Senarathna et al. 2024 (KOALA)")
        ax.set_xticks(list(x)[::2 if name == "diurnal" else 1]); ax.set_xticklabels(lab[::2 if name == "diurnal" else 1])
        ax.set_xlabel(xl); ax.set_ylabel("PM2.5 (µg m$^{-3}$)")
        r = res[f"{name}_r"]; ax.set_title(f"2019, NIFS pixel: {name} r = {r:.2f}", fontsize=10)
        ax.legend(fontsize=7, framealpha=0.92); fig.tight_layout()
        for ext in ("png", "pdf"):
            fig.savefig(FIG / f"vs_senarathna_delivered_{name}.{ext}", dpi=300)
        plt.close(fig)


if __name__ == "__main__":
    main()
