"""Incremental falloff in pressing and team physical output across a tenure.

Each metric is standardised against the other teams playing in the *same
season and round*, which removes league-wide weekly drift (weather, fixture
congestion, end-of-season fatigue). Trends are then estimated over the
incoming coach's matches with venue and opponent controls, and with possession
added separately because a team that keeps the ball presses and sprints less
by construction.

PPDA here is a whole-pitch proxy (opponent passes per tackle, interception or
foul). True PPDA counts only actions in the opponent's 60% of the pitch, so the
level is not comparable with Opta; the within-league ranking is.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

HAC_LAGS = 2
PRESSING = {
    "ppda_proxy": "higher = less pressing",
    "def_actions_per_100_opp_passes": "higher = more pressing",
    "opp_pass_completion": "higher = opponents under less pressure",
}
PHYSICAL = {
    "high_speed_m": "running + sprinting distance",
    "sprint_count": "number of sprints",
    "distance_m": "total distance",
}


def add_falloff_metrics(league: pd.DataFrame) -> pd.DataFrame:
    """Add pressing and physical metrics plus round-standardised ``z_`` versions."""
    out = league.copy()
    out["ppda_proxy"] = out["opp_passes"] / (out["tackles"] + out["interceptions"] + out["fouls"])
    out["def_actions_per_100_opp_passes"] = (
        100 * (out["tackles"] + out["interceptions"]) / out["opp_passes"]
    )
    out["opp_pass_completion"] = out["opp_accurate_passes"] / out["opp_passes"]
    out["high_speed_m"] = out["running_m"] + out["sprinting_m"]
    groups = [out["season"], out["round"]]
    for metric in [*PRESSING, *PHYSICAL]:
        grouped = out[metric].groupby(groups)
        out[f"z_{metric}"] = (out[metric] - grouped.transform("mean")) / grouped.transform("std")
    return out


def tenure_trend(case: pd.DataFrame, metric: str, with_possession: bool = False) -> dict:
    """Change in a round-standardised metric per 10 matches of the tenure (HAC errors)."""
    formula = f"z_{metric} ~ tenure_match + is_home + prior_opponent_xgd"
    formula += " + possession" if with_possession else ""
    data = case.dropna(subset=[f"z_{metric}", "prior_opponent_xgd"])
    fit = smf.ols(formula, data).fit(cov_type="HAC", cov_kwds={"maxlags": HAC_LAGS})
    low, high = fit.conf_int().loc["tenure_match"]
    return {
        "per_10_matches": float(10 * fit.params["tenure_match"]),
        "ci95": [float(10 * low), float(10 * high)],
        "p_value": float(fit.pvalues["tenure_match"]),
        "n": int(fit.nobs),
    }


def block_means(case: pd.DataFrame, metric: str, block: str = "block") -> dict[str, dict]:
    """Mean round-standardised metric per block with a bootstrap 95% interval."""
    rng = np.random.default_rng(42)
    out = {}
    for name, group in case.groupby(block, sort=False):
        values = group[f"z_{metric}"].dropna().to_numpy()
        boot = rng.choice(values, (4000, len(values))).mean(axis=1)
        out[name] = {
            "mean": float(values.mean()),
            "ci95": [float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))],
            "n": len(values),
        }
    return out


def step_change(
    case: pd.DataFrame, metric: str, before: pd.Series, after: pd.Series, draws: int = 5000
) -> dict:
    """Difference in mean round-standardised metric (after - before) with a permutation p-value."""
    a = case.loc[before, f"z_{metric}"].dropna().to_numpy()
    b = case.loc[after, f"z_{metric}"].dropna().to_numpy()
    observed = b.mean() - a.mean()
    pooled = np.r_[a, b]
    rng = np.random.default_rng(42)
    null = []
    for _ in range(draws):
        perm = rng.permutation(pooled)
        null.append(perm[len(a) :].mean() - perm[: len(a)].mean())
    boot = [rng.choice(b, len(b)).mean() - rng.choice(a, len(a)).mean() for _ in range(draws)]
    return {
        "difference": float(observed),
        "ci95": [float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))],
        "p_permutation": float((np.abs(null) >= abs(observed)).mean()),
        "n_before": len(a),
        "n_after": len(b),
    }
