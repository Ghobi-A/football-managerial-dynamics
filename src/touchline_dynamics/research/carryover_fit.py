"""Fit the conditioning carryover curve to an observed series.

The hypothesis says inherited conditioning decays towards the new manager's
equilibrium: F(d) = mu + (F0 - mu) * 0.5 ** (d / half_life). For a fixed
half-life the curve is linear in (F0, mu), so each candidate half-life is an
ordinary least-squares fit and the half-life is chosen by profile likelihood.

The fit is compared with a flat line and a straight line. If the decay curve
does not beat them, the data cannot identify a half-life and the hypothesis
remains a story rather than a finding.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

HALF_LIVES = (7, 14, 21, 28, 35, 45, 60, 90, 120, 180)


@dataclass(frozen=True)
class CurveFit:
    """One fitted model with its Akaike information criterion."""

    name: str
    params: dict[str, float]
    rss: float
    aic: float


def _fit(design: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, float]:
    """Least-squares coefficients and residual sum of squares."""
    coef, *_ = np.linalg.lstsq(design, y, rcond=None)
    return coef, float(((y - design @ coef) ** 2).sum())


def _aic(rss: float, n: int, k: int) -> float:
    """Gaussian AIC with small-sample correction; ``k`` counts mean parameters."""
    params = k + 1  # plus the error variance
    return n * np.log(rss / n) + 2 * params + 2 * params * (params + 1) / max(n - params - 1, 1)


def fit_decay(days: np.ndarray, y: np.ndarray) -> CurveFit:
    """Best exponential carryover curve over the half-life grid."""
    best: CurveFit | None = None
    for half_life in HALF_LIVES:
        decay = 0.5 ** (days / half_life)
        coef, rss = _fit(np.column_stack([decay, 1 - decay]), y)
        fit = CurveFit(
            "carryover_decay",
            {"initial": coef[0], "equilibrium": coef[1], "half_life_days": float(half_life)},
            rss,
            _aic(rss, len(y), 3),
        )
        if best is None or fit.rss < best.rss:
            best = fit
    assert best is not None
    return best


def compare_models(days: np.ndarray, y: np.ndarray) -> list[CurveFit]:
    """Fit flat, linear and carryover-decay models; lowest AIC first."""
    days, y = np.asarray(days, dtype=float), np.asarray(y, dtype=float)
    n = len(y)
    flat_coef, flat_rss = _fit(np.ones((n, 1)), y)
    line_coef, line_rss = _fit(np.column_stack([np.ones(n), days]), y)
    fits = [
        CurveFit("flat", {"mean": flat_coef[0]}, flat_rss, _aic(flat_rss, n, 1)),
        CurveFit(
            "linear",
            {"intercept": line_coef[0], "slope_per_30_days": line_coef[1] * 30},
            line_rss,
            _aic(line_rss, n, 2),
        ),
        fit_decay(days, y),
    ]
    return sorted(fits, key=lambda fit: fit.aic)
