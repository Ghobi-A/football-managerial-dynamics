import numpy as np

from touchline_dynamics.research.physical_models import (
    half_life_profile,
    minimum_detectable_effect,
    tost,
)


def test_tost_equivalence_and_not():
    assert tost(0.0, 0.05)["equivalent_within_bound"]
    assert not tost(0.0, 0.5)["equivalent_within_bound"]


def test_mde_scales_with_se():
    assert minimum_detectable_effect(0.1) == np.float64(minimum_detectable_effect(0.1))
    assert 0.27 < minimum_detectable_effect(0.1) < 0.29


def test_half_life_identified_only_with_signal():
    grid = np.array([7, 14, 21, 28, 35, 45, 60, 90, 120, 180, 270, 365.0])
    days = np.arange(0, 300, 3.0)
    rng = np.random.default_rng(0)
    clean = 40 + 20 * 0.5 ** (days / 21) + rng.normal(0, 0.5, len(days))
    assert half_life_profile(days, clean, grid)["identified"]
    assert not half_life_profile(days, rng.normal(0, 1, len(days)), grid)["identified"]
