import numpy as np
import pandas as pd
import pytest

from touchline_dynamics.models import dixon_coles as dc
from touchline_dynamics.models.elo import Elo
from touchline_dynamics.pipeline.benchmark import market_probs, scores


def test_elo_zero_sum_and_home_edge():
    elo = Elo({"a": 1500.0, "b": 1500.0})
    assert elo.expected_home("a", "b") > 0.5
    elo.update("a", "b", 2, 0)
    assert elo.ratings["a"] + elo.ratings["b"] == pytest.approx(3000)


def test_dixon_coles_recovers_simulated_strengths():
    rng = np.random.default_rng(0)
    attack = np.array([0.4, 0.0, -0.4])
    h, a = rng.integers(0, 3, 3000), rng.integers(0, 3, 3000)
    keep = h != a
    h, a = h[keep], a[keep]
    hg = rng.poisson(np.exp(attack[h] + 0.25))
    ag = rng.poisson(np.exp(attack[a]))
    params = dc.fit(h, a, hg, ag, np.ones(len(h)), 3, use_rho=False)
    assert params[0] > params[1] > params[2]
    assert params[6] == pytest.approx(0.25, abs=0.08)
    assert sum(dc.outcome_probs(params, 3, 0, 2)) == pytest.approx(1)


def test_market_removes_overround():
    odds = pd.DataFrame({"PSH": [2.0], "PSD": [3.5], "PSA": [4.0]})
    assert market_probs(odds).sum() == pytest.approx(1)


def test_perfect_forecast_scores():
    result = scores(np.eye(3), np.array([0, 1, 2]))
    assert result["log_loss"] == pytest.approx(0, abs=1e-9) and result["brier"] == 0
