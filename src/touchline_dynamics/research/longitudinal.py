"""Exploratory segmented regression and penalized change-point search.

These are descriptive time-series models, not identified causal effects.
"""

from collections.abc import Sequence
from datetime import datetime
from math import log
from typing import Any

import numpy as np
import statsmodels.api as sm


def _inputs(
    times: Sequence[datetime], outcomes: Sequence[float], covariates: dict[str, Sequence[float]]
) -> tuple[np.ndarray, np.ndarray]:
    if len(times) != len(outcomes) or not times:
        raise ValueError("Times and outcomes must have equal nonzero lengths")
    if any(t.utcoffset() is None for t in times):
        raise ValueError("Times must be timezone aware")
    if any(a >= b for a, b in zip(times, times[1:], strict=False)):
        raise ValueError("Times must be strictly increasing")
    if set(covariates) & {"intercept", "time_weeks", "post", "post_weeks"}:
        raise ValueError("Reserved covariate names")
    if any(len(v) != len(times) for v in covariates.values()):
        raise ValueError("Covariate length mismatch")
    y = np.asarray(outcomes, dtype=float)
    x = (
        np.column_stack(list(covariates.values())).astype(float)
        if covariates
        else np.empty((len(times), 0))
    )
    if not np.isfinite(y).all() or not np.isfinite(x).all():
        raise ValueError("Model inputs must be complete and finite")
    return y, x


def _time(times: Sequence[datetime], intervention: datetime) -> np.ndarray:
    if intervention.utcoffset() is None:
        raise ValueError("Intervention must be timezone aware")
    return np.array([(t - intervention).total_seconds() / (7 * 86400) for t in times])


def _design(t: np.ndarray, covariates: np.ndarray, segmented: bool) -> np.ndarray:
    terms = [np.ones(len(t)), t]
    if segmented:
        terms.extend([(t >= 0).astype(float), np.maximum(t, 0)])
    return np.column_stack([*terms, covariates])


def _validate_design(x: np.ndarray, minimum_residual_df: int = 5) -> None:
    if len(x) - x.shape[1] < minimum_residual_df:
        raise ValueError("Insufficient residual degrees of freedom")
    if np.linalg.matrix_rank(x) < x.shape[1]:
        raise ValueError("Rank-deficient regression design")


def _contrast(fit: Any, vector: np.ndarray) -> dict[str, float]:
    test = fit.t_test(vector)
    interval = np.asarray(test.conf_int(alpha=0.05)).reshape(-1)
    return {
        "estimate": float(np.asarray(test.effect).item()),
        "se": float(np.asarray(test.sd).item()),
        "ci95_lower": float(interval[0]),
        "ci95_upper": float(interval[1]),
    }


def fit_segmented(
    times: Sequence[datetime],
    outcomes: Sequence[float],
    intervention: datetime,
    covariates: dict[str, Sequence[float]] | None = None,
    min_segment: int = 8,
    hac_lags: int = 2,
) -> dict:
    """OLS with match-order HAC covariance; elapsed time is measured in weeks."""
    covariates = covariates or {}
    y, controls = _inputs(times, outcomes, covariates)
    t = _time(times, intervention)
    pre, post = int(np.sum(t < 0)), int(np.sum(t >= 0))
    if min_segment < 4 or min(pre, post) < min_segment:
        raise ValueError("Insufficient observations on either side of intervention")
    if not 0 <= hac_lags < len(y):
        raise ValueError("Invalid HAC lag count")
    x = _design(t, controls, segmented=True)
    _validate_design(x)
    fit = sm.OLS(y, x).fit(
        cov_type="HAC", cov_kwds={"maxlags": hac_lags, "use_correction": True}, use_t=True
    )
    names = ["intercept", "time_weeks", "post", "post_weeks", *covariates]
    eye = np.eye(len(names))
    effect = eye[2] + 4 * eye[3]
    return {
        "n": len(y),
        "n_pre": pre,
        "n_post": post,
        "first_match": times[0].isoformat(),
        "last_match": times[-1].isoformat(),
        "intervention": intervention.isoformat(),
        "hac_lags": hac_lags,
        "r_squared": float(fit.rsquared) if np.isfinite(fit.rsquared) else None,
        "coefficients": {name: _contrast(fit, eye[i]) for i, name in enumerate(names)},
        "four_week_difference_from_pretrend": _contrast(fit, effect),
    }


def _bic(y: np.ndarray, x: np.ndarray, extra_parameters: int = 0) -> float:
    _validate_design(x)
    fitted = sm.OLS(y, x).fit()
    # Floor at machine precision relative to outcome scale to handle perfect fits.
    floor = np.finfo(float).eps * max(float(np.mean(y**2)), 1.0)
    mse = max(float(fitted.ssr) / len(y), floor)
    return len(y) * log(mse) + (x.shape[1] + extra_parameters) * log(len(y))


def scan_change_points(
    times: Sequence[datetime],
    outcomes: Sequence[float],
    covariates: dict[str, Sequence[float]] | None = None,
    min_segment: int = 8,
) -> dict:
    """Compare a no-break trend with segmented trends at candidate match dates.

    The searched break date counts as an additional BIC parameter. No
    post-selection confidence interval is claimed.
    """
    y, controls = _inputs(times, outcomes, covariates or {})
    if min_segment < 4 or len(y) < 2 * min_segment:
        raise ValueError("Insufficient observations for a change-point scan")
    null = _bic(y, _design(_time(times, times[0]), controls, segmented=False))
    candidates = []
    for i in range(min_segment, len(times) - min_segment + 1):
        try:
            score = _bic(y, _design(_time(times, times[i]), controls, segmented=True), 1)
        except ValueError:
            continue
        candidates.append({"date": times[i].isoformat(), "bic": score})
    if not candidates:
        raise ValueError("No identifiable change-point candidates")
    best = min(candidates, key=lambda row: row["bic"])
    return {
        "n": len(y),
        "null_bic": null,
        "selected_break": best["date"] if best["bic"] < null else None,
        "best_candidate": best,
        "bic_improvement": null - best["bic"],
        "candidates": candidates,
        "interpretation": "Exploratory search; not a Bayesian posterior or a causal estimate.",
    }
