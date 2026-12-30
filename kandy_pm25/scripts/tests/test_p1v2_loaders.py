"""Station loaders (clocks, formats), siting rule D6, UCDB city unit. Synthetic rows only."""
import numpy as np
import pandas as pd
import pytest

import p1v2_loaders as pl
import p1v2_panel as pp
import p1v2_siting as ps

T = lambda s: pd.Timestamp(s, tz="UTC")                                                      # noqa: E731


def test_window_equals_panel_window():
    assert (pl.W0, pl.W1) == (pp.W0, pp.W1)


def test_aqs_gmt_hour_beginning_one_site_per_poc():
    d = pd.DataFrame({"State Code": ["06", "06", "80"], "County Code": ["037"] * 3, "Site Num": ["1103"] * 3,
                      "Parameter Code": ["88101"] * 3, "POC": ["3", "4", "1"], "Latitude": ["34.07"] * 3,
                      "Longitude": ["-118.23"] * 3, "Date GMT": ["2024-01-01"] * 3, "Time GMT": ["08:00"] * 3,
                      "Sample Measurement": ["12.5", "13", "9"]})
    s, h = pl.aqs_frame(d, {"06-037-1103": "traffic"})
    assert list(s.site_id) == ["aqs:06-037-1103-3", "aqs:06-037-1103-4"]            # Mexico (80) skipped
    assert set(s.iso) == {"US"} and set(s.siting_class) == {"traffic"}
    assert h.t_utc.iloc[0] == T("2024-01-01 08:00") and pl.HOUR_ENDING["aqs"] is False


def test_hours_from_a_t640_and_hours_not_validated_are_marked():
    d = pd.DataFrame({"State Code": "06", "County Code": "037", "Site Num": "1103", "Parameter Code": "88101", "POC": "3", "Latitude": "34.07",
                      "Longitude": "-118.23", "Date GMT": "2024-01-01", "Time GMT": ["08:00", "09:00", "10:00"], "Sample Measurement": ["1", "2", "3"],
                      "Method Code": ["170", "238", "736"]})
    assert list(pl.aqs_frame(d)[1].flag) == [0, pl.T640, pl.T640]
    assert [pl.eea_frame(_eea(Verification=[v]), "x").flag.iloc[0] for v in (1, 2, 3)] == [0, pl.PRELIM, pl.PRELIM]


@pytest.mark.skipif(not (pl.RAW / "aqs" / "aqs_monitors.zip").exists(), reason="no AQS monitor list")
def test_the_t640_codes_are_all_codes_of_that_name():
    m = pd.read_csv(pl.RAW / "aqs" / "aqs_monitors.zip", dtype=str, usecols=["Parameter Code", "Last Method Code", "Last Method"])
    m = m[m["Parameter Code"] == "88101"]
    t = m["Last Method"].fillna("").str.contains("T640")
    assert set(m["Last Method Code"][t]) == set(pl.T640_CODES) and not m["Last Method Code"][~t].isin(pl.T640_CODES).any()


def test_aqs_class():
    m = pd.DataFrame({"State Code": ["01"] * 4, "County Code": ["1"] * 4, "Site Number": ["a", "b", "b", "c"],
                      "Networks": ["NEAR ROAD", None, None, None], "Measurement Scale": [None, None, None, "NEIGHBORHOOD"],
                      "Monitoring Objective": ["POPULATION EXPOSURE", "SOURCE ORIENTED", "SOURCE ORIENTED", None]})
    assert pl.aqs_class(m) == {"01-1-a": "traffic", "01-1-b": "industrial", "01-1-c": "background"}


def _eea(**k):
    d = dict(End=pd.to_datetime(["2024-07-01 01:00"]), Value=[7.0], Unit=["ug.m-3"], AggType=["hour"], Validity=[1], Verification=[1])
    return pd.DataFrame({**d, **k})


def test_eea_fixed_utc_plus_one_in_summer():
    h = pl.eea_frame(_eea(), "eea:DE/x")
    assert h.t_utc.iloc[0] == T("2024-07-01 00:00") and pl.HOUR_ENDING["eea"] is True       # no DST shift


@pytest.mark.parametrize("bad", [dict(Validity=[-1]), dict(AggType=["day"]), dict(Unit=["mg.m-3"])])
def test_eea_drops_invalid_daily_and_other_units(bad):
    assert pl.eea_frame(_eea(**bad), "x").empty


