"""load_old_frames.py -- EXPLORATORY prototype input for the Paper 1 v2 F1 review (21_review_ml_free_estimate.md).

Reads ONLY the old, already-spent frames (ladder_v2 discovery + ueyfr confirmation union, plus the stored
rich_streams CAMS/IMERG/FIRMS/terrain files they used). Never reads data/processed/p1v2/.
Writes one city-day parquet to data/processed/modular/p1v2_f1_proto_exploratory/frame.parquet.

Results from this frame are EXPLORATORY and must never be quoted as Paper 1 v2 findings.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
OUT = REPO / "data" / "processed" / "modular" / "p1v2_f1_proto_exploratory"
# old discovery uses ISO2, old confirmation uses names: one network per country (else LONO leaks)
ISO = {"Australia": "AU", "France": "FR", "India": "IN", "Japan": "JP", "Pakistan": "PK",
       "Thailand": "TH", "United Kingdom": "GB", "United States": "US", "Chile": "CL", "Brazil": "BR",
       "Mexico": "MX", "Colombia": "CO", "Peru": "PE", "Ghana": "GH", "Nigeria": "NG", "Senegal": "SN",
       "Uganda": "UG", "The Gambia": "GM", "Democratic Republic of the Congo": "CD", "Kazakhstan": "KZ",
       "Lao PDR": "LA", "Malta": "MT", "Philippines": "PH", "Singapore": "SG", "Vietnam": "VN",
       "Hong Kong": "HK", "C\u00f4te d'Ivoire": "CI"}
FORBIDDEN = REPO / "data" / "processed" / "p1v2"


def main():
    import ladder_v2_confirm as lvc
    from ladder_v2_rich import add_rich
    from src.modular.city_meta import city_meta
    (st, p, met, geo_f, sat), meta, conf, dropped = lvc.union("maiac")
    q, drop, cov = add_rich(p)
    q = q.copy()
    q["city"] = q.city.astype(str)
    q["is_conf_old"] = q.city.isin(set(map(str, conf)))
    # lon: discovery from city_meta; confirmation from its panel
    disc = [c for c in q.city.unique() if c not in set(map(str, conf))]
    dm = city_meta(disc)[["city", "lat", "lon", "src", "country", "cluster"]]
    P = pd.read_csv(REPO / "data/processed/modular/confirmation/confirmation_panel.csv")
    cm = pd.DataFrame({"city": P.cid.astype(str), "lat": P.lat, "lon": P.lon, "src": P.src,
                       "country": P.country})
    cm["cluster"] = np.where(cm.src == "CNEMC", "CNEMC", cm.country.astype(str))
    M = pd.concat([dm, cm[cm.city.isin(set(map(str, conf)))]], ignore_index=True).drop_duplicates("city")
    q = q.drop(columns=[c for c in ("lat", "lon", "src", "country", "cluster") if c in q.columns])
    q = q.merge(M, on="city", how="left")
    assert q.lon.notna().all(), "missing lon"
    q["network"] = q.cluster.astype(str).map(lambda c: ISO.get(c, c))
    assert not (set(q.network) & set(ISO)), "unnormalised network names"
    sd = pd.concat([v.assign(city=str(k))[["city", "station_id", "date", "pm25"]] for k, v in st.items()],
                   ignore_index=True)
    sd["date"] = pd.to_datetime(sd.date); sd["station_id"] = sd.station_id.astype(str)
    tmp = OUT / "stations.parquet.tmp"; OUT.mkdir(parents=True, exist_ok=True)
    sd.to_parquet(tmp, index=False); os.replace(tmp, OUT / "stations.parquet")
    q.attrs = {}
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / "frame.parquet.tmp"
    q.to_parquet(tmp, index=False); os.replace(tmp, OUT / "frame.parquet")
    pd.Series({"met": met, "geo_f": geo_f, "sat": sat, "coverage_drop": drop,
               "dropped": [list(map(str, d)) for d in dropped]}).to_json(OUT / "cols.json")
    print(len(q), q.city.nunique(), q.network.nunique(), "cov-drop", len(drop))
    print(q.groupby("network").city.nunique().sort_values(ascending=False).to_string())


if __name__ == "__main__":
    assert not any(str(FORBIDDEN) in a for a in sys.argv)
    main()
