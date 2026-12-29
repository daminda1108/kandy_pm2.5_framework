"""Static inputs of the free estimate (plan 5.1): each definition on a case with a known answer, then the real files."""
import inspect
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

shapely = pytest.importorskip("shapely")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1v2_fetch2 as f2                                               # noqa: E402
import p1v2_free as fr                                                 # noqa: E402
import p1v2_static as ps                                               # noqa: E402

LAT, LON = 45.0, 7.0
KX = 111.32 * np.cos(np.radians(LAT))


def blob(centres, sd=1.0, half=14):
    """100 m people grid with Gaussian towns at (x km, y km, weight)."""
    a = np.arange(-half, half, 0.1)
    x, y = (v.ravel() for v in np.meshgrid(a, a))
    p = sum(w * np.exp(-((x - u) ** 2 + (y - v) ** 2) / 2 / sd ** 2) for u, v, w in centres)
    return LAT + y / 111.14, LON + x / KX, p


def test_columns_are_the_static_part_of_the_frozen_list():
    i = fr.FEATURES.index("edgar_pm25_density")
    assert ps.COLS == fr.FEATURES[i:]


def test_polycentric_counts_separate_large_peaks_only():
    assert ps.polycentric(*blob([(0, 0, 1)])) == 1
    assert ps.polycentric(*blob([(-6, 0, 1), (6, 0, 0.8)])) == 2
    assert ps.polycentric(*blob([(-6, 0, 1), (6, 0, 0.05)])) == 1       # under 10 % of the highest
    assert ps.polycentric(*blob([(-2, 0, 1), (2, 0, 1)])) == 1          # 4 km apart


def test_cell_weights_and_emissions():
    G = {k: np.full((1800, 3600), v) for k, v in dict(TOTALS=10., RCO=5., TRO=2., ENE=1., IND=1., AWB=.5).items()}
    r, c, w = ps.cell_weights(lambda x, y: (x < 7.05) & (y < 45.1), (7.0, 45.0, 7.0999, 45.0999), 20)
    assert (list(r), list(c), list(w)) == ([1350], [1870], [0.5])
    poly = shapely.box(6.9, 44.9, 7.1, 45.1)                            # exactly four cells of 10 t
    e = ps.emissions(poly, LAT, LON, 400.0, G)
    assert e["edgar_pm25_density"] == pytest.approx(0.1) and e["edgar_share_rco"] == pytest.approx(0.5)
    cells = np.pi * 100 ** 2 / (11.12 * 11.12 * np.cos(np.radians(LAT)))
    assert e["edgar_local_share"] == pytest.approx(4 / cells, rel=0.01)


def test_disc_across_the_date_line():
    G = {k: np.ones((1800, 3600)) for k in ("TOTALS",) + ps.SECTORS}
    e = ps.emissions(shapely.box(179.7, 0.0, 179.9, 0.2), 0.1, 179.8, 400.0, G)
    assert e["edgar_local_share"] == pytest.approx(4 / (np.pi * 1e4 / 11.12 ** 2), rel=0.02)


def test_road_density(tmp_path):
    gpd = pytest.importorskip("geopandas")
    box = shapely.box(LON - 5 / KX, LAT - 5 / 111.14, LON + 5 / KX, LAT + 5 / 111.14)      # 10 x 10 km
    line = shapely.LineString([(LON - 1, LAT), (LON + 1, LAT)])                              # 10 km inside
    g = [line, shapely.reverse(line), line, line, box, shapely.LineString([(8, 46), (9, 46)])]
    gpd.GeoDataFrame(dict(kind=["road"] * 4 + ["industrial", "road"],
                          highway=["primary", "primary", "primary_link", "residential", None, "trunk"]),
                     geometry=g, crs=4326).to_parquet(tmp_path / "a.parquet")
    assert ps.road_density(tmp_path / "a.parquet", box, LAT, LON, 100.0) == pytest.approx(0.1, rel=0.01)


def test_closure_and_rays():
    z = np.full(16, 100.0)
    z[:4] = 300.0
    assert ps.closure(z, 100.0) == 0.25 and ps.closure(z, 101.0) == 0.0
    assert np.isnan(ps.closure(z[:15], 100.0)) and np.isnan(ps.closure(z, np.nan))
    R = ps.rays(LAT, LON)
    assert [b for b, _ in R] == list(np.arange(16) * 22.5)
    x = np.array([p[1] for _, p in R])
    np.testing.assert_allclose(np.hypot((x[:, 0] - LON) * KX, (x[:, 1] - LAT) * 111.14), 20, rtol=0.005)
    assert x[0, 1] > LAT and x[4, 0] > LON                              # north, east


