import pytest

from touchline_dynamics.data.physical_import import player_physical, team_physical
from touchline_dynamics.features.physical import (
    METRICS,
    PhysicalOutput,
    fit_reference,
    physical_score,
)


def test_reference_center_and_order():
    low = PhysicalOutput(100, 20, 5, 2)
    high = PhysicalOutput(120, 40, 15, 4)
    reference = fit_reference([low, high])
    assert physical_score(PhysicalOutput(110, 30, 10, 3), reference) == 50
    assert physical_score(low, reference) < 50 < physical_score(high, reference)
    assert physical_score(PhysicalOutput(None, 30, 10, 3), reference) is None


def test_constant_reference():
    row = PhysicalOutput(100, 20, 5, 2)
    with pytest.raises(ValueError):
        fit_reference([row, row])


def test_per90():
    row = PhysicalOutput(5000, 1000, None, 4)
    assert row.per90(45) == PhysicalOutput(10000, 2000, None, 8)
    assert row.per90(10) is None
    with pytest.raises(ValueError):
        row.per90(-1)


def test_invalid_weights():
    reference = fit_reference([PhysicalOutput(1, 2, 3, 4), PhysicalOutput(2, 3, 4, 5)])
    row = PhysicalOutput(1, 2, 3, 4)
    with pytest.raises(ValueError):
        physical_score(row, reference, dict.fromkeys(METRICS, 1.0))
    with pytest.raises(ValueError):
        physical_score(row, reference, {"distance_m": 1})


def test_team_parser():
    group = {
        "key": "physical_metrics",
        "stats": [
            {"key": "physical_metrics_distance_covered", "stats": [100, 120]},
            {"key": "physical_metrics_number_of_sprints", "stats": [10, None]},
        ],
    }
    payload = {"content": {"stats": {"Periods": {"All": {"stats": [group]}}}}}
    assert team_physical(payload) == {
        "home": PhysicalOutput(100, None, None, 10),
        "away": PhysicalOutput(120, None, None, None),
    }


def test_player_parser():
    player = {
        "stats": [
            {
                "stats": {
                    "minutes": {"key": "minutes_played", "stat": {"value": 45}},
                    "running": {"key": "physical_metrics_running", "stat": {"value": 500}},
                    "speed": {"key": "physical_metrics_topspeed", "stat": {"value": 30}},
                }
            }
        ]
    }
    assert player_physical(player) == (PhysicalOutput(None, 500, None, None), 45, 30)
    assert player_physical({}) == (PhysicalOutput(None, None, None, None), None, None)
