"""The 2027 year (Amendment 11): downloads, station days, inputs. Made-up values only; no file of the year exists yet."""
import datetime as dt
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1v2_drivers as dr                                              # noqa: E402
import p1v2_io as pio                                                  # noqa: E402
import p1v2_loaders as pl                                              # noqa: E402
import p1v2_panel as pp                                                # noqa: E402
import p1v2_run as pr                                                  # noqa: E402
import p1v2_spec as sp                                                 # noqa: E402
import p1v2_year as py                                                 # noqa: E402
import test_p1v2_build as tb                                           # noqa: E402
from test_p1v2_build import panel  # noqa: E402,F401
from test_p1v2_drivers import cams, era5                               # noqa: E402

DAYS = pr.year_days("2027-04-01", "2028-03-31")


# ── which year, and when ──────────────────────────────────────────────────────────────────────
def test_the_year_follows_the_freeze_date():
    a = pr.year_days(*sp.prospective_year("2027-03-31"))
    b = pr.year_days(*sp.prospective_year(dt.date(2027, 4, 1)))
    assert (a[0], a[-1], len(a)) == (pd.Timestamp("2027-03-02"), pd.Timestamp("2028-03-31"), 396)
    assert (b[0], b[-1]) == (pd.Timestamp("2027-06-01"), pd.Timestamp("2028-06-30"))


def test_without_the_tag_there_is_no_year(monkeypatch):
    monkeypatch.setattr(pio, "FREEZE_TAG", "no-such-tag")
    with pytest.raises(pio.SealedError, match="no tag"):
        pio.frozen_on()


def test_stations_are_refused_before_registration_and_date(tmp_path, monkeypatch):
    kw = dict(panel=tmp_path, root=tmp_path / "y", days=DAYS)
    with pytest.raises(pio.SealedError, match="no valid registration"):
        py.build(**kw, registered=tmp_path / "none.json")
    monkeypatch.setattr(pio, "is_registered", lambda *a: True)
    with pytest.raises(pio.SealedError, match="closed until"):
        py.build(**kw, today=dt.date(2028, 6, 30))
    with pytest.raises(SystemExit, match="make the inputs first"):     # the CAMS check is fixed before any PM2.5 is read
        py.build(**kw, today=dt.date(2028, 7, 1))


# ── folders ───────────────────────────────────────────────────────────────────────────────────
SITES = pd.DataFrame(dict(site_id=["oaq:1", "oaq:2", "oaq:3", "aqs:9"], src=["openaq"] * 3 + ["aqs"], src_id=["1", "2", "3", "9"], city=["uc_a", "uc_a", None, "uc_a"],
                          reason=["", "grade_review", "", ""]))


def test_no_path_of_the_data_window_is_left(tmp_path):
    """Every folder and date constant of the download programs that the year's items use points at the year."""
    old = [str(pio.P1 / "raw"), str(pio.P1 / "drivers"), str(py.P1.parent / "modular")]
    with py.fetch_window(tmp_path, DAYS, SITES) as (f1, f2):
        import openaq_archive as oa
        for m in (f1, f2, oa):
            left = [k for k, v in vars(m).items() if isinstance(v, Path) and any(str(v).startswith(o) for o in old)]
            assert set(left) <= {"MOD"}, (m.__name__, left)
            assert getattr(m, "YEARS", [2027, 2028]) == [2027, 2028]
        assert str(f2.MONTHS[0]) == "2027-01" and str(f2.MONTHS[-1]) == "2028-04" and f2.GEE_FOLDER != "P1V2_DRIVERS"
        p = f1.openaq_plan()
        assert sorted(zip(p["loc"], p.year)) == [(1, 2027), (1, 2028)]
        d = [t for v in f1.cnemc_gap_days().values() for t in v]
        assert d[0] == DAYS[0] and d[-1] == DAYS[-1] + pd.Timedelta(days=1) and len(d) == len(DAYS) + 1
    for w in (py.feed(tmp_path, DAYS, "aqs"), py.input_window(tmp_path, DAYS)):
        with w:
            pass
    with py.feed(tmp_path, DAYS, "aqs"), py.input_window(tmp_path, DAYS):
        for m in (pl, pp, dr):
            left = [k for k, v in vars(m).items() if isinstance(v, Path) and any(str(v).startswith(o) for o in old)]
            assert not left, (m.__name__, left)
            assert m.W0 == DAYS[0] and m.W1 == DAYS[-1]


