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


EQUIVALENCE_BOUNDS = (0.1, 0.2, 0.3)
BOOT_DRAWS = 200


def fit_diagnostics(apps: pd.DataFrame, formula: str) -> dict[str, float | bool]:
    """Convergence, player variance share and lag-1 within-player residual correlation."""
    fit = smf.mixedlm(formula, apps, groups=apps["player_id"]).fit(reml=True)
    resid = pd.Series(fit.resid, index=apps.index)
    ordered = apps.assign(r=resid).sort_values(["player_id", "kickoff_utc"])
    lag = ordered.groupby("player_id")["r"].shift()
    player_var = float(fit.cov_re.iloc[0, 0])
    return {
        "converged": bool(fit.converged),
        "player_variance_share": player_var / (player_var + float(fit.scale)),
        "lag1_residual_corr": float(ordered["r"].corr(lag)),
    }


def match_cluster_bootstrap(
    apps: pd.DataFrame, formula: str, term: str, draws: int = BOOT_DRAWS
) -> dict:
    """Percentile interval for one block contrast, resampling whole matches.

    Players in the same match share opponent, weather and game state, so the
    model-based standard error can be too small; resampling matches respects that.
    """
    rng = np.random.default_rng(42)
    matches = apps["match_id"].unique()
    groups = {m: g for m, g in apps.groupby("match_id")}
    estimates = []
    for _ in range(draws):
        sample = pd.concat(
            [
                groups[m].assign(match_id=f"{m}_{i}")
                for i, m in enumerate(rng.choice(matches, len(matches)))
            ],
            ignore_index=True,
        )
        try:
            fit = smf.mixedlm(formula, sample, groups=sample["player_id"]).fit(reml=True)
            estimates.append(fit.params.get(term, np.nan))
        except (np.linalg.LinAlgError, ValueError):
            continue
    low, high = np.nanquantile(estimates, [0.025, 0.975])
    return {
        "ci95": [float(low), float(high)],
        "successful_draws": int(np.isfinite(estimates).sum()),
    }


def equivalence_grid(estimate: float, se: float) -> dict[str, bool]:
    """Whether equivalence holds at each candidate bound (reported, not re-chosen)."""
    return {f"±{b}": tost(estimate, se, b)["equivalent_within_bound"] for b in EQUIVALENCE_BOUNDS}
