"""Night items that could never finish: the refused EEA list, and Kosovo in WorldPop (2026-12-27)."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1v2_fetch as pf                                                # noqa: E402
import p1v2_fetch2 as p2                                               # noqa: E402


# -- EEA ---------------------------------------------------------------------------------------
def _eea(monkeypatch, tmp_path):
    (tmp_path / "eea").mkdir(exist_ok=True)
    monkeypatch.setattr(pf, "RAW", tmp_path)
    monkeypatch.setattr(pf, "S", SimpleNamespace(get=lambda *a, **k: SimpleNamespace(json=lambda: []),
                                                 post=lambda *a, **k: SimpleNamespace(json=lambda: {})))
    monkeypatch.setattr(pf, "head", lambda u, **k: (403, None))
    return pf.eea(False)


def test_eea_finishes_only_with_both_files_the_loader_reads(monkeypatch, tmp_path):
    good = "Countrycode\tSamplingPoint\tAirQualityStationEoICode\tAirPollutant\tAirQualityStationType\nAT\tx\ty\tPM2.5\ttraffic\n"
    assert _eea(monkeypatch, tmp_path) == pf.PENDING                   # nothing held
    (tmp_path / "eea" / "eea_metadata.csv").write_text(good, encoding="utf-8")
    assert _eea(monkeypatch, tmp_path) == pf.PENDING                   # no coordinates yet
    (tmp_path / "eea" / "eea_stations_arcgis.json").write_bytes(b" " * 1_100_000)
    assert _eea(monkeypatch, tmp_path) == pf.DONE
    (tmp_path / "eea" / "eea_metadata.csv").write_text("<html>busy</html>", encoding="utf-8")
    assert _eea(monkeypatch, tmp_path) == pf.PENDING                   # an error page does not count


# -- WorldPop ----------------------------------------------------------------------------------
def _tif(path, value):
    import rasterio
    from rasterio.transform import from_origin
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", height=100, width=100, count=1, dtype="float32", crs="EPSG:4326",
                       transform=from_origin(21.0, 43.0, 0.01, 0.01), nodata=-99999.0) as d:
        d.write(np.full((100, 100), value, "float32"), 1)


@pytest.fixture
def clip(monkeypatch, tmp_path):
    C = pd.DataFrame(dict(cand_id=["px_XK"], iso=["XK"], lon=[21.5], lat=[42.5]))
    monkeypatch.setattr(p2, "RAW", tmp_path / "raw")
    monkeypatch.setattr(p2, "STATIC", tmp_path / "static")
    monkeypatch.setattr(p2, "centres", lambda: C)
    monkeypatch.setattr(p2, "guard", lambda: None)
    monkeypatch.setattr(p2, "geometry", lambda: ("ucdb", [dict(cand_id="px_XK", geom=dict(
        type="Polygon", coordinates=[[[21.4, 42.4], [21.6, 42.4], [21.6, 42.6], [21.4, 42.6], [21.4, 42.4]]]))]))
    name = "{}_pop_2025_CN_100m_R2025A_v1.tif"
    return (lambda iso, v: _tif(tmp_path / "raw" / "worldpop" / name.format(iso), v)), tmp_path / "static" / "worldpop_2025" / "ucdb"


def test_neighbour_file_only_stays_pending(clip):
    put, out = clip
    put("srb", -99999.0)
    assert p2.worldpop_clip(False) == p2.PENDING and not list(out.glob("*"))


def test_own_file_with_data_is_clipped(clip):
    put, out = clip
    put("srb", -99999.0)
    put("xkx", 3.0)
    assert p2.worldpop_clip(False) == p2.DONE
    assert np.nanmax(np.load(out / "px_XK.npz")["value"]) == 3.0 and not list(out.glob("*.nodata.json"))


def test_own_file_without_data_is_recorded_missing_never_zero(clip):
    put, out = clip
    put("xkx", -99999.0)
    assert p2.worldpop_clip(False) == p2.DONE and not (out / "px_XK.npz").exists()
    m = json.loads((out / "px_XK.nodata.json").read_text())
    assert m["population"] is None and "not zero" in m["reason"]
    assert p2.worldpop_clip(False) == p2.DONE                          # and stays finished


@pytest.mark.parametrize("code,want", [(200, "DONE"), (404, "DONE"), (0, "PENDING")])
def test_country_missing_from_the_hub_index_is_looked_up_at_the_usual_address(monkeypatch, clip, code, want):
    got = []
    monkeypatch.setattr(p2, "S", SimpleNamespace(get=lambda *a, **k: SimpleNamespace(json=lambda: {"data": []})))
    monkeypatch.setattr(p2, "head", lambda u, **k: (code, 1))
    monkeypatch.setattr(p2, "simple_files", lambda n, u, d: got.extend(u) or p2.DONE)
    assert p2.worldpop(False) == getattr(p2, want)
    assert [u.rsplit("/", 1)[1] for u, _ in got] == (["xkx_pop_2025_CN_100m_R2025A_v1.tif"] if code == 200 else [])
