import numpy as np
import pandas as pd
import pytest

from touchline_dynamics.features.opponent import add_opponent_adjusted
from touchline_dynamics.research.association import within_team_slope


def test_opponent_adjustment_uses_other_matches_only():
    rows = []
    for opp, conceded in (("x", 2.0), ("y", 1.0)):
        for i in range(5):
            rows.append(
                {
                    "season": "s",
                    "team_id": f"t{i}",
                    "opponent_id": opp,
                    "is_home": True,
                    "xg": conceded,
                    "opp_xg": 1.0,
                }
            )
            rows.append(
                {
                    "season": "s",
                    "team_id": opp,
                    "opponent_id": f"t{i}",
                    "is_home": False,
                    "xg": 1.0,
                    "opp_xg": conceded,
                }
            )
    out = add_opponent_adjusted(pd.DataFrame(rows))
    focal = out[(out.team_id == "t0") & (out.opponent_id == "x")].iloc[0]
    assert focal["exp_xg"] == pytest.approx(2.0)
    assert focal["xg_adj"] == pytest.approx(0.0)


def test_within_team_slope_recovers_known_slope():
    rng = np.random.default_rng(0)
    frames = []
    for t in range(8):
        x = rng.normal(50, 5, 30)
        frames.append(
            pd.DataFrame(
                {
                    "season": "s",
                    "team_id": str(t),
                    "x": x,
                    "y": 0.1 * x + t + rng.normal(0, 0.1, 30),
                }
            )
        )
    result = within_team_slope(pd.concat(frames, ignore_index=True), "x", "y")
    assert result["slope"] == pytest.approx(0.1, abs=0.01)
    assert result["ci95_low"] < 0.1 < result["ci95_high"]
