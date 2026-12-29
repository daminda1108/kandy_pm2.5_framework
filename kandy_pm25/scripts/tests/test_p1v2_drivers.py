"""Daily inputs of the free estimate (plan 5.1): known answers on made-up exports, then the trial table if present."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1v2_drivers as dr                                              # noqa: E402
import p1v2_fetch2 as f2                                               # noqa: E402
import p1v2_free as fr                                                 # noqa: E402

TZ = {"a": "Asia/Shanghai", "b": "Europe/Vienna"}


def ms(t):
    return (pd.DatetimeIndex(t).tz_localize("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(milliseconds=1)


def era5(cand="a", start="2024-03-01", days=4, **kw):
    t = pd.date_range(start, periods=24 * days, freq="h")
    v = dict(boundary_layer_height=500., temperature_2m=293.15, dewpoint_temperature_2m=283.15, u_component_of_wind_10m=0.,
             v_component_of_wind_10m=0., total_precipitation=0., surface_solar_radiation_downwards=0., mean_sea_level_pressure=1e5)
    v.update(kw)
    X = pd.DataFrame({f"{k}_ws": np.broadcast_to(x, len(t)) * 7.0 for k, x in v.items()})
    return X.assign(w=7.0, cand_id=cand, t_ms=ms(t))


def cams(cand="a", start="2024-04-01", days=4, pm=20e-9):
    t = pd.date_range(start, periods=8 * days, freq="3h")
    X = pd.DataFrame({f"{b}_ws": np.broadcast_to(pm if "particulate" in b else 0.2, len(t)) * 3.0 for b in dr.CAMS.values()})
    return X.assign(w=3.0, cand_id=cand, t_ms=ms(t), fh=t.hour % 12, kind="uc")


def day(D, c, d):
    return D.loc[(c, pd.Timestamp(d))]


def test_columns_are_the_daily_part_of_the_frozen_list():
    import p1v2_static as ps
    assert dr.COLS + ps.COLS == fr.FEATURES


def test_speed_is_the_mean_of_hourly_speeds_and_humidity_is_magnus():
    u = np.tile([3.0, -3.0], 48)
    D = dr.era5_daily(dr.era5_partial(era5(u_component_of_wind_10m=u, v_component_of_wind_10m=4.0), TZ), TZ)
    r = day(D, "a", "2024-03-02")
    assert r.era5_ws10 == pytest.approx(5.0) and r.era5_u10 == pytest.approx(0) and r.era5_v10 == pytest.approx(4.0)
    assert r.era5_rh == pytest.approx(52.5, abs=0.3)                    # 20 C, dew point 10 C
    assert dr.rh_percent(280.0, 280.1) == 100.0


def test_rain_belongs_to_the_hour_that_ends_at_the_stamp():
    t = pd.date_range("2024-03-01", periods=96, freq="h")
    tp = np.where(t == "2024-03-02 16:00", 0.012, 0.0)                  # 16 UTC = midnight in China: rain fell on 2 March
    D = dr.era5_daily(dr.era5_partial(era5(total_precipitation=tp), TZ), TZ)
    assert day(D, "a", "2024-03-02").era5_tp == pytest.approx(12.0) and day(D, "a", "2024-03-03").era5_tp == 0


def test_night_mixing_height_uses_local_midnight_to_six():
    t = pd.date_range("2024-03-01", periods=96, freq="h").tz_localize("UTC").tz_convert("Asia/Shanghai")
    h = np.where(t.hour < 6, 80.0, np.where(t.hour == 7, 10.0, 900.0))
    r = day(dr.era5_daily(dr.era5_partial(era5(boundary_layer_height=h), TZ), TZ), "a", "2024-03-03")
    assert r.era5_blh_min_night == 80.0


@pytest.mark.parametrize("d, n", [("2024-03-31", 23), ("2024-10-27", 25), ("2024-06-01", 24)])
def test_days_with_clock_changes(d, n):
    a = pd.Timestamp(d) - pd.Timedelta(days=2)
    P = dr.era5_partial(era5("b", a, 5), TZ)
    assert P.loc[("b", pd.Timestamp(d)), "t2m__n"] == n
    assert day(dr.era5_daily(P, TZ), "b", d).era5_t2m == pytest.approx(293.15)


def test_a_day_needs_three_quarters_of_its_hours():
    X = era5()
    loc = pd.to_datetime(X.t_ms, unit="ms") + pd.Timedelta(hours=8)
    for keep, ok in ((18, True), (17, False)):
        Y = X[(loc.dt.normalize() != pd.Timestamp("2024-03-03")) | (loc.dt.hour < keep)]
        r = day(dr.era5_daily(dr.era5_partial(Y, TZ), TZ), "a", "2024-03-03")
        assert np.isfinite(r.era5_t2m) == ok


def test_a_day_split_over_two_files_and_a_repeated_row():
    X = era5()
    whole = dr.era5_daily(dr.combine([dr.era5_partial(X, TZ)]), TZ)
    split = dr.era5_daily(dr.combine([dr.era5_partial(pd.concat([X[:40], X[:5]]), TZ), dr.era5_partial(X[40:], TZ)]), TZ)
    pd.testing.assert_frame_equal(whole, split)
    with pytest.raises(ValueError, match="more values"):
        dr.era5_daily(dr.combine([dr.era5_partial(X, TZ)] * 2), TZ)


def test_day_before_is_the_calendar_day_before():
    t = np.repeat([290.0, 291.0, 299.0, 295.0, 296.0], 24)
    X = era5(days=5, temperature_2m=t)
    X = X[~X.t_ms.between(ms(["2024-03-02 16:00"])[0], ms(["2024-03-03 15:00"])[0])]     # 3 March, Beijing time, is absent
    D = dr.era5_daily(dr.era5_partial(X, TZ), TZ)
    assert np.isnan(day(D, "a", "2024-03-03").era5_t2m) and np.isnan(day(D, "a", "2024-03-04").era5_dt2m_24h)


def test_cams_units_maximum_and_trailing_means():
    pm = np.repeat(np.arange(1.0, 41.0), 8) * 1e-9
    X = cams("b", "2024-04-01", 40, pm)
    X = X.assign(t_ms=X.t_ms - 2 * 3_600_000)                           # Vienna summer time: steps start at local midnight
    D = dr.cams_daily(dr.cams_partial(X, TZ), TZ)
    r = day(D, "b", "2024-05-05")                                       # day 35
    assert r.cams_pm25 == pytest.approx(35) and r.cams_pm25_max == pytest.approx(35) and r.cams_pm25_3d == pytest.approx(34)
    assert r.cams_pm25_r30 == pytest.approx(35 / np.arange(6, 36).mean()) and r.cams_aod == pytest.approx(0.2)
    assert np.isnan(day(D, "b", "2024-04-19").cams_pm25_r30) and np.isfinite(day(D, "b", "2024-04-20").cams_pm25_r30)


def test_old_cams_runs_are_refused():
    with pytest.raises(ValueError, match="12 h"):
        dr.cams_partial(cams().assign(fh=15), TZ)


def test_the_faulty_week_is_missing_and_its_neighbours_are_kept():
    D = dr.cams_daily(dr.cams_partial(cams("b", "2024-01-10", 60), TZ), TZ).loc["b"]
    gone = D.cams_pm25["2024-02-10":"2024-03-01"].isna()
    assert list(gone.index[gone]) == list(pd.date_range("2024-02-17", "2024-02-23"))
    assert D[D.cams_pm25.notna()].cams_pm25_3d.notna().all()            # else the first days after it lose an input


def frame(n=60, days=80):
    d = pd.date_range("2024-06-01", periods=days)
    F = pd.MultiIndex.from_product([[f"c{i}" for i in range(n)], d], names=["city", "date"]).to_frame(index=False)
    ok = dict(cams_pm25=10., cams_pm25_max=12., cams_aod=.2, era5_blh_mean=400., era5_t2m=290., era5_rh=60., era5_ws10=3., era5_u10=1.,
              era5_v10=1., era5_tp=0., era5_ssrd=100., era5_msl=1e5, gfas_pm25_300km_d0=0.)
    return F.assign(**ok)


def test_ranges_catch_wrong_units_and_a_new_collapse():
    F = frame()
    dr.check_ranges(F)
    for c, v in (("era5_t2m", 17.0), ("era5_msl", 1013.0), ("cams_pm25_max", 9.0), ("era5_ws10", 1.0)):
        with pytest.raises(ValueError):
            dr.check_ranges(F.assign(**{c: v}))
    with pytest.raises(ValueError, match="2024-07-10"):
        dr.check_ranges(F.assign(cams_aod=F.cams_aod.where(F.date != "2024-07-10", 0.01)))


# -- fire --------------------------------------------------------------------------------------
GLAT, GLON = np.arange(69.95, -48, -0.1), np.arange(-179.95, 180, 0.1)


def test_circles_have_the_right_area_and_cross_the_date_line():
    W = dr.circle_matrix([10.0, 60.0, 10.0], [20.0, 20.0, 179.9], GLAT, GLON)
    a = np.asarray(W.sum(1)).ravel().reshape(3, 2) / 1e6
    np.testing.assert_allclose(a, np.tile([np.pi * 1e4, np.pi * 9e4], (3, 1)), rtol=0.01)
    with pytest.raises(ValueError, match="leaves"):
        dr.circle_matrix([68.0], [20.0], GLAT, GLON)


def test_fire_file_day_unit_and_lag(tmp_path, monkeypatch):
    nc = pytest.importorskip("netCDF4")
    monkeypatch.setattr(dr, "CACHE", tmp_path / "c")
    with nc.Dataset(tmp_path / "f.nc", "w") as d:
        for k, v in dict(valid_time=[0, 1, 2], latitude=GLAT, longitude=GLON).items():
            d.createDimension(k, len(v))
            d.createVariable(k, "f8", (k,))[:] = v
        d["valid_time"].units = "days since 2024-07-02"
        v = d.createVariable("pm2p5fire", "f4", ("valid_time", "latitude", "longitude"), zlib=True)
        v.units = "kg m**-2 s**-1"
        x = np.zeros((3, len(GLAT), len(GLON)), "f4")
        i, j = np.argmin(abs(GLAT - 10.05)), np.argmin(abs(GLON - 20.05))
        x[1, i, j], x[1, i + 15, j] = 1e-6, 1e-6                        # stamped 3 July: burnt on 2 July; second one 167 km off
        v[:] = x
    C = pd.DataFrame(dict(lat=[10.0], lon=[20.0]), index=pd.Index(["a"], name="cand_id"))
    P = dr.fire_file((str(tmp_path / "f.nc"), C))
    D = dr.fire_daily([P, P]).loc["a"]
    t = 1e-6 * (0.1 * 111.195e3) ** 2 * np.cos(np.radians(10.05)) * 86400 / 1000
    assert D.gfas_pm25_100km_d0["2024-07-02"] == pytest.approx(t, rel=1e-3)
    assert D.gfas_pm25_300km_d0["2024-07-02"] == pytest.approx(2 * t, rel=0.01)
    assert D.gfas_pm25_100km_d1["2024-07-03"] == pytest.approx(t, rel=1e-3) and D.gfas_pm25_100km_d0["2024-07-01"] == 0


# -- calendar ----------------------------------------------------------------------------------
def test_calendar():
    fw = pd.DataFrame(dict(iso2=["CN", "*"], date=["2024-02-10", "2023-12-31"]))
    K = dr.calendar(["CN", "DE"], fw).set_index(["iso", "date"])
    g = {(i, d): K.loc[(i, pd.Timestamp(d))] for i, d in (("CN", "2024-02-10"), ("DE", "2023-12-31"), ("DE", "2024-12-25"),
                                                          ("CN", "2024-02-17"), ("CN", "2024-02-04"), ("DE", "2024-02-04"))}
    assert g["CN", "2024-02-10"].fireworks == 1 and g["CN", "2024-02-10"].holiday == 1 and g["DE", "2023-12-31"].fireworks == 1
    assert g["DE", "2024-12-25"].holiday == 1 and g["DE", "2024-02-04"].weekend == 1 and g["DE", "2024-02-04"].dow == 6
    assert g["CN", "2024-02-04"].weekend == 0                           # a make-up working Sunday before the New Year week
    assert K.loc[("DE", pd.Timestamp("2024-01-01"))].doy_cos == 1.0
    with pytest.raises(ValueError, match="fireworks"):
        dr.calendar(["FR"], fw[fw.iso2 != "*"])                           # a list without the rows for every country
    assert dr.calendar(["FR"], fw).set_index("date").fireworks.loc["2023-12-31"] == 1


def test_missing_days_are_reported_and_stop_the_final_build():
    F = frame(5, 40).assign(gfas_pm25_300km_d1=0.0)
    F = F.assign(**{c: 0.0 for c in dr.COLS if c not in F})
    dr.check(F)
    F.loc[(F.city == "c1") & (F.date < "2024-06-20"), "era5_t2m"] = np.nan
    assert dr.coverage(F)["era5"]["cities_with_other_gaps"] == {"c1": 19}
    with pytest.raises(ValueError, match="era5"):
        dr.check(F)
    F.loc[F.date < "2024-06-20", "cams_pm25"] = np.nan
    with pytest.raises(ValueError, match="cams: 19 days"):
        dr.check(F)


def test_night_aggregation_uses_the_panels_clock(monkeypatch):
    monkeypatch.setattr(f2, "centres", lambda: pd.DataFrame(dict(cand_id=["u", "v"], iso=["CN", "AT"])))
    rows = [dict(cand_id="u", lat=43.8, lon=87.6), dict(cand_id="v", lat=48.2, lon=16.4)]
    assert f2._tz_map(rows) == {"u": "Asia/Shanghai", "v": "Europe/Vienna"}
