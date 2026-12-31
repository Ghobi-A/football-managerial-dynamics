"""Proper scoring rules for W/D/L forecasts."""

from math import isclose, isfinite, log


def score_outcome(probs: tuple[float, float, float], observed: int) -> tuple[float, float]:
    """Return log loss and unscaled multiclass Brier for a W/D/L index."""
    if (
        observed not in (0, 1, 2)
        or len(probs) != 3
        or any(not isfinite(p) or not 0 <= p <= 1 for p in probs)
        or not isclose(sum(probs), 1.0, abs_tol=1e-9)
    ):
        raise ValueError("Invalid outcome or probabilities")
    return -log(max(probs[observed], 1e-15)), sum(
        (p - int(i == observed)) ** 2 for i, p in enumerate(probs)
    )