def test_only_the_assigned_cities_are_downloaded(tmp_path):
    pd.DataFrame(dict(site_id=["oaq:1", "oaq:2", "oaq:3"], src="openaq", src_id=["1", "2", "3"], city=["uc_a", "uc_b", None], reason=None, network="NA")).to_csv(tmp_path / "sites.csv", index=False)
    (tmp_path / "assignment.json").write_text(json.dumps(dict(cities={"uc_a": "Cn"})))
    s = py.registered_sites(tmp_path)
    assert list(s.site_id) == ["oaq:1"] and s.network.iloc[0] == "NA" and len(py.openaq_plan(s.assign(reason=""), [2027, 2028])) == 2
    assert len(py.openaq_plan(s, [2027, 2028])) == 2                      # an empty reason is read as missing


def test_settings_come_back_after_an_error(tmp_path):
    import p1v2_fetch as f1
    before = (pl.RAW, pl.W0, dr.OUT, f1.RAW, f1.cnemc_gap_days)
    with pytest.raises(RuntimeError), py.feed(tmp_path, DAYS), py.input_window(tmp_path, DAYS), py.fetch_window(tmp_path, DAYS, SITES):
        raise RuntimeError
    assert before == (pl.RAW, pl.W0, dr.OUT, f1.RAW, f1.cnemc_gap_days)
    with pytest.raises(AttributeError), py.setting((pl, dict(NOT_THERE=1))):
        pass


def test_downloads_wait_for_the_end_and_reach_the_right_program(tmp_path, monkeypatch):
    import p1v2_fetch as f1
    import p1v2_fetch2 as f2
    assert py.download_after(DAYS) == pd.Timestamp("2028-06-30") and py.download_after(pr.year_days("2027-07-01", "2028-06-30")) == pd.Timestamp("2028-09-28")
    with pytest.raises(SystemExit, match="downloads start after"):
        py.fetch("aqs", tmp_path, DAYS, SITES, False, today="2028-06-30")
    seen = []
    for m in (f1, f2):
        for k in m.FUNCS:
            monkeypatch.setitem(m.FUNCS, k, lambda dry, m=m, k=k: seen.append((m.__name__, k, dry)) or "done")
    assert py.fetch("stations", tmp_path, DAYS, SITES, True) == 0 and py.fetch("inputs", tmp_path, DAYS, SITES, False, today="2028-07-01") in (0, 3)
    assert ("p1v2_fetch", "cnemc_gap", True) in seen and ("p1v2_fetch2", "eea_meta", True) in seen and ("p1v2_fetch2", "gfas", False) in seen


def test_a_validated_round_takes_only_two_feeds_again(tmp_path):
    for s, want in (("aqs", "v"), ("eea", "v"), ("openaq", "p"), ("cnemc", "p"), ("nsw", "p")):
        with py.feed(tmp_path / "v", DAYS, s, tmp_path / "p"):
            assert pl.RAW == tmp_path / want / "raw" and pp.UNITS == tmp_path / want / "openaq" / "units"


# ── station days: the year's reader on the data window's own records gives the panel's own files ──
@pytest.fixture()
def world(panel, monkeypatch):                                         # noqa: F811
    out, S, C = panel
    (out / "assignment.json").write_text(json.dumps(dict(cities={"uc_US": "D"})))
    _, H, cams_ = tb.records()
    monkeypatch.setattr(pl, "cached_hourly", lambda s, f: H[int(f)])
    yield out, H, cams_, pd.date_range("2023-07-01", tb.W1)
    (out / "assignment.json").unlink()


def test_the_same_records_give_the_panels_own_days(world, tmp_path):
    out, H, cams_, days = world
    X, log = py.station_days(out, tmp_path, days, {"uc_US": cams_})
    a = pd.read_parquet(next((out / "daily").glob("*US*"))).sort_values(["site_id", "date"], ignore_index=True)
    b = X["uc_US"].sort_values(["site_id", "date"], ignore_index=True)
    pd.testing.assert_frame_equal(a, b[a.columns], check_dtype=False)
    assert a.period.max() == 1 and a.t640.max() == 1 and a.prelim.max() == 1
    # the records the panel refused stay out: nothing is chosen again
    assert set(log.site_id) == {f"US_{j:02d}" for j in range(10)} and (log.result == "used").all()


