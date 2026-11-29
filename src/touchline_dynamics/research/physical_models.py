"""Physical-output models: partial pooling, equivalence, identifiability, efficiency.

These describe physical *output*. None of them measures fitness: a team can run
less because it holds the ball, defends deeper or leads, without being less fit.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

SESOI_SD = 0.2  # smallest effect of interest, decided before testing (docs/decisions.md)
LOG_LIK_DROP_95 = 1.92  # half of the chi-square(1) 95% quantile


def mixed_player_model(apps: pd.DataFrame, formula: str) -> dict[str, dict[str, float]]:
    """Random-intercept-per-player model; returns block contrasts against Amorim."""
    fit = smf.mixedlm(formula, apps, groups=apps["player_id"]).fit(reml=True)
    out = {}
    for name in fit.params.index:
        if name.startswith("C(block"):
            low, high = fit.conf_int().loc[name]
            out[name.split("T.")[-1].rstrip("]")] = {
                "estimate": float(fit.params[name]),
                "se": float(fit.bse[name]),
                "ci95": [float(low), float(high)],
                "tost": tost(float(fit.params[name]), float(fit.bse[name])),
            }
    out["_meta"] = {"players": int(apps["player_id"].nunique()), "appearances": len(apps)}
    return out


def tost(estimate: float, se: float, bound: float = SESOI_SD) -> dict[str, float | bool]:
    """Two one-sided tests for equivalence within +/- ``bound`` (normal approximation)."""
    p_lower = 1 - stats.norm.cdf((estimate + bound) / se)
    p_upper = stats.norm.cdf((estimate - bound) / se)
    p = max(p_lower, p_upper)
    return {"p_equivalence": float(p), "equivalent_within_bound": bool(p < 0.05), "bound": bound}


def minimum_detectable_effect(se: float, power: float = 0.8) -> float:
    """Effect size detectable with ``power`` at two-sided alpha 0.05 given a standard error."""
    return float((stats.norm.ppf(0.975) + stats.norm.ppf(power)) * se)


def half_life_profile(days: np.ndarray, y: np.ndarray, grid: np.ndarray) -> dict:
    """Profile log-likelihood of the carryover half-life and its 95% support range.

    If the supported range spans most of the grid, the half-life is not identified.
    """
    n, logliks = len(y), []
    for half_life in grid:
        decay = 0.5 ** (days / half_life)
        design = np.column_stack([decay, 1 - decay])
        coef, *_ = np.linalg.lstsq(design, y, rcond=None)
        rss = float(((y - design @ coef) ** 2).sum())
        logliks.append(-n / 2 * np.log(rss / n))
    logliks = np.asarray(logliks)
    supported = grid[logliks >= logliks.max() - LOG_LIK_DROP_95]
    return {
        "grid_days": grid.tolist(),
        "profile_loglik": (logliks - logliks.max()).round(3).tolist(),
        "supported_range_days": [float(supported.min()), float(supported.max())],
        "identified": bool(len(supported) < 0.5 * len(grid)),
    }


def efficiency_model(case: pd.DataFrame) -> dict[str, dict[str, float]]:
    """xG difference on relative POI by manager block, with venue and opponent controls.

    The interaction asks whether the same physical output bought more or less
    chance difference under each manager. No ratio to the index is taken.
    """
    fit = smf.ols(
        "xgd ~ poi_rel_c * C(block, Treatment('amorim_2526')) + is_home + prior_opponent_xgd",
        case.assign(poi_rel_c=case["poi_rel"] - 50),
    ).fit(cov_type="HC3")
    keep = [n for n in fit.params.index if "block" in n or n == "poi_rel_c"]
    ci = fit.conf_int()
    return {
        n: {"estimate": float(fit.params[n]), "ci95": [float(ci.loc[n, 0]), float(ci.loc[n, 1])]}
        for n in keep
    }


def weighting_sensitivity(
    case: pd.DataFrame, schemes: dict[str, dict[str, float]], season_mask: pd.Series
) -> dict[str, float]:
    """Carrick-minus-Amorim mean of a reweighted relative index within one season."""
    out = {}
    for name, weights in schemes.items():
        total = sum(weights.values())
        index = sum(
            w * case[f"logratio_{m}"] / case[f"logratio_{m}"].std() for m, w in weights.items()
        )
        index = index / total
        subset = case[season_mask]
        after = subset["block"] != "amorim_2526"
        out[name] = float(index[subset.index][after].mean() - index[subset.index][~after].mean())
    return out
