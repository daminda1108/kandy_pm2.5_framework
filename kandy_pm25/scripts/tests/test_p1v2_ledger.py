"""Freshness ledger: what counts as evidence, ID schemes, both readings."""
import pandas as pd
import pytest

import p1v2_ledger as L


@pytest.mark.parametrize("cols", [["city", "rmse_Bud1"], ["city", "pm25_mean"], ["slug", "spatial_signal"], ["city", "r"],
                                  ["city", "th_M"], ["city", "k1"], ["cluster", "E3k3_minus_GHAP"], ["city", "obs", "F1"],
                                  ["city", "first_two_daily"], ["city", "pm"]])
def test_statistics_are_seen(cols):
    assert L.is_stat(cols)


@pytest.mark.parametrize("cols", [["station_id", "datetime_utc", "pm25", "lat", "lon"], ["city", "date", "aod"],
                                  ["city", "road_major_50", "built_100"], ["city", "ssr_j_m2"], ["city", "est_loss"],
                                  ["id", "level", "lat"], ["city", "donor", "d_km"]])
def test_raw_and_driver_tables_are_not(cols):
    assert not L.is_stat(cols)


def test_scan_resolves_ids_keeps_schemes_apart_and_lists_the_rest(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "named_places", lambda: {"kathmandu": (27.7, 85.32)})
    r = tmp_path / "modular"
    for d in ("spatial_curve", "ladder_v2"):
        (r / d).mkdir(parents=True)
    pd.DataFrame(dict(cluster=[5], lat=[10.0], lon=[20.0])).to_csv(r / "openaq_manifest.csv", index=False)
    pd.DataFrame(dict(cluster=[5], lat=[-30.0], lon=[60.0])).to_csv(r / "spatial_curve" / "frame.csv", index=False)
    pd.DataFrame(dict(city=[5, 99], rmse_Bud1=[1, 2])).to_csv(r / "ladder_v2" / "p.csv", index=False)
    pd.DataFrame(dict(cluster=["5"], rho=[.1])).to_csv(r / "spatial_curve" / "s.csv", index=False)
    pd.DataFrame(dict(city=["px_AT_+047.07_+0015.43", "Kathmandu Valley"], mse=[1, 2])).to_csv(r / "x.csv", index=False)
    ev, un, lg = L.scan(roots=[(tmp_path, "")], out=tmp_path / "out")
    assert {(a, b) for a, b in zip(ev.lat, ev.lon)} == {(10, 20), (-30, 60), (47.07, 15.43), (27.7, 85.32)}
    assert list(un.id) == ["99"]


def test_missing_root_stops(tmp_path):
    with pytest.raises(SystemExit):
        L.scan(roots=[(tmp_path / "gone", "")], out=tmp_path)


def test_match_forces_whole_network_and_gives_both_readings():
    c = pd.DataFrame(dict(city=list("abcdefgh"), network=["A"] * 2 + ["B"] * 5 + ["C"], lat=range(0, 40, 5), lon=0.0))
    ev = pd.DataFrame(dict(kind=["stat", "stat", "qc"], lat=[0.1, 10.0, 35.0], lon=[0.0] * 3, files=["f"] * 3))
    cc, n = L.match(c, ev)
    n = n.set_index("network")
    assert list(n.status_qc_ok) == ["forced_D", "fallback", "untouched"]              # 1/2, 1/5 (= 20 %), 0/1
    assert list(n.fresh_qc_ok) == [0, 4, 1]
    assert n.status_strict["C"] == "forced_D" and L.kind("p1v2/panel_proxy/city_sites.csv") == "qc"
