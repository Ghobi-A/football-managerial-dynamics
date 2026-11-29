import pytest

from touchline_dynamics.evaluation.metrics import score_outcome
from touchline_dynamics.models.conditioning import carryover
from touchline_dynamics.models.expected_points import expected_points, outcome_probabilities


def test_poisson_symmetry():
    win, draw, loss = outcome_probabilities(1.5, 1.5)
    assert win == pytest.approx(loss)
    assert win + draw + loss == pytest.approx(1)


def test_zero_rates():
    assert outcome_probabilities(0, 0) == (0, 1, 0)
    assert expected_points((0, 1, 0)) == 1


def test_invalid_rate():
    with pytest.raises(ValueError):
        outcome_probabilities(-1, 1)


def test_carryover_half_life():
    assert carryover(100, 70, 0, 35) == 100
    assert carryover(100, 70, 35, 35) == pytest.approx(85)
    assert carryover(70, 100, 35, 35) == pytest.approx(85)


def test_perfect_prediction():
    assert score_outcome((1, 0, 0), 0) == (0, 0)