def test_a_station_that_fails_in_the_year_is_left_out_and_named(world, tmp_path):
    out, H, cams_, days = world
    r = np.random.default_rng(5)
    H[2] = H[2].assign(value=np.exp(2.5 + 0.5 * r.standard_normal(tb.DAY.max() + 1))[tb.DAY] + r.random(len(tb.T)))
    H[6] = H[6].iloc[:0]
    H[7] = H[7].assign(value=H[7].value * 12)
    X, log = py.station_days(out, tmp_path, days, {"uc_US": cams_})
    w = log.set_index("site_id").result
    assert (w["US_02"], w["US_06"], w["US_07"], w["US_03"]) == ("malfunction", "no_data_in_window", "level_outside_fifth_to_5x", "used")
    assert not {"US_02", "US_06", "US_07"} & set(X["uc_US"].site_id)


def test_a_city_without_any_record_has_an_empty_table(world, tmp_path):
    out, H, cams_, days = world
    for k in H:
        H[k] = H[k].iloc[:0]
    X, log = py.station_days(out, tmp_path, days, {})
    assert len(X["uc_US"]) == 0 and list(X["uc_US"].columns) == py.COLS and (log.result == "no_data_in_window").all()


def test_a_merged_record_fills_the_gaps_of_its_station(world, tmp_path):
    out, H, cams_, days = world
    f = out / "sites.csv"
    old = f.read_bytes()
    S = pd.read_csv(f, keep_default_na=False, na_values=[""])
    S.loc[S.site_id == "US_09", ["status", "reason", "merged_into"]] = ["dropped", "merged", "US_08"]
    try:
        S.to_csv(f, index=False)
        gap = (tb.T >= pd.Timestamp("2024-05-01", tz="UTC")) & (tb.T < pd.Timestamp("2024-06-01", tz="UTC"))
        H[8] = H[8][~gap].reset_index(drop=True)
        X, _ = py.station_days(out, tmp_path, days, {"uc_US": cams_})
    finally:
        f.write_bytes(old)
    d = X["uc_US"]
    assert "US_09" not in set(d.site_id) and not d.duplicated(["site_id", "date"]).any()
    own, sister = pd.read_parquet(next((out / "daily").glob("*US*"))), d[d.site_id == "US_08"].set_index("date").pm25
    nine, eight = (own[own.site_id == s].set_index("date").pm25 for s in ("US_09", "US_08"))
    assert sister["2024-05-15"] == nine["2024-05-15"] and sister["2024-04-15"] == eight["2024-04-15"]


def test_the_folder_is_complete_and_built_once(world, tmp_path, monkeypatch, capsys):
    out, H, cams_, days = world
    monkeypatch.setattr(pio, "assert_year_open", lambda *a, **k: None)
    y = tmp_path / "y"
    (y / "drivers").mkdir(parents=True)
    F = pd.DataFrame(dict(city="uc_US", date=cams_.index, cams_pm25=cams_.to_numpy()))
    for n in ("f1_daily.parquet", "f1_daily_harmonised.parquet"):
        F.to_parquet(y / "drivers" / n)
    pd.DataFrame(dict(cycle=["50R1"], start=["2023-01-01"])).to_csv(y / "cams_cycles.csv", index=False)
    m = py.build(out, y, days)
    assert m["feeds"] == "provisional" and m["stations"] == {"used": 10} and pio.sha256(y / "assignment.json") == pio.sha256(out / "assignment.json")
    assert len(pio.load_pm("uc_US", y)) and set(py.tables(y)) == {"year_panel", "year_daily", "year_harmonised"}
    with pytest.raises(SystemExit, match="built once"):
        py.build(out, y, days)
    v = tmp_path / "v"
    v.mkdir()
    m2 = py.build(out, v, days, base=y)
    assert m2["feeds"] == "validated" and len(py.tables(v)["year_daily"]) == len(F)
    said = capsys.readouterr().out
    assert "pm25" not in said and "mean" not in said                   # counts only
    F.assign(cams_pm25=1.0).to_parquet(y / "drivers" / "f1_daily.parquet")
    with pytest.raises(SystemExit, match="changed after"):
        py.tables(y)


# ── China ─────────────────────────────────────────────────────────────────────────────────────
def china(root, days, skip=(), lag=0):
    """Files as published: hour-ending stamps in China time. PM2.5 = day of the year; ozone peaks at 15:00."""
    d = root / "raw" / "cnemc_quotsoft"
    d.mkdir(parents=True)
    r = np.random.default_rng(1)
    for t in pd.date_range(days[0], days[-1] + pd.Timedelta(days=1)):
        if t in skip:
            continue
        rows = []
        for h in range(24):
            real = t + pd.Timedelta(hours=h) - pd.Timedelta(seconds=1)              # the hour that just ended
            for kind, v in (("PM2.5", 20 + real.dayofyear / 10), ("O3", 80 + 60 * np.cos((h - 15 - lag) * np.pi / 12)), ("NO2", 9.0)):
                x = [round(v + r.random(), 1) for _ in range(3)]
                rows.append([f"{t:%Y%m%d}", h, kind, *x])
        pd.DataFrame(rows, columns=["date", "hour", "type", "1A", "2A", "77X"]).to_csv(d / f"china_sites_{t:%Y%m%d}.csv", index=False, encoding="utf-8-sig")


