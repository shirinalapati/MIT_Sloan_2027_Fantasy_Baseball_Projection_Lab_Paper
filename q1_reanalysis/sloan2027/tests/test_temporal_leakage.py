"""E3 regression tests: perturbing future information must not change earlier features, labels,
selections, or predictions. Synthetic data here are test fixtures only, never research evidence."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "sloan2027" / "experiments"))

from psl.data.assemble import add_next_season_targets  # noqa: E402
from psl.data.history import add_history_features  # noqa: E402


def _panel(seed=0, players=60, seasons=range(2015, 2026)):
    rng = np.random.default_rng(seed)
    rows = [{"mlbam_id": p, "season": s, "x": rng.normal(0.32, 0.03), "pa": rng.integers(50, 700)}
            for p in range(players) for s in seasons if rng.random() > 0.15]
    return pd.DataFrame(rows)


def test_history_features_ignore_future_seasons():
    a = _panel()
    b = a.copy()
    fut = b.season >= 2021
    b.loc[fut, "x"] = b.loc[fut, "x"] * 3 + 1.0
    b.loc[fut, "pa"] = 1
    fa = add_history_features(a, ["x"], weight_col="pa").sort_values(["mlbam_id", "season"])
    fb = add_history_features(b, ["x"], weight_col="pa").sort_values(["mlbam_id", "season"])
    cols = ["x_lag1", "x_w2", "x_w3", "x_yoy", "x_z"]
    past_a = fa[fa.season <= 2020][cols].reset_index(drop=True)
    past_b = fb[fb.season <= 2020][cols].reset_index(drop=True)
    pd.testing.assert_frame_equal(past_a, past_b)


def test_next_season_label_is_t_plus_1_only():
    a = _panel(1)
    lab = add_next_season_targets(a, {"x": "y_x"})
    nxt = a.assign(season=a.season - 1).rename(columns={"x": "x_next"})[["mlbam_id", "season", "x_next"]]
    m = lab.merge(nxt, on=["mlbam_id", "season"], how="left")
    assert np.allclose(m["y_x"].fillna(-9), m["x_next"].fillna(-9))
    b = a.copy()
    b.loc[b.season == 2025, "x"] += 5  # changes only labels of 2024 rows
    lb = add_next_season_targets(b, {"x": "y_x"})
    keep = lab.season <= 2023
    assert np.allclose(lab.loc[keep, "y_x"].fillna(-9).to_numpy(), lb.loc[lb.season <= 2023, "y_x"].fillna(-9).to_numpy())


def _pitches(seed, seasons=(2015, 2016, 2017), n=7000):
    from psl.data import stuff_plus as SP
    rng = np.random.default_rng(seed)
    descs = ["swinging_strike", "foul", "hit_into_play", "ball", "called_strike"]
    frames = []
    for s in seasons:
        k = n
        frames.append(pd.DataFrame({
            "game_date": pd.to_datetime(f"{s}-05-01") + pd.to_timedelta(rng.integers(0, 120, k), unit="D"),
            "pitcher": rng.integers(1, 40, k), "season": s, "pitch_type": rng.choice(["FF", "SL"], k),
            "release_speed": rng.normal(91, 4, k).clip(75, 101), "release_spin_rate": rng.normal(2300, 250, k).clip(1200, 3200),
            "pfx_x": rng.normal(0, 0.6, k), "pfx_z": rng.normal(0.8, 0.5, k), "plate_x": rng.normal(0, 0.8, k), "plate_z": rng.normal(2.5, 0.8, k),
            "release_extension": rng.normal(6.2, 0.4, k), "description": rng.choice(descs, k, p=[0.25, 0.25, 0.2, 0.2, 0.1]),
            "p_throws": rng.choice(["R", "L"], k), "zone": rng.integers(1, 14, k), "estimated_woba_using_speedangle": rng.uniform(0, 1, k),
            "launch_speed": rng.normal(88, 10, k), "batter": rng.integers(1000, 1300, k), "player_name": "x", "pitch_name": "x"}))
    return pd.concat(frames, ignore_index=True)


def test_expanding_stuff_plus_ignores_later_seasons():
    from psl.data.stuff_plus import score_expanding_stuff_plus
    a = _pitches(3)
    b = a.copy()
    late = b.season == 2017
    b.loc[late, "release_speed"] = (b.loc[late, "release_speed"] + 6).clip(75, 101)
    b.loc[late, "description"] = "swinging_strike"
    ars_a, _, _ = score_expanding_stuff_plus(a)
    ars_b, _, _ = score_expanding_stuff_plus(b)
    key = [c for c in ars_a.columns if c in ("pitcher", "season")]
    ea = ars_a[ars_a.season <= 2016].sort_values(key).reset_index(drop=True)
    eb = ars_b[ars_b.season <= 2016].sort_values(key).reset_index(drop=True)
    pd.testing.assert_frame_equal(ea, eb)
    assert not ars_a[ars_a.season == 2017].reset_index(drop=True).equals(ars_b[ars_b.season == 2017].reset_index(drop=True))


@pytest.mark.slow
def test_nested_selection_and_predictions_ignore_outer_and_future_rows(monkeypatch):
    import lib_nested as L
    spec, sample, seasons = L.load("pitcher_war")
    T = 2023
    real = L.admission_window("pitcher_war", T, tag="leaktest_a")
    pert = sample.copy()
    fut = pert.season >= T - 1  # outer-test rows and everything after them
    pert.loc[fut, spec.target] = pert.loc[fut, spec.target] * -5 + 3
    for c in ("k_bb_pct_w2", "fip_w2", "war_rate_w2"):
        if c in pert.columns:
            pert.loc[fut, c] = 0.0
    monkeypatch.setattr(L, "load", lambda sid: (spec, pert, seasons))
    perturbed = L.admission_window("pitcher_war", T, tag="leaktest_b")
    assert real["selected"] == perturbed["selected"] and real["baseline"] == perturbed["baseline"]
    train = sample[sample.season <= T - 2].reset_index(drop=True)
    test = sample[sample.season == T - 1].reset_index(drop=True)
    test_y = test.copy(); test_y[spec.target] = 99.0
    p1 = L.fit_outer("ridge", train, test, real["baseline"], spec.target, T).pred
    p2 = L.fit_outer("ridge", train, test_y, real["baseline"], spec.target, T).pred
    assert np.allclose(p1, p2)
