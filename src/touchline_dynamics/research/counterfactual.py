"""Synthetic control on a smoothed performance series, with a defensibility gate.

United is matched to a weighted average of clubs that kept the same coach
throughout. Weights are non-negative and sum to one, fitted on the
pre-appointment period only. If the pre-period fit is poor relative to the
series' own variability, no effect is reported.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import minimize

MAX_RELATIVE_RMSPE = 0.5  # pre-fit RMSPE must be under half the treated series' SD


def fit_weights(treated: np.ndarray, donors: np.ndarray) -> np.ndarray:
    """Simplex-constrained least squares weights (donors: periods x units)."""
    k = donors.shape[1]
    result = minimize(
        lambda w: ((treated - donors @ w) ** 2).sum(),
        np.full(k, 1 / k),
        bounds=[(0, 1)] * k,
        constraints={"type": "eq", "fun": lambda w: w.sum() - 1},
        method="SLSQP",
    )
    return result.x


def synthetic_control(treated: np.ndarray, donors: np.ndarray, pre: int) -> dict:
    """Weights, pre-fit quality, the post-period gap and whether it is defensible."""
    w = fit_weights(treated[:pre], donors[:pre])
    synthetic = donors @ w
    gap = treated - synthetic
    rmspe_pre = float(np.sqrt((gap[:pre] ** 2).mean()))
    rmspe_post = float(np.sqrt((gap[pre:] ** 2).mean()))
    return {
        "weights": w.round(3).tolist(),
        "rmspe_pre": rmspe_pre,
        "rmspe_post": rmspe_post,
        "post_pre_ratio": rmspe_post / rmspe_pre,
        "mean_post_gap": float(gap[pre:].mean()),
        "defensible": bool(rmspe_pre < MAX_RELATIVE_RMSPE * treated[:pre].std()),
    }


def placebo_ratios(series: np.ndarray, pre: int) -> np.ndarray:
    """Post/pre RMSPE ratio for each unit treated as a placebo (series: periods x units)."""
    ratios = []
    for j in range(series.shape[1]):
        others = np.delete(series, j, axis=1)
        ratios.append(synthetic_control(series[:, j], others, pre)["post_pre_ratio"])
    return np.asarray(ratios)
