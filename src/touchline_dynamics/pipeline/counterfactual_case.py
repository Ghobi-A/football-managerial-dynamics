"""League transitions, synthetic control and change-point prior sensitivity."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from touchline_dynamics.research import bayes_changepoint as bcp
from touchline_dynamics.research.counterfactual import placebo_ratios, synthetic_control
from touchline_dynamics.research.transitions import bootstrap_corr, transition_table

IDS = {"match_id": str, "team_id": str, "opponent_id": str, "player_id": str}
SMOOTH = 5  # rolling matches for the synthetic-control series
SEASON = "2025/26"
APPOINTMENT = "2026-01-13"
PRIOR_SCALES = (0.25, 1.0, 4.0)  # multiples of the series variance for the IG scale


def donor_panel(league: pd.DataFrame, team: str) -> tuple[pd.DataFrame, int]:
    """Season-round panel of smoothed opponent-adjusted xGD for United and stable-coach clubs."""
    data = league[league.season == SEASON].sort_values("kickoff_utc").copy()
    data["n"] = data.groupby("team_id").cumcount()
    stable = data.groupby("team_id")["coach"].nunique() == 1
    keep = set(stable[stable].index) | {team}
    panel = data[data.team_id.isin(keep)].pivot(index="n", columns="team_id", values="xgd_adj")
    panel = panel.rolling(SMOOTH, min_periods=SMOOTH).mean().dropna()
    first_post = data[(data.team_id == team) & (data.kickoff_utc >= APPOINTMENT)]["n"].min()
    return panel, int((panel.index < first_post).sum())


def counterfactual(league: pd.DataFrame, team: str) -> dict:
    """Synthetic control for United with in-space placebo ranking."""
    panel, pre = donor_panel(league, team)
    donors = panel.drop(columns=team)
    result = synthetic_control(panel[team].to_numpy(), donors.to_numpy(), pre)
    ratios = placebo_ratios(donors.to_numpy(), pre)
    result.update(
        {"donors": list(donors.columns), "pre_periods": pre, "post_periods": len(panel) - pre}
    )
    result["placebo_rank"] = float((ratios >= result["post_pre_ratio"]).mean())
    return result


def prior_sensitivity(case: pd.DataFrame) -> dict:
    """Change-point probability under alternative inverse-gamma scale priors."""
    out = {}
    original = bcp.log_marginal
    for metric in ("xgd_adj", "points_minus_xpts", "poi_rel"):
        values = case[metric].to_numpy(float)
        for scale in PRIOR_SCALES:
            bcp.log_marginal = lambda v, m, var, s=scale: original(v, m, var * s)
            res = bcp.detect_change(values, min_segment=5)
            out[f"{metric}@{scale}"] = {
                "prob_change": res.prob_change,
                "after_index": res.most_likely,
            }
        bcp.log_marginal = original
    return out


def run(batch: Path, case_dir: Path, team: str) -> dict:
    """Write ``counterfactual.json``."""
    league = pd.read_csv(case_dir / "league_features.csv", dtype=IDS)
    players = pd.read_csv(batch / "player_match.csv", dtype=IDS)
    table = transition_table(league, players)
    phases = pd.read_csv(case_dir / "case_matches.csv", dtype=IDS)
    case = league.merge(phases[["match_id", "team_id", "phase"]], on=["match_id", "team_id"])
    case = case[case.phase != "excluded"].sort_values("kickoff_utc")
    predictors = ["out_poi_rel", "out_xgd_adj", "out_points_minus_xpts", "squad_continuity"]
    result = {
        "transitions": table.round(3).to_dict("records"),
        "bounce_points_vs_predictors": {
            p: bootstrap_corr(table[p], table["bounce_points_minus_xpts"]) for p in predictors
        },
        "bounce_xgd_vs_predictors": {
            p: bootstrap_corr(table[p], table["bounce_xgd_adj_change"]) for p in predictors
        },
        "league_mean_bounce_points_minus_xpts": float(table["bounce_points_minus_xpts"].mean()),
        "synthetic_control": counterfactual(league, team),
        "changepoint_prior_sensitivity": prior_sensitivity(case),
    }
    (case_dir / "counterfactual.json").write_text(json.dumps(result, indent=1, default=str))
    return result


def main() -> None:
    """CLI: ``counterfactual_case BATCH CASE_DIR --team-id ID``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("case_dir", type=Path)
    parser.add_argument("--team-id", required=True)
    args = parser.parse_args()
    run(args.batch, args.case_dir, args.team_id)


if __name__ == "__main__":
    main()
