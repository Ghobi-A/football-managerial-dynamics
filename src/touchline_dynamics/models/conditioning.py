"""Exponential carryover curve: a hypothetical sensitivity tool, not a fitted fitness model."""

from math import isfinite


def carryover(initial: float, equilibrium: float, days: float, half_life: float) -> float:
    """Hypothetical sensitivity curve, not a fitted or measured fitness score."""
    if not all(isfinite(x) for x in (initial, equilibrium, days, half_life)):
        raise ValueError("Inputs must be finite")
    if days < 0 or half_life <= 0:
        raise ValueError("Days must be nonnegative and half-life positive")
    return equilibrium + (initial - equilibrium) * 0.5 ** (days / half_life)
