import numpy as np
import pandas as pd
import pytest

from touchline_dynamics.features.late_game import add_late_game
from touchline_dynamics.features.physical_relative import add_half_retention, add_relative_poi
from touchline_dynamics.pipeline.build_manifest import reconcile
from touchline_dynamics.research.bayes_changepoint import detect_change
from touchline_dynamics.research.carryover_fit import compare_models
from touchline_dynamics.research.placebo import percentile_rank, rolling_window_sums
from touchline_dynamics.research.within_player import paired_change


def test_reconcile_learns_names_and_flags_missing():
    fotmob = [
        {
            "match_id": "1",
            "date": "2026-01-01",
            "home": "Man United",
            "away": "Spurs",
            "score": (2, 1),
        },
        {
            "match_id": "2",
            "date": "2026-01-08",
            "home": "Spurs",
            "away": "Man United",
            "score": (0, 0),
        },
    ]
    other = [{"date": "2026-01-01", "home": "Man Utd", "away": "Tottenham", "score": (2, 1)}]
    report = reconcile(fotmob, other)
    assert report["matched"] == 1 and report["fotmob_only"] == ["2"]


def test_relative_poi_is_symmetric():
    row = {"running_m": 20000, "opp_running_m": 22000}
    frame = pd.DataFrame([row, {"running_m": 22000, "opp_running_m": 20000}])
    out = add_relative_poi(frame, {"running_m": 1.0})
    assert out["poi_rel"].iloc[0] < 50 < out["poi_rel"].iloc[1]
    assert out["poi_rel"].mean() == pytest.approx(50)


def test_half_retention_equal_fade_is_one():
    cols = {"running_m_h1": 100, "sprinting_m_h1": 0, "running_m_h2": 80, "sprinting_m_h2": 0}
    frame = pd.DataFrame([{**cols, **{f"opp_{k}": v * 2 for k, v in cols.items()}}])
    assert add_half_retention(frame)["hsr_retention_rel"].iloc[0] == pytest.approx(1)


def test_late_game_zero_only_when_shots_known():
    matches = pd.DataFrame(
        {"match_id": ["a", "b"], "team_id": ["x", "x"], "opponent_id": ["y", "y"]}
    )
    shots = pd.DataFrame(
        {"match_id": ["a"], "team_id": ["x"], "minute": [80], "xg": [0.3], "is_own_goal": [False]}
    )
    out = add_late_game(matches, shots)
    assert out.loc[0, "late_xgd"] == pytest.approx(0.3)
    assert np.isnan(out.loc[1, "late_xgd"])


def test_changepoint_finds_shift_and_ignores_noise():
    rng = np.random.default_rng(0)
    shifted = np.r_[rng.normal(0, 0.3, 15), rng.normal(2, 0.3, 15)]
    assert detect_change(shifted).most_likely == 14
    assert detect_change(shifted).prob_change > 0.99
    assert detect_change(rng.normal(0, 1, 30)).prob_change < 0.5


def test_decay_beats_flat_on_true_decay():
    days = np.arange(0, 200, 5.0)
    y = 70 + 30 * 0.5 ** (days / 35) + np.random.default_rng(1).normal(0, 0.5, len(days))
    best = compare_models(days, y)[0]
    assert best.name == "carryover_decay" and best.params["half_life_days"] == 35


def test_rolling_windows_exclude_case_team():
    frame = pd.DataFrame(
        {"team_id": ["a"] * 3 + ["b"] * 3, "kickoff_utc": list("123123"), "v": [1, 2, 3, 9, 9, 9]}
    )
    assert sorted(rolling_window_sums(frame, "v", 2, "b")) == [3, 5]
    assert percentile_rank(4, np.array([3, 5])) == 0.5


def test_paired_change_requires_both_phases():
    frame = pd.DataFrame(
        {
            "player_id": ["1"] * 6 + ["2"] * 3,
            "player": ["A"] * 6 + ["B"] * 3,
            "phase": ["pre"] * 3 + ["post"] * 3 + ["pre"] * 3,
            "m": [0, 0, 0, 1, 1, 1, 5, 5, 5],
        }
    )
    table = paired_change(frame, "pre", "post", "m")
    assert list(table["player"]) == ["A"] and table["change"].iloc[0] == 1
