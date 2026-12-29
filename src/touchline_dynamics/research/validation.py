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
    if window <= 0:
        raise ValueError("window must contain at least one match")
    if not np.isfinite(value):
        raise ValueError("case residual must be finite")
    sums = []
    for _, group in league[league["team_id"] != exclude].groupby(["team_id"]):
        ordered = group.sort_values("kickoff_utc")
        series = (ordered["points"] - ordered["xpts_shot"]).to_numpy()
        blocks = len(series) // window
        sums.extend(series[: blocks * window].reshape(blocks, window).sum(axis=1))
    if not sums:
        raise ValueError("no complete comparison blocks")
    if not np.isfinite(sums).all():
        raise ValueError("comparison blocks contain missing or non-finite residuals")
    sums = np.asarray(sums)
    return {"percentile": float((sums < value).mean()), "blocks": len(sums)}


def _side_components(g: pd.DataFrame) -> dict[str, float]:
    """Goal accounting for one side's non-own-goal shots.

    Identity: npxg + placement + conversion = non-penalty goals, because misses
    and posts carry xGOT = 0. Penalties are kept apart as xG and conversion.
    """
    pen, goal = g["situation"] == "Penalty", g["outcome"] == "Goal"
    xgot = g["xgot"].fillna(0.0)
    return {
        "npxg": g.loc[~pen, "xg"].sum(),
        "placement": (xgot - g["xg"])[~pen].sum(),
        "conversion": goal[~pen].sum() - xgot[~pen].sum(),
        "pen_xg": g.loc[pen, "xg"].sum(),
        "pen_conversion": goal[pen].sum() - g.loc[pen, "xg"].sum(),
    }


def decompose(case: pd.DataFrame, shots: pd.DataFrame, team: str) -> pd.DataFrame:
    """Per-phase goal accounting for and against ``team``.

    For each side: npxG, shot placement (xGOT - xG, off-target shots count as
    xGOT 0), post-shot conversion (goals - xGOT), penalty xG and conversion,
    and own goals credited to that side. ``gk_goals_prevented`` is minus the
    opponents' non-penalty conversion. Components sum to recorded goals.
    """
    s = shots[shots["match_id"].isin(case["match_id"])].merge(
        case[["match_id", "phase"]], on="match_id"
    )
    own = s["is_own_goal"].astype(bool)
    ours = s["team_id"] == team
    rows = {}
    for phase, g in s.groupby("phase"):
        o, us = own.loc[g.index], ours.loc[g.index]
        att = _side_components(g[~o & us])
        dfn = _side_components(g[~o & ~us])
        rows[phase] = {
            **{f"att_{k}": v for k, v in att.items()},
            **{f"def_{k}": v for k, v in dfn.items()},
            "att_own_goals": int((o & ~us & (g["outcome"] == "Goal")).sum()),
            "def_own_goals": int((o & us & (g["outcome"] == "Goal")).sum()),
        }
    table = pd.DataFrame(rows).T
    table["gk_goals_prevented"] = -table["def_conversion"]
    counts = case.groupby("phase").agg(
        matches=("match_id", "count"),
        goals_for=("goals_for", "sum"),
        goals_against=("goals_against", "sum"),
        red_for=("red_cards", "sum"),
        red_against=("opp_red_cards", "sum"),
    )
    return counts.join(table)


def accounting_gap(table: pd.DataFrame) -> pd.Series:
    """Recorded goals minus the sum of attacking components (should be zero)."""
    parts = [
        "att_npxg",
        "att_placement",
        "att_conversion",
        "att_pen_xg",
        "att_pen_conversion",
        "att_own_goals",
    ]
    return table["goals_for"] - table[parts].sum(axis=1)
