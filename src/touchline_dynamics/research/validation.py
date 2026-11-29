"""Validation of the v1 'results ran ahead of performance' finding.

Three questions:
1. Does the residual survive a shot-level xPts model, not just Poisson on totals?
2. How surprising is the observed residual if every match were replayed from its
   own chances? (Monte Carlo tail P(simulated residual >= observed), which
   respects the dependence that overlapping rolling windows ignore.)
3. Which parts of the gap between goals and xG explain it: chance quality,
   shot placement, post-shot conversion, goalkeeping, penalties, own goals or red cards?
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from touchline_dynamics.models.expected_points import (
    expected_points,
    shot_outcome_probabilities,
)

DRAWS = 10_000
SEED = 42


def shot_xg_lists(shots: pd.DataFrame) -> dict[tuple[str, str], list[float]]:
    """Non-own-goal shot xG values grouped by (match, team)."""
    valid = shots[~shots["is_own_goal"].astype(bool)].dropna(subset=["xg"])
    return valid.groupby(["match_id", "team_id"])["xg"].apply(list).to_dict()


def add_shot_xpts(matches: pd.DataFrame, shots: pd.DataFrame) -> pd.DataFrame:
    """Add shot-level W/D/L probabilities and ``xpts_shot``."""
    lists = shot_xg_lists(shots)
    probs = [
        shot_outcome_probabilities(
            lists.get((r.match_id, r.team_id), []), lists.get((r.match_id, r.opponent_id), [])
        )
        for r in matches.itertuples()
    ]
    out = matches.copy()
    out[["p_win", "p_draw", "p_loss"]] = probs
    out["xpts_shot"] = [expected_points(p) for p in probs]
    return out


def simulate_points(matches: pd.DataFrame, draws: int = DRAWS, seed: int = SEED) -> np.ndarray:
    """Simulated points per match (draws x matches) from shot-level outcome probabilities."""
    rng = np.random.default_rng(seed)
    probs = matches[["p_win", "p_draw", "p_loss"]].to_numpy()
    uniform = rng.random((draws, len(matches)))
    win = uniform < probs[:, 0]
    draw = (~win) & (uniform < probs[:, 0] + probs[:, 1])
    return 3 * win + draw


def residual_test(window: pd.DataFrame, draws: int = DRAWS) -> dict[str, float]:
    """Observed points minus xPts over a window and its Monte Carlo tail probability."""
    observed = float((window["points"] - window["xpts_shot"]).sum())
    simulated = simulate_points(window, draws).sum(axis=1) - window["xpts_shot"].sum()
    return {
        "observed_residual": observed,
        "null_sd": float(simulated.std()),
        "null_ci95": [float(np.quantile(simulated, 0.025)), float(np.quantile(simulated, 0.975))],
        "p_sim_ge_observed": float((simulated >= observed).mean()),
        "matches": len(window),
    }


def block_percentile(league: pd.DataFrame, value: float, window: int, exclude: str) -> dict:
    """Percentile of ``value`` among non-overlapping ``window``-match blocks of other teams."""
    sums = []
    for _, group in league[league["team_id"] != exclude].groupby(["team_id"]):
        series = (group.sort_values("kickoff_utc")["points"] - group["xpts_shot"]).to_numpy()
        blocks = len(series) // window
        sums.extend(series[: blocks * window].reshape(blocks, window).sum(axis=1))
    sums = np.asarray(sums)
    return {"percentile": float((sums < value).mean()), "blocks": len(sums)}


def decompose(case: pd.DataFrame, shots: pd.DataFrame, team: str) -> pd.DataFrame:
    """Per-phase sums separating chance quality, placement, conversion and goalkeeping."""
    s = shots[shots["match_id"].isin(case["match_id"])].copy()
    s["own"] = s["is_own_goal"].astype(bool)
    s["goal"] = (s["outcome"] == "Goal") & ~s["own"]
    s["pen"] = s["situation"] == "Penalty"
    s["for_us"] = s["team_id"] == team
    s = s.merge(case[["match_id", "phase"]], on="match_id")
    on_target = s["xgot"].notna()
    rows = {}
    for (phase, ours), g in s.groupby(["phase", "for_us"]):
        t = on_target.loc[g.index]
        rows.setdefault(phase, {})
        side = "att" if ours else "def"
        rows[phase].update(
            {
                f"{side}_npxg": g.loc[~g["pen"], "xg"].sum(),
                f"{side}_pen_xg": g.loc[g["pen"], "xg"].sum(),
                f"{side}_placement": (g.loc[t, "xgot"] - g.loc[t, "xg"]).sum(),
                f"{side}_conversion": g["goal"].sum() - g.loc[t, "xgot"].sum(),
                f"{side}_own_goals_benefit": int(s.loc[s["own"] & (s["for_us"] != ours)].groupby("phase").size().get(phase, 0)),
            }
        )  # fmt: skip
    table = pd.DataFrame(rows).T
    table["gk_goals_prevented"] = -table["def_conversion"]
    counts = case.groupby("phase").agg(
        matches=("match_id", "count"), red_for=("red_cards", "sum"), red_against=("opp_red_cards", "sum")
    )  # fmt: skip
    return counts.join(table)