def test_eea_code_needs_the_right_country():
    info = {"DEBB007": [52.0, 13.0, None]}
    assert pl.eea_code("DE", "SPO.DE_DEBB007_PM2_dataGroup1", {}, info) == "DEBB007"
    assert pl.eea_code("AT", "SPO.DE_DEBB007_PM2_dataGroup1", {}, info) is None


def test_monitorar_offsets_status_and_agency():
    base = dict(cd_normalizado="MP2,5", st_situacao="VA", nu_latitude="-22.9", nu_longitude="-43.2",
                nu_concentracao="10", dh_medicao="2024-01-10 00:30:00")
    d = pd.DataFrame([{**base, "no_fonte_dados": "PCRJ/SMAC", "id_estacao": "1", "sg_uf": "RJ"},
                      {**base, "no_fonte_dados": "X", "id_estacao": "2", "sg_uf": "AM"},
                      {**base, "no_fonte_dados": "X", "id_estacao": "3", "sg_uf": "RJ", "st_situacao": "IN"}])
    s, h = pl.monitorar_frame(d)
    assert list(s.provider) == ["Rio City Hall", "MonitorAr: X"]
    assert list(h.t_utc) == [T("2024-01-10 03:30"), T("2024-01-10 04:30")]
    assert pp.provider_family("MonitorAr: X", "BR") == (None, "not_in_allow_list")


def test_nsw_hour_one_ends_at_one_standard_time():
    s, h = pl.nsw_frame([dict(Site_Id=39, Date="2024-01-15", Hour=1, Value=5.0),
                         dict(Site_Id=39, Date="2024-01-15", Hour=24, Value=None)], {39: (-33.9, 151.2)})
    assert list(h.t_utc) == [T("2024-01-14 15:00")] and s.lat.iloc[0] == -33.9


def test_simat_bare_date_is_midnight():
    cat = pd.DataFrame(dict(cve_estac=["MER"], latitud=[19.42], longitud=[-99.12]))
    d = pd.DataFrame(dict(date=["2024-01-01 23:00", "2024-01-02"], id_station="MER", id_parameter="PM2.5",
                          value=["20", "21"], unit="2"))
    assert list(pl.simat_frame(d, cat)[1].t_utc) == [T("2024-01-02 05:00"), T("2024-01-02 06:00")]


def test_rmcab_24h_and_summary_rows():
    st = dict(stationId=6, location=dict(latitude=4.6, longitude=-74.1))
    _, h = pl.rmcab_frame([dict(datetime="31-12-2023 24:00", S_1="8"), dict(datetime="Summary:", S_1="9")], st)
    assert list(h.t_utc) == [T("2024-01-01 05:00")]


def test_hour_ending_midnight_belongs_to_the_day_before():
    """A direct feed's last hour (stamped 24:00) must land on the day it measured."""
    _, h = pl.rmcab_frame([dict(datetime=f"10-01-2024 {i:02d}:00", S_1=str(8 + i / 10)) for i in range(1, 25)],
                          dict(stationId=6, location=dict(latitude=4.6, longitude=-74.1)))
    d, _ = pp.hourly_to_daily(h, "America/Bogota", False, hour_ending=pl.HOUR_ENDING["rmcab"])
    assert len(d) == 1 and str(d.date.iloc[0])[:10] == "2024-01-10" and d.n_hours.iloc[0] == 24


def test_replaced_by_direct():
    o = pd.DataFrame(dict(family=["AirNow", "AirNow", "EEA", "UK"], iso=["US", "CA", "ES", "GB"]))
    assert list(pl.replaced_by_direct(o, ["aqs", "eea"])) == [True, False, True, False]
    assert not pl.replaced_by_direct(o, ["cnemc"]).any()


