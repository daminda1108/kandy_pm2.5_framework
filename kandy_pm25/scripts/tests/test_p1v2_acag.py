"""The satellite input of the sensitivity arm F1-ACAG: download checks, city means, and its way into the extras table."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1v2_acag as ac                                                          # noqa: E402
import p1v2_drivers as dr                                                       # noqa: E402
import p1v2_free as fr                                                          # noqa: E402


def test_download_resumes_and_rejects_a_damaged_file(tmp_path, monkeypatch):
    monkeypatch.setattr(ac, "PART", 100)
    data = bytes(range(250)) * 2
    src = tmp_path / "src"
    src.write_bytes(data)
    files = {2019: (len(data), ac.etag(src))}
    asked = []

    def get(n, a, b):
        asked.append(a)
        return data[a:b + 1]
    (tmp_path / ac.name(2019)).with_suffix(".part").write_bytes(data[:200])      # an earlier night got this far
    ac.fetch_one(2019, get, tmp_path, files)
    assert asked == [200, 300, 400] and (tmp_path / ac.name(2019)).read_bytes() == data
    (tmp_path / ac.name(2019)).unlink()
    with pytest.raises(ValueError, match="checksum"):
        ac.fetch_one(2019, lambda n, a, b: bytes(b - a + 1), tmp_path, files)
    assert not (tmp_path / ac.name(2019)).exists() and not (tmp_path / ac.name(2019)).with_suffix(".part").exists()
    with pytest.raises(OSError, match="short"):
        ac.fetch_one(2019, lambda n, a, b: b"x", tmp_path, files)


def world(folder, add=0.0, hole=False):
    lat, lon = np.arange(-1, 1.005, 0.01) + 0.005, np.arange(10, 12.005, 0.01) + 0.005
    for k, y in enumerate(ac.FILES):
        v = np.add.outer(lat * 10, lon) + k + add
        if hole and k == 2:
            v[:] = np.nan
        xr.Dataset({"PM25": (("lat", "lon"), v.astype("float32"))}, dict(lat=lat.astype("float32"), lon=lon.astype("float32"))
                   ).to_netcdf(folder / ac.name(y))


def test_city_value_is_the_people_weighted_mean_over_the_years(tmp_path):
    world(tmp_path)
    la, lo, pop = np.array([0.205, 0.305]), np.array([11.005, 11.105]), np.array([3.0, 1.0])
    F = ac.build({"x": ("uc_1", la, lo, pop), "far": ("uc_2", la + 50, lo, pop)}, tmp_path, tmp_path / "o.csv")
    want = np.average(la * 10 + lo, weights=pop) + 2                            # + mean of 0..4 over the years
    assert F.loc["uc_1", ac.COL] == pytest.approx(want, abs=1e-4)
    assert np.isnan(F.loc["uc_2", ac.COL])                                      # outside the file: missing, not the edge value


def test_too_few_people_or_a_missing_year_give_no_value(tmp_path):
    world(tmp_path, hole=True)
    g = {"x": ("uc_1", np.array([0.205]), np.array([11.005]), np.array([1.0]))}
    assert ac.build(g, tmp_path, tmp_path / "o.csv")[ac.COL].isna().all()
    (tmp_path / ac.name(2021)).unlink()
    with pytest.raises(FileNotFoundError, match="2021"):
        ac.build(g, tmp_path, tmp_path / "o.csv")


def test_extras_take_the_value_and_the_main_arms_cannot(tmp_path, monkeypatch):
    monkeypatch.setattr(dr, "DRV", tmp_path)
    C = pd.DataFrame(dict(city=["a", "b"], tag="ucdb"), index=pd.Index(["uc_1", "uc_2"], name="cand_id"))
    with pytest.raises(ValueError, match="f1_acag"):
        dr.extras(C)
    assert ac.COL not in dr.extras(C, allow_missing=True)                       # no column: the run lists the arm as skipped
    pd.DataFrame({"cand_id": ["uc_1", "uc_2"], ac.COL: [7.0, np.nan]}).to_csv(tmp_path / "f1_acag.csv", index=False)
    X = dr.extras(C, allow_missing=True)
    assert (X[X.city == "a"][ac.COL] == 7.0).all() and X[X.city == "b"][ac.COL].isna().all()
    assert ac.COL in fr.VARIANTS["F1acag"]["extra"] and ac.COL not in fr.FEATURES and any(t in ac.COL for t in fr.INADMISSIBLE_TOKENS)
