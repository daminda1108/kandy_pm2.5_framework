"""The panel builder from station records to panel files (Amendment 10; code review H1, M1, M15, Low). Made-up records only."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1v2_loaders as pl                                              # noqa: E402
import p1v2_panel as pp                                                # noqa: E402

W1 = pd.Timestamp("2024-12-31")
T = pd.date_range("2023-07-01", W1 + pd.Timedelta(days=1), freq="h", tz="UTC")
DAY = np.arange(len(T)) // 24
CENTRE = dict(US=(40.0, -83.0), IN=(12.0, 77.0), BR=(-22.9, -43.2))
CHANGE = pd.Timestamp("2024-03-10 05:00", tz="UTC")


def records():
    """US: 10 good stations, one bad record 40 m from station 0, one that agrees with nobody, one that steps by a factor of 3.
    India: 10 good stations. Rio: 10 stations on one point."""
    r = np.random.default_rng(0)
    S, H = [], {}
    for iso, prov, src, net in (("US", "AQS", "aqs", 0), ("IN", "CPCB", "aqs", 1), ("BR", "Rio City Hall", "monitorar", 2)):
        day = np.exp(2.5 + 0.5 * r.standard_normal(DAY.max() + 1))
        n = 13 if iso == "US" else 10
        ang = np.arange(n) * 2 * np.pi / 10
        la = CENTRE[iso][0] + 0.09 * np.cos(ang)
        lo = CENTRE[iso][1] + 0.11 * np.sin(ang)
        if iso == "BR":
            la[:], lo[:] = CENTRE[iso]
        if iso == "US":
            la[10], lo[10] = la[0] + 40 / 111320, lo[0]
            la[11:], lo[11:] = CENTRE[iso][0] + np.array([0.01, -0.01]), CENTRE[iso][1]
        for j in range(n):
            v = day[DAY] * np.exp(0.1 * r.standard_normal(len(T)))
            if iso == "US" and j == 10:
                v = v * 12.0
            if iso == "US" and j == 11:
                v = np.exp(2.5 + 0.5 * r.standard_normal(DAY.max() + 1))[DAY] + r.random(len(T))
            if iso == "US" and j == 12:
                v = v * np.where(T > pd.Timestamp("2024-01-15", tz="UTC"), 3.0, 1.0)
            if iso == "US" and j == 3:
                v[1000] = 800.0                                          # alone: removed; the day keeps its other 23 hours
            f = 100 * net + j
            S.append(dict(site_id=f"{iso}_{j:02d}", src=src, src_id=f"{iso}{j}", provider=prov, iso=iso, lat=la[j], lon=lo[j], siting_class=np.nan, file=f))
            H[f] = pd.DataFrame(dict(t_utc=T, value=np.round(v, 2), flag=0))
            if iso == "US" and j == 5:
                H[f]["flag"] = np.where(T >= CHANGE, pl.T640, 0)          # the new method is a T640
            if iso == "US" and j == 4:
                H[f]["flag"] = np.where(T == T[5000], pl.PRELIM, 0)       # one hour is enough to mark its local day
    cams = pd.Series(np.nan, pd.date_range("2023-07-01", W1))
    cams[:] = np.exp(2.5 + 0.5 * np.random.default_rng(99).standard_normal(len(cams)))
    return pd.DataFrame(S), H, cams


@pytest.fixture(scope="module")
def panel(tmp_path_factory):
    S, H, cams = records()
    mp = pytest.MonkeyPatch()
    mp.setattr(pp, "W1", W1)
    mp.setattr(pp, "ELIG_W0", pd.Timestamp("2023-08-01"))
    mp.setattr(pp, "ELIG_W1", W1)
    mp.setattr(pl, "cached_sites", lambda s: S[S.src == s].reset_index(drop=True))
    mp.setattr(pl, "cached_hourly", lambda s, f: H[int(f)])
    mp.setattr(pl, "cached_breaks", lambda s: pd.DataFrame(dict(site_id=["US_05"], t=[CHANGE])) if s == "aqs" else pd.DataFrame(columns=["site_id", "t"]))
    mp.setattr(pp, "city_cams", lambda: {"uc_US": cams})
    poly = pd.DataFrame(dict(city=["uc_US", "uc_IN", "uc_BR"], diameter_km=[95.0, 20.0, 20.0], clipped=False))
    mp.setattr(pp, "ucdb_cities", lambda K, *a, **k: ("uc_" + K.iso, poly))
    out = tmp_path_factory.mktemp("b") / "panel"
    pp.build(False, out, limit_sources="aqs,monitorar")
    yield out, pd.read_csv(out / "sites.csv").set_index("site_id"), pd.read_csv(out / "cities.csv").set_index("city")
    mp.undo()


def test_who_left_and_why(panel):
    _, S, C = panel
    assert (S.reason[S.iso == "IN"] == "excluded_country").all() and (S.reason[S.iso == "BR"] == "no_own_position").all()
    assert S.reason["US_10"] == "level_outside_fifth_to_5x" and S.reason["US_11"] == "malfunction" and S.reason["US_12"] == "step"
    assert (S.status[[f"US_{j:02d}" for j in range(10)]] == "panel").all()
    assert list(C.index) == ["uc_US"] and C.primary.all()


def test_a_bad_record_never_enters_a_merged_station(panel):
    out, _, _ = panel
    d = pd.read_parquet(next((out / "daily").glob("*US*")))
    m = d.groupby("site_id").pm25.mean()
    assert abs(np.log(m["US_00"] / m.median())) < 0.05                    # 40 m from the record that reads 12 times too high


def test_sixty_km_is_measured_between_stations(panel):
    _, _, C = panel
    assert C.diameter_km["uc_US"] < 25 and C.outline_diameter_km["uc_US"] == 95.0


def test_a_lone_high_hour_goes_and_periods_follow_the_method(panel):
    out, _, _ = panel
    d = pd.read_parquet(next((out / "daily").glob("*US*"))).set_index("date")
    day = T[1000].tz_convert("America/New_York").tz_localize(None).normalize()
    a = d[d.site_id == "US_03"]
    assert a.n_hours[day] == 23 and a.pm25[day] < 1.3 * d[d.site_id == "US_04"].pm25[day]
    p = d[d.site_id == "US_05"].period
    assert (p[p.index < "2024-03-10"] == 0).all() and (p[p.index >= "2024-03-10"] == 1).all() and (d[d.site_id != "US_05"].period == 0).all()


def test_marks_follow_the_local_day(panel):
    out, _, _ = panel
    d = pd.read_parquet(next((out / "daily").glob("*US*")))
    a = d[d.site_id == "US_05"]
    assert (a.t640 == (a.date >= "2024-03-10")).all() and (d[d.site_id != "US_05"].t640 == 0).all()
    p = d[d.prelim > 0]
    assert list(p.site_id) == ["US_04"] and p.date.iloc[0] == T[5000].tz_convert("America/New_York").tz_localize(None).normalize()


def test_the_manifest_names_the_rules_and_holds_no_level(panel):
    out, S, _ = panel
    m = json.loads((out / "manifest.json").read_text())
    assert m["params"]["excluded_iso"] == ["IN"] and m["params"]["malfunction_screen"] is True
    assert not {"mean_pm25", "r_others", "r_cams"} & set(S.columns)
