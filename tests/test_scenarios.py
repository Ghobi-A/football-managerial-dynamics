import pandas as pd
import pytest

from touchline_dynamics.research.scenarios import scenario_gain


def test_no_change_scenario_is_zero_and_better_defence_helps():
    shots = pd.DataFrame(
        {
            "match_id": ["m", "m"],
            "team_id": ["u", "o"],
            "xg": [0.3, 0.5],
            "zone": ["central_box"] * 2,
        }
    )
    assert scenario_gain(shots, "u", {}, {})["xpts_per_season_gain"] == pytest.approx(0)
    assert scenario_gain(shots, "u", {}, {"central_box": 0.5})["xpts_per_season_gain"] > 0
