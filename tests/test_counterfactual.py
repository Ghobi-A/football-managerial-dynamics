import numpy as np
import pandas as pd

from touchline_dynamics.research.counterfactual import synthetic_control
from touchline_dynamics.research.transitions import find_transitions


def test_synthetic_control_recovers_injected_effect():
    rng = np.random.default_rng(0)
    donors = rng.normal(0, 1, (40, 5)).cumsum(axis=0)
    treated = donors[:, :2].mean(axis=1).copy()
    treated[30:] += 2.0
    result = synthetic_control(treated, donors, pre=30)
    assert result["defensible"]
    assert abs(result["mean_post_gap"] - 2.0) < 0.1


def test_transition_needs_matches_on_both_sides():
    coaches = ["A"] * 6 + ["B"] * 6 + ["C"] * 2
    frame = pd.DataFrame(
        {
            "team_id": "t",
            "coach": coaches,
            "kickoff_utc": [f"2026-01-{d:02d}" for d in range(1, 15)],
        }
    )
    found = find_transitions(frame)
    assert len(found) == 1 and found[0]["after"]["coach"].iloc[0] == "B"