CN = pd.DataFrame(dict(site_id=["cnemc:1A", "cnemc:2A"], src="cnemc", src_id=["1A", "2A"], lat=[30.0, 30.1], lon=[110.0, 110.1], city="uc_CN", reason=""))


def test_chinese_days_from_the_daily_files(tmp_path, capsys):
    days = pd.date_range("2027-03-25", "2027-04-20")
    china(tmp_path, days, skip=[pd.Timestamp("2027-04-10")])
    with py.feed(tmp_path, days, "cnemc"):
        D = py.china_daily(tmp_path, days, CN)
        assert (tmp_path / "cache" / "cnemc_stations.parquet").exists()
    assert "1 days without a file" in capsys.readouterr().out
    assert set(D.site_id) == {"cnemc:1A", "cnemc:2A"}                    # a station the panel does not know is left out
    d = D[D.site_id == "cnemc:1A"].set_index("date")
    assert (d.n_hours[["2027-03-31", "2027-04-20"]] == 24).all()          # the month's and the year's last hour are stamped the next day
    for t in ("2027-03-31", "2027-04-01", "2027-04-20"):
        assert d.pm25[t] == pytest.approx(20 + pd.Timestamp(t).dayofyear / 10 + 0.5, abs=0.3)
    assert not d.complete.get(pd.Timestamp("2027-04-10"), False)


def test_a_changed_clock_in_the_chinese_files_stops_the_build(tmp_path):
    days = pd.date_range("2027-04-01", "2027-04-12")
    china(tmp_path, days, lag=8)
    with py.feed(tmp_path, days, "cnemc"), pytest.raises(ValueError, match="clock"):
        py.china_daily(tmp_path, days, CN)


# ── inputs ────────────────────────────────────────────────────────────────────────────────────
def overlap_zip(path, t0, runs, field, tmp):
    nc = pytest.importorskip("netCDF4")
    la, lo = np.arange(70, -48.2, -0.4), np.arange(-180, 180, 0.4)
    with nc.Dataset(tmp / "a.nc", "w") as d:
        for k, n in dict(forecast_period=4, forecast_reference_time=runs, latitude=len(la), longitude=len(lo)).items():
            d.createDimension(k, n)
        d.createVariable("latitude", "f8", ("latitude",))[:] = la
        d.createVariable("longitude", "f8", ("longitude",))[:] = lo
        t = np.array([[(t0 + pd.Timedelta(hours=12 * r + 3 * s)).timestamp() for s in range(4)] for r in range(runs)])
        d.createVariable("valid_time", "i8", ("forecast_reference_time", "forecast_period"))[:] = t
        v = d.createVariable("pm2p5", "f4", ("forecast_period", "forecast_reference_time", "latitude", "longitude"), zlib=True)
        v.units = "kg m**-3"
        v[:] = field(la, lo, t.T)
    with zipfile.ZipFile(path, "w") as z:
        z.write(tmp / "a.nc", "data_sfc.nc")


def test_the_overlap_is_read_at_the_right_cell_and_hour(tmp_path):
    t0 = pd.Timestamp("2025-06-01", tz="UTC")
    C = pd.DataFrame(dict(lat=[47.07, -33.9], lon=[15.43, 179.95]), index=pd.Index(["a", "b"], name="cand_id"))
    hour = lambda t: (t - t0.timestamp()) / 3600                                                               # noqa: E731
    overlap_zip(tmp_path / "x.zip", t0, 4, lambda la, lo, t: 1e-9 * (la[None, None, :, None] + 1000 + lo[None, None, None, :] / 1000 + 10 * hour(t)[:, :, None, None]), tmp_path)
    x = py.overlap_series([tmp_path / "x.zip"], C).set_index(["cand_id", "t_ms"]).v50
    for c, la, lo in (("a", 47.2, 15.6), ("b", -34.0, -180.0)):
        for h in (0, 3, 15, 45):
            v = x[(c, int((t0.timestamp() + 3600 * h) * 1000))]
            assert v == pytest.approx(1000 + la + 10 * h, abs=0.45), (c, h)
    assert len(x) == 2 * 16 and not x.index.duplicated().any()