def test_cache_round_trip_and_stale_signature(tmp_path, monkeypatch):
    monkeypatch.setattr(pl, "RAW", tmp_path / "raw")
    monkeypatch.setattr(pl, "CACHE", tmp_path / "cache")
    (tmp_path / "raw" / "nsw").mkdir(parents=True)
    fr = pl.nsw_frame([dict(Site_Id=39, Date="2024-01-15", Hour=h, Value=float(h)) for h in (2, 1, 1)], {39: (-33.9, 151.2)})
    fr[1]["flag"] = np.int8([1, 0, 0])                                                     # hours 2, 1, 1
    monkeypatch.setitem(pl.READERS, "nsw", lambda: iter([fr]))
    pl.build_cache("nsw")
    s = pl.cached_sites("nsw")
    h = pl.cached_hourly("nsw", s.file.iloc[0])
    assert list(h.t_utc) == [T("2024-01-14 15:00"), T("2024-01-14 16:00")] and list(h.value) == [1.0, 2.0] and list(h.flag) == [0, 1]
    (tmp_path / "raw" / "nsw" / "new.json.gz").write_bytes(b"x")
    with pytest.raises(SystemExit):
        pl.cached_sites("nsw")


# ── siting ────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("m,want", [((29, 0, 0, 99), "traffic"), ((60, 401, 0.9, 1), "traffic"),
                                    ((60, 0, 0.51, 99), "industrial"), ((60, 0, 0, 0.5), "background"),
                                    ((30, 400, 0.50, 3.1), "background")])
def test_derive_thresholds(m, want):
    assert ps.derive(*m) == want


def test_site_metrics_geometry():
    import geopandas as gpd
    from shapely.geometry import LineString, box
    k = 111320.0                                                                    # equator: 1 degree = 111.32 km
    layer = gpd.GeoDataFrame(dict(kind=["road", "road", "industrial"], highway=["primary", "secondary", None]),
                             geometry=[LineString([(-0.01, 30 / k), (0.01, 30 / k)]),
                                       LineString([(-0.01, 5 / k), (0.01, 5 / k)]), box(0, -0.01, 0.01, 0.01)], crs=4326)
    m = ps.site_metrics(pd.DataFrame(dict(lat=[0.0], lon=[0.0])), layer,
                        pd.DataFrame(dict(latitude=[0.0], longitude=[0.09]))).iloc[0]
    assert m.near_road_m == pytest.approx(30, abs=0.1)                              # the secondary road is ignored
    assert m.road_len_m == pytest.approx(2 * np.sqrt(100 ** 2 - 30 ** 2), rel=0.01)
    assert m.ind_share == pytest.approx(0.5, abs=0.01) and m.plant_km == pytest.approx(10.0, abs=0.05)


def _panel(n_bg):
    rows = [dict(city=c, network="A|XX" if c < 8 else "B|YY", **{"class": k})
            for c in range(10) for k in ["background"] * n_bg[c] + ["traffic", "industrial"]]
    return pd.DataFrame(rows)


def test_d6_shares_and_membership():
    ok = lambda truth, draws: len(truth) >= 3                                                 # noqa: E731
    r = ps.d6(_panel([4] * 10), ok)
    assert r["primary"] == "background" and r["city_share"] == 1
    s = r["sites"]
    assert not s[s["class"] == "industrial"][["in_truth", "in_draws"]].any().any()
    t = s[s["class"] == "traffic"]
    assert t.in_draws.all() and not t.in_truth.any()
    assert ps.d6(_panel([1, 1] + [4] * 8), ok)["primary"] == "background"                     # exactly 80 % of cities
    assert ps.d6(_panel([1, 1, 1] + [4] * 7), ok)["primary"] == "all_sites"
    assert ps.d6(_panel([4] * 8 + [1, 1]), ok)["primary"] == "all_sites"                      # one of two networks lost


def test_kappa():
    a = pd.Series(["x", "x", "y", "y"])
    assert ps.kappa(a, a) == 1 and ps.kappa(a, pd.Series(["x", "y", "x", "y"])) == 0


def test_ucdb_city_unit(tmp_path):
    import geopandas as gpd
    from shapely.geometry import box
    f = tmp_path / "u.gpkg"
    gpd.GeoDataFrame(dict(ID_UC_G0=[7, 9]), geometry=[box(0, 0, .1, .1), box(.13, 0, .2, .1)], crs=4326).to_file(f)
    s = pd.DataFrame(dict(lat=[.05, .05, .05, .05], lon=[.05, .117, .112, .24]))        # in, nearer 9, nearer 7, outside
    c, t = pp.ucdb_cities(s, f)
    assert list(c[:3]) == ["uc_7", "uc_9", "uc_7"] and pd.isna(c[3])
    assert t.set_index("city").diameter_km["uc_7"] == pytest.approx(15.7, abs=0.1)
