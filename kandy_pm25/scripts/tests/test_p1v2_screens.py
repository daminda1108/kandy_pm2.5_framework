"""Quality rules of plan 11.2 (Amendment 10, M3) on made-up stations."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1v2_screens as sc

DAYS = pd.date_range("2023-07-01", "2026-06-30")


def city(n=5, seed=0):
    r = np.random.default_rng(seed)
    season = 0.6 * np.cos(2 * np.pi * DAYS.dayofyear.to_numpy() / 365.25)
    c = np.zeros(len(DAYS))
    for t in range(1, len(c)):
        c[t] = 0.7 * c[t - 1] + r.normal(0, 0.3)
    X = np.exp(3 + (season + c)[:, None] + r.normal(0, 0.15, (len(DAYS), n)) + r.normal(0, 0.2, n))
    ids = [f"s{i}" for i in range(n)]
    D = np.full((n, n), 5.0) - 5 * np.eye(n)
    return X, ids, D, pd.Series(np.exp(3 + season + c + r.normal(0, 0.3, len(DAYS))), DAYS)


def long(X, ids):
    return pd.DataFrame(X, index=DAYS, columns=ids).rename_axis("date").reset_index().melt("date", var_name="site_id", value_name="pm25").assign(complete=True)


def test_malfunction_needs_both_signs():
    X, ids, D, cams = city()
    X[:, 0] = np.exp(3 + np.random.default_rng(1).normal(0, 0.5, len(DAYS)))            # noise only
    r = sc.malfunction(long(X, ids), ids, D, cams).set_index("site_id")
    assert r["drop"].tolist() == [True] + [False] * 4
    # the same station stays if it follows CAMS, or if CAMS is not known
    X[:, 0] = cams * np.exp(np.random.default_rng(2).normal(0, 0.1, len(DAYS)))
    assert not sc.malfunction(long(X, ids), ids, D, cams)["drop"].any()
    assert not sc.malfunction(long(X, ids), ids, D, None)["drop"].any()


def test_malfunction_ignores_a_twin_and_short_records():
    X, ids, D, cams = city()
    X[:, 0] = np.exp(3 + np.random.default_rng(1).normal(0, 0.5, len(DAYS)))
    X[:, 1] = X[:, 0]
    D[0, 1] = D[1, 0] = 0.01                                                            # two records of one bad station
    assert sc.malfunction(long(X, ids), ids, D, cams)["drop"].tolist() == [True, True, False, False, False]
    X[59:, 0] = np.nan
    assert not sc.malfunction(long(X, ids), ids, D, cams)["drop"].iloc[0]


@pytest.mark.parametrize("factor, drop", [(2.6, True), (1.4, False), (0.35, True)])
def test_step(factor, drop):
    X, ids, D, _ = city()
    X[500:, 2] *= factor
    r = sc.steps(long(X, ids), ids, D).set_index("site_id")
    assert r["drop"].to_dict() == {s: drop and s == "s2" for s in ids}
    if drop:
        assert abs((r.at["s2", "at"] - DAYS[500]).days) <= 130 and abs(r.at["s2", "shift"] - np.log(factor)) < 0.15


def test_a_season_is_not_a_step():
    X, ids, D, _ = city()
    X[:, 1] *= np.where(np.isin(DAYS.month, [11, 12, 1, 2]), 4.0, 1.0)                  # a wood-smoke station
    assert not sc.steps(long(X, ids), ids, D)["drop"].any()


def test_step_needs_two_others():
    X, ids, D, _ = city(2)
    X[500:, 0] *= 3
    assert not sc.steps(long(X, ids), ids, D)["drop"].any()


def test_relative_high_keeps_an_episode():
    h = pd.DataFrame([(s, t, 20.0) for s in "abcd" for t in range(200)], columns=["site_id", "hour", "value"])
    h.loc[(h.site_id == "a") & h.hour.isin([10, 50, 90]), "value"] = 700.0
    h.loc[h.site_id.isin(["b", "c"]) & (h.hour == 50), "value"] = 150.0                 # two others rise too
    h.loc[(h.site_id == "b") & (h.hour == 90), "value"] = 150.0                         # only one other
    h.loc[(h.site_id == "d") & (h.hour == 120), "value"] = 450.0                        # 22 medians, below 500
    m = sc.relative_high(h)
    assert h[m][["site_id", "hour"]].values.tolist() == [["a", 10], ["a", 90]]


def test_station_class():
    S = pd.DataFrame(dict(provider=[sc.JP_PROVIDER + " x"] * 3 + [sc.KR_PROVIDER] * 2 + ["CPCB"], name=["", "", "", "종로 구", "?", "종로구"],
                          lat=[35.0, 35.0, 36.0, 0, 0, 35.0], lon=[135.0, 135.0003, 136.0, 0, 0, 135.0]))
    J = pd.DataFrame(dict(lat=[35.0, 35.0], lon=[135.0, 135.0003], cls=["background", "traffic"]))
    r = sc.station_class(S, J, pd.Series({"종로구": "traffic"}))
    assert r.iloc[[0, 1, 3]].tolist() == ["background", "traffic", "traffic"] and r.iloc[[2, 4, 5]].isna().all()


@pytest.mark.skipif(not (sc.RAW / "korea_sites").exists(), reason="official lists not on this machine")
def test_official_lists():
    J, K = sc.japan_list(), sc.korea_list()
    assert J.cls.notna().all() and (J.cls == "traffic").sum() > 300 and set(K) == {"traffic", "industrial", "background"}


def test_breaks_and_periods():
    t = pd.to_datetime(["2023-07-01", "2024-02-10 05:00", "2025-01-01", "2023-07-01"], utc=True, format="mixed")
    seg = pd.DataFrame(dict(site_id=["a", "a", "a", "b"], method=["170", "236", "236", "170"], lat=[40.0, 40.0, 40.002, 41], lon=[-75.0] * 4, first=t))
    b = sc.break_segments(pd.concat([seg, seg.assign(first=seg["first"] + pd.Timedelta(days=9))]))
    assert b.site_id.tolist() == ["a", "a"] and b.t.tolist() == [t[1], t[2]]
    small = seg.assign(method="1", lat=[40.0, 40.0005, 40.0, 41])                        # 56 m: not a move
    assert sc.break_segments(small).empty
    d = pd.Series(pd.to_datetime(["2024-02-09", "2024-02-10", "2025-06-01"]))
    assert sc.period_of(d, b.t.dt.tz_localize(None)).tolist() == [0, 1, 2] and sc.period_of(d, []).tolist() == [0, 0, 0]
