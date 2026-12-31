"""Export aggregate-only results for the static site (``site/data/case_study.json``).

Only per-phase means, zone summaries and model results leave this script. No
match-level or player-level rows are exported. Deploying the output publicly
still requires the data-permission sign-off recorded in ``docs/source-register.md``.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import pandas as pd

from touchline_dynamics.research.scenarios import scenario_gain
from touchline_dynamics.research.spatial import add_zones

IDS = {"match_id": str, "team_id": str}
CENTRAL_FACTORS = (1.0, 0.9, 0.8, 0.7, 0.62, 0.5)
SELECTION_LEVELS = (0.0, 0.5, 1.0)  # share of the way back to Amorim's shot mix


def league_zone_rates(batch: Path) -> dict[str, float]:
    """xG per team-match by zone for the league-average team (all matches)."""
    shots = add_zones(pd.read_csv(batch / "shots.csv", dtype=IDS))
    team_matches = 2 * shots["match_id"].nunique()
    return (shots.groupby("zone")["xg"].sum() / team_matches).round(4).to_dict()


def scenario_grid(batch: Path, team: str) -> list[dict]:
    """Season-equivalent xPts gains over a grid of defensive and shot-selection changes."""
    shots = add_zones(pd.read_csv(batch / "shots.csv", dtype=IDS))
    matches = pd.read_csv(batch / "match_team.csv", dtype=IDS)
    ids = matches[(matches.team_id == team) & (matches.season == "2026/27")].match_id
    here = shots[shots.match_id.isin(ids)]
    grid = []
    for central in CENTRAL_FACTORS:
        for level in SELECTION_LEVELS:
            att = {"outside_box": 1 - 0.25 * level, "central_box": 1 + 0.12 * level}
            gain = scenario_gain(here, team, att, {"central_box": central})
            grid.append({"central_factor": central, "selection_level": level, **gain})
    return grid


def _clean(value: object) -> object:
    """Replace NaN/inf with None so the output is strict JSON."""
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_clean(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def run(batch: Path, case_dir: Path, team: str, out: Path) -> dict:
    """Assemble the site payload from the analysis JSON files."""
    load = lambda name: json.loads((case_dir / name).read_text())  # noqa: E731
    extended, validation = load("extended.json"), load("validation.json")
    physical, spatial = load("physical.json"), load("spatial.json")
    counter = load("counterfactual.json")
    payload = {
        "phases": extended["phases"],
        "validation": {k: validation[k] for k in ("shot_level", "poisson_residual", "window_sensitivity", "by_block", "decomposition_per_match", "non_overlapping_block_percentile")},
        "physical": {k: physical[k] for k in ("player_model_pre_match_controls", "mde_80pct_power", "weighting_sensitivity_2526_carrick_minus_amorim_sd", "robustness")},
        "half_life": {k: physical["half_life_profile_poi_rel"][k] for k in ("grid_days", "profile_loglik", "identified")},
        "spatial": {**spatial, "league_zone_xg_pm": league_zone_rates(batch)},
        "transitions": [{k: t[k] for k in ("team", "incoming", "first_match", "bounce_points_minus_xpts", "bounce_xgd_adj_change")} for t in counter["transitions"]],
        "scenarios": load("scenarios.json"),
        "falloff": {k: load("falloff.json")[k] for k in ("block_means", "step_changes", "trends", "possession_by_block")},
        "scenario_grid": scenario_grid(batch, team),
    }  # fmt: skip
    bench = case_dir.parent / "benchmark" / "benchmark.json"
    if bench.exists():
        full = json.loads(bench.read_text())
        payload["benchmark"] = full["holdout"]
        payload["benchmark_reliability"] = full["holdout_reliability"]
        payload["benchmark_ci"] = full["holdout_logloss_diff_vs_market_ci95"]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(_clean(payload), allow_nan=False))
    return payload


def main() -> None:
    """CLI: ``export_site BATCH CASE_DIR --team-id ID [--out PATH]``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("case_dir", type=Path)
    parser.add_argument("--team-id", required=True)
    parser.add_argument("--out", type=Path, default=Path("site/data/case_study.json"))
    args = parser.parse_args()
    run(args.batch, args.case_dir, args.team_id, args.out)


if __name__ == "__main__":
    main()
