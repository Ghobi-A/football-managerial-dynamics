"""Evidence-anchored xPts scenarios for United's 2026/27 matches; writes ``scenarios.json``.

Each target level comes from an observed United period or the league average
(see ``spatial.json``), not from a guess about what coaching can achieve.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from touchline_dynamics.research.scenarios import scenario_gain
from touchline_dynamics.research.spatial import add_zones

IDS = {"match_id": str, "team_id": str}
SEASON = "2026/27"
# (attack zone scaling, defence zone scaling); ratios are target / current xG per match by zone
SCENARIOS = {
    "central_box_defence_to_carrick_2526_level": ({}, {"central_box": 0.66 / 1.06, "six_yard": 0.35 / 0.40}),
    "wide_box_defence_to_league_average": ({}, {"wide_box": 1 / 1.42}),
    "shot_selection_outside_share_to_amorim": ({"outside_box": 0.75, "central_box": 1.12}, {}),
    "finishing_plus_10pct_reference_only": ({"six_yard": 1.1, "central_box": 1.1}, {}),
    "combined_defence_and_selection": (
        {"outside_box": 0.75, "central_box": 1.12},
        {"central_box": 0.66 / 1.06, "six_yard": 0.35 / 0.40, "wide_box": 1 / 1.42},
    ),
}  # fmt: skip


def run(batch: Path, case_dir: Path, team: str) -> dict:
    """Score every scenario on the team's matches in ``SEASON``."""
    shots = add_zones(pd.read_csv(batch / "shots.csv", dtype=IDS))
    matches = pd.read_csv(batch / "match_team.csv", dtype=IDS)
    ids = matches[(matches.team_id == team) & (matches.season == SEASON)].match_id
    here = shots[shots.match_id.isin(ids)]
    result = {name: scenario_gain(here, team, a, d) for name, (a, d) in SCENARIOS.items()}
    (case_dir / "scenarios.json").write_text(json.dumps(result, indent=1))
    return result


def main() -> None:
    """CLI: ``scenario_case BATCH CASE_DIR --team-id ID``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("case_dir", type=Path)
    parser.add_argument("--team-id", required=True)
    args = parser.parse_args()
    run(args.batch, args.case_dir, args.team_id)


if __name__ == "__main__":
    main()