def test_ratio_is_a_median_over_cities_on_shared_stamps():
    t = pd.date_range("2025-06-01", "2026-05-11 21:00", freq="3h")
    ms = (t - pd.Timestamp("1970-01-01")) // pd.Timedelta(milliseconds=1)
    f = dict(a=1.2, b=1.3, c=5.0, d=0.8)                                 # d: alone in its region
    old = pd.concat([pd.DataFrame(dict(cand_id=c, t_ms=ms, v49=10.0)) for c in f])
    new = pd.concat([pd.DataFrame(dict(cand_id=c, t_ms=ms, v50=10.0 * k * np.where(t.month == 1, 2, 1))) for c, k in f.items()])
    new = new[~((new.cand_id == "b") & (new.t_ms > ms[len(ms) // 2]))]
    R = py.cycle_ratio(new, old, pd.Series(dict(a="X", b="X", c="X", d="Y"))).set_index(["region", "month"])
    assert R.ratio[("X", 7)] == pytest.approx(1.3) and not R.all_cities[("X", 7)] and R.all_cities[("Y", 7)]
    assert R.ratio[("Y", 7)] == pytest.approx(1.25) and R.cities[("Y", 7)] == 1
    assert R.ratio[("X", 1)] == R.ratio[("Y", 1)] == pytest.approx(2 * 1.2)   # b is gone in January: two cities are too few, all three give 1.2
    with pytest.raises(ValueError, match="lacks calendar months"):
        py.cycle_ratio(new[new.t_ms < ms[800]], old, pd.Series(dict(a="X", b="X", c="X", d="Y")))


def test_the_input_tables_of_the_year(tmp_path, monkeypatch):
    """From raw exports to both tables, through the worker processes: cycle held at 49R1, second table divided by the ratio."""
    days = pd.date_range("2027-04-01", "2027-05-10")
    n = len(days) + 34
    C = pd.DataFrame(dict(city=["uc_1"], iso=["AT"], tz=["Europe/Vienna"], lat=[48.0], lon=[16.0], tag=["ucdb"]), index=pd.Index(["b"], name="cand_id"))
    monkeypatch.setattr(dr, "cities", lambda: C)
    for s, x in (("cams_nrt", cams("b", "2027-02-26", n + 1, 20e-9)), ("era5", era5("b", "2027-02-26", n + 1, u_component_of_wind_10m=2.0))):
        (tmp_path / "drivers" / "ucdb" / s / "raw").mkdir(parents=True)
        x.to_csv(tmp_path / "drivers" / "ucdb" / s / "raw" / "2027Q1.csv", index=False)
    monkeypatch.setattr(dr, "check", lambda F: None)                      # no fire file here
    monkeypatch.setattr(dr, "fire_daily", lambda parts: pd.DataFrame(0.0, index=dr.on_calendar(pd.DataFrame(index=pd.MultiIndex.from_tuples([("b", days[0])], names=dr.KEYS))).index,
                                                                     columns=["gfas_pm25_100km_d0", "gfas_pm25_100km_d1", "gfas_pm25_300km_d0", "gfas_pm25_300km_d1"]))
    R = pd.DataFrame([dict(region="Western Europe", month=m, ratio=1.25 if m == 4 else 2.0) for m in range(1, 13)])
    was = set(dr.P1.glob("drivers/_f1_parts/*2027*"))
    py.inputs(tmp_path, days, workers=1, ratio=R)
    a, b = (pd.read_parquet(tmp_path / "drivers" / f"{n}.parquet").set_index("date") for n in ("f1_daily", "f1_daily_harmonised"))
    assert list(a.index) == list(days) and (a.cams_cycle == 1).all() and (a.gfas_version == 1).all() and (a.tz == "Europe/Vienna").all()
    np.testing.assert_allclose(a.cams_pm25, 20)
    np.testing.assert_allclose(b.cams_pm25, np.where(days.month == 4, 16.0, 10.0))
    assert b.cams_pm25_3d["2027-05-01"] == pytest.approx((16 + 16 + 10) / 3) and b.cams_pm25_max["2027-05-05"] == pytest.approx(10)
    assert a.fireworks.notna().all() and a.holiday["2027-05-01"] == 1 and a.era5_ws10.eq(2).all()
    pd.testing.assert_frame_equal(a.drop(columns=[c for c in a if c.startswith("cams_pm25")]), b.drop(columns=[c for c in b if c.startswith("cams_pm25")]))
    assert (tmp_path / "drivers" / "_f1_parts").exists() and set(dr.P1.glob("drivers/_f1_parts/*2027*")) == was