def test_terrain_table():
    T = pd.DataFrame([dict(cand_id="a", what="ray", bearing=b * 22.5, v=500 if b < 8 else 0) for b in range(16)] +
                     [dict(cand_id="a", what="centre", bearing=-1, v=100), dict(cand_id="a", what="pop25", bearing=-1, v=7e5),
                      dict(cand_id="b", what="centre", bearing=-1, v=100)])
    X = ps.terrain_pop(T)
    assert X.loc["a"].tolist() == [0.5, 7e5] and X.loc["b"].isna().all()


def test_water_corrected_rows_replace_the_first_ones(tmp_path, monkeypatch):
    monkeypatch.setattr(ps, "DRV", tmp_path)
    monkeypatch.setattr(ps, "P1", tmp_path)
    fix = tmp_path / "candidate_centres_popfix.csv"
    fix.write_text("cand_id\na\n")
    for s, v in (("ucdb", 1), ("ucdb_popfix", 2)):
        (tmp_path / s / "viirs" / "raw").mkdir(parents=True)
        pd.DataFrame(dict(cand_id=["a", "b"][: 3 - v], w=v)).to_csv(tmp_path / s / "viirs" / "raw" / "static.csv", index=False)
    assert ps.exported("viirs").set_index("cand_id").w.to_dict() == {"a": 2, "b": 1}
    with pytest.raises(FileNotFoundError):
        ps.exported("terrain_pop")
    for text in ("cand_id\na\nb\n", None):                               # one coastal city not corrected; no list at all
        fix.write_text(text) if text else fix.unlink()
        with pytest.raises(FileNotFoundError, match="coastal correction"):
            ps.exported("viirs")


def good():
    S = pd.DataFrame({c: [0.1, 0.1] for c in ps.COLS})
    return S.assign(city=["x", "y"], iso=["DE", "TW"], uc_log_pop=np.log(1e5), gee_pop=1e5)


def test_check_accepts_declared_gaps_only():
    S = good()
    S.loc[1, "gdp_pc_ppp"] = np.nan
    ps.check(S)
    for c, i, v, msg in (("gdp_pc_ppp", 0, np.nan, "missing"), ("closure", 0, np.nan, "missing"), ("gee_pop", 0, 9e4, "population"),
                         ("uc_built_share", 0, 1.2, "outside"), ("edgar_share_ind", 0, 0.9, "add up"), ("city", 0, "y", "twice")):
        B = S.copy()
        B.loc[i, c] = v
        with pytest.raises(ValueError, match=msg):
            ps.check(B)


def test_night_item_is_wired():
    assert f2.ORDER.index("viirs") < f2.ORDER.index("terrain_pop") < f2.ORDER.index("gee_drain")
    assert "terrain_pop" in f2.GEE_ITEMS and "terrain_pop" in f2.STATIC_SRC and "terrain_pop" not in f2.POPFIX_ITEMS
    assert f2.SUPP_ITEMS.index("ghs_pop") < f2.SUPP_ITEMS.index("terrain_pop")
    assert "ee_pop()" in inspect.getsource(f2.terrain_pop)              # no-data (-200) masked


HAVE = (ps.STATIC / "osm_targeted" / "ucdb").exists() and (ps.EDGAR / "v8.1_FT2022_AP_PM2.5_2022_TOTALS_emi_nc.zip").exists()


@pytest.mark.skipif(not HAVE, reason="maps not on this machine")
def test_real_cities():
    S = ps.build(allow_missing=True, cities=["uc_961", "uc_1747"]).set_index("city")      # Graz (inland), Melbourne (coast)
    assert S.abs_lat["uc_961"] == pytest.approx(47.07, abs=0.05) and S.koppen_main["uc_961"] in (3, 4)
    assert 150 < S.dist_coast["uc_961"] < 230 and S.dist_coast["uc_1747"] < 20
    assert (S.wb_income == 4).all() and S.relief_p95_p5["uc_961"] > S.relief_p95_p5["uc_1747"]


@pytest.mark.skipif(not HAVE, reason="maps not on this machine")
def test_emission_grid_total():
    assert ps.edgar_grid("TOTALS").sum() / 1e6 == pytest.approx(37.03, abs=0.02)            # Mt, stated in the file


@pytest.mark.skipif(not HAVE, reason="maps not on this machine")
def test_distance_to_coast_of_known_places():
    d = ps.dist_coast([6.93, 46.0], [79.84, 86.0])                      # Colombo; near Eurasia's farthest point from the sea
    assert d[0] < 3 and 2300 < d[1] < 2700
