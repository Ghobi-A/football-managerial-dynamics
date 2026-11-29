"""Validation pass for the v1 findings: shot-level xPts, Monte Carlo tails, decomposition."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from touchline_dynamics.research.match_state import validate_scores
from touchline_dynamics.research.validation import (
    add_shot_xpts,
    block_percentile,
    decompose,
    residual_test,
)

IDS = {"match_id": str, "team_id": str, "opponent_id": str}
HONEYMOON_LENGTHS = (5, 10, 12, 15, 17)  # sensitivity of the "bounce" window


def manager_block(phase: str) -> str:
    """Collapse phases into Amorim, Carrick 2025/26 and Carrick 2026/27."""
    if phase == "outgoing_baseline":
        return "amorim_2526"
    return "carrick_2526" if phase.startswith("incoming") else "carrick_2627"


def run(batch: Path, case_dir: Path, team: str) -> dict:
    """Write ``validation.json`` into ``case_dir`` and return it."""
    matches = pd.read_csv(batch / "match_team.csv", dtype=IDS)
    shots = pd.read_csv(batch / "shots.csv", dtype=IDS)
    matches["points"] = 3 * (matches.goals_for > matches.goals_against) + (
        matches.goals_for == matches.goals_against
    )
    league = add_shot_xpts(matches, shots)
    phases = pd.read_csv(case_dir / "case_matches.csv", dtype=IDS)
    case = league[league.team_id == team].merge(
        phases[["match_id", "team_id", "phase", "xpts_postmatch"]], on=["match_id", "team_id"]
    )
    case = case[case.phase != "excluded"].sort_values("kickoff_utc")
    case["block"] = case["phase"].map(manager_block)
    honeymoon = case[case.block == "carrick_2526"]
    main = residual_test(honeymoon)
    blocks = decompose(case.assign(phase=case["block"]), shots, team)
    result = {
        "score_reconstruction_match_rate": validate_scores(shots, matches),
        "poisson_residual": float((honeymoon.points - honeymoon.xpts_postmatch).sum()),
        "shot_level": main,
        "non_overlapping_block_percentile": block_percentile(
            league, main["observed_residual"], len(honeymoon), team
        ),
        "window_sensitivity": {k: residual_test(honeymoon.head(k)) for k in HONEYMOON_LENGTHS},
        "by_block": {b: residual_test(g) for b, g in case.groupby("block")},
        "decomposition_per_match": blocks.div(blocks["matches"], axis=0).round(4).to_dict("index"),
    }
    (case_dir / "validation.json").write_text(json.dumps(result, indent=1))
    return result


def main() -> None:
    """CLI: ``validate_case BATCH CASE_DIR --team-id ID``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("case_dir", type=Path)
    parser.add_argument("--team-id", required=True)
    args = parser.parse_args()
    run(args.batch, args.case_dir, args.team_id)


if __name__ == "__main__":
    main()
