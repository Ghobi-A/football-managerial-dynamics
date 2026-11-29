"""Run the physical-output investigation and write ``physical.json``."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from touchline_dynamics.pipeline.validate_case import manager_block
from touchline_dynamics.research.match_state import minutes_by_state
from touchline_dynamics.research.physical_models import (
    efficiency_model,
    equivalence_grid,
    fit_diagnostics,
    half_life_profile,
    match_cluster_bootstrap,
    minimum_detectable_effect,
    mixed_player_model,
    weighting_sensitivity,
)
from touchline_dynamics.research.within_player import add_position_zscores, qualifying_appearances

IDS = {"match_id": str, "team_id": str, "opponent_id": str, "player_id": str}
PRE_MATCH = "C(position_group) + is_home + prior_opponent_xgd"
MEDIATORS = " + possession + leading + trailing"
WEIGHTS = {
    "a_priori": {"distance_m": 0.20, "running_m": 0.30, "sprinting_m": 0.25, "sprint_count": 0.25},
    "equal": {"distance_m": 1, "running_m": 1, "sprinting_m": 1, "sprint_count": 1},
    "high_speed_only": {"running_m": 1, "sprinting_m": 1, "sprint_count": 1},
    "sprint_only": {"sprinting_m": 1, "sprint_count": 1},
    "no_distance": {"running_m": 0.30, "sprinting_m": 0.25, "sprint_count": 0.25},
}


def case_table(case_dir: Path, batch: Path, team: str) -> pd.DataFrame:
    """United matches with extended features, phases, controls and match state."""
    league = pd.read_csv(case_dir / "league_features.csv", dtype=IDS)
    phases = pd.read_csv(case_dir / "case_matches.csv", dtype=IDS)
    case = league[league.team_id == team].merge(
        phases[["match_id", "team_id", "phase", "prior_opponent_xgd"]], on=["match_id", "team_id"]
    )
    case = case[case.phase != "excluded"].copy()
    shots = pd.read_csv(batch / "shots.csv", dtype=IDS)
    state = minutes_by_state(shots, case)
    case = case.merge(state, on=["match_id", "team_id"])
    case["block"] = case["phase"].map(manager_block)
    case["is_home"] = case["is_home"].astype(str).eq("True").astype(int)
    return case.reset_index(drop=True)


def player_apps(batch: Path, case: pd.DataFrame, min_minutes: int = 60) -> pd.DataFrame:
    """Qualifying United starts with league-referenced per-90 z-scores and match context."""
    raw = pd.read_csv(batch / "player_match.csv", dtype=IDS)
    raw["started"] = raw["started"].astype(str).eq("True")
    apps = add_position_zscores(qualifying_appearances(raw, min_minutes))
    context = ["match_id", "team_id", "kickoff_utc", "block", "is_home", "prior_opponent_xgd", "possession", "leading", "trailing"]  # fmt: skip
    return apps.merge(case[context], on=["match_id", "team_id"]).dropna(
        subset=["prior_opponent_xgd"]
    )


def robustness(apps: pd.DataFrame, formula: str, batch: Path, case: pd.DataFrame) -> dict:
    """Diagnostics, match-clustered intervals and selection/threshold sensitivity."""
    term = "C(block, Treatment('amorim_2526'))[T.{}]"
    out = {"diagnostics": fit_diagnostics(apps, formula)}
    for block in ("carrick_2526", "carrick_2627"):
        out[f"cluster_bootstrap_{block}"] = match_cluster_bootstrap(
            apps, formula, term.format(block)
        )
    for minutes in (45, 75):
        alt = player_apps(batch, case, minutes)
        out[f"min_minutes_{minutes}"] = mixed_player_model(alt, formula)
    top = apps["player_id"].value_counts().index[:3]
    out["drop_top3_players"] = mixed_player_model(apps[~apps.player_id.isin(top)], formula)
    main = mixed_player_model(apps, formula)
    out["equivalence_by_bound"] = {
        b: equivalence_grid(main[b]["estimate"], main[b]["se"])
        for b in ("carrick_2526", "carrick_2627")
    }
    return out


def run(batch: Path, case_dir: Path, team: str) -> dict:
    """Compute every physical-output result."""
    case = case_table(case_dir, batch, team)
    apps = player_apps(batch, case)
    block = "C(block, Treatment('amorim_2526'))"
    pre = mixed_player_model(apps, f"z_high_intensity ~ {block} + {PRE_MATCH}")
    med = mixed_player_model(apps, f"z_high_intensity ~ {block} + {PRE_MATCH}{MEDIATORS}")
    carrick = case[case.block != "amorim_2526"]
    days = (pd.to_datetime(carrick.kickoff_utc) - pd.Timestamp("2026-01-13", tz="UTC")).dt.days
    passes = case["passes"] + case["opp_passes"]
    season = case["season"] == "2025/26"
    result = {
        "player_model_pre_match_controls": pre,
        "player_model_with_mediators": med,
        "mde_80pct_power": {
            k: minimum_detectable_effect(v["se"]) for k, v in pre.items() if k != "_meta"
        },
        "half_life_profile_poi_rel": half_life_profile(
            days.to_numpy(float),
            carrick["poi_rel"].to_numpy(float),
            np.array([7, 14, 21, 28, 35, 45, 60, 90, 120, 180, 270, 365.0]),
        ),  # fmt: skip
        "efficiency_xgd_on_poi_rel": efficiency_model(case.dropna(subset=["prior_opponent_xgd"])),
        "weighting_sensitivity_2526_carrick_minus_amorim_sd": weighting_sensitivity(
            case, WEIGHTS, season
        ),
        "poi_rel_corr_with_total_passes_proxy": float(np.corrcoef(case["poi_rel"], passes)[0, 1]),
        "second_half_by_block": case.groupby("block")[
            ["hsr_retention_rel", "late_xg", "late_xga", "leading", "trailing"]
        ]
        .mean()
        .round(3)
        .to_dict("index"),  # fmt: skip
    }
    result["robustness"] = robustness(
        apps, f"z_high_intensity ~ {block} + {PRE_MATCH}", batch, case
    )
    (case_dir / "physical.json").write_text(json.dumps(result, indent=1))
    return result


def main() -> None:
    """CLI: ``physical_case BATCH CASE_DIR --team-id ID``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("case_dir", type=Path)
    parser.add_argument("--team-id", required=True)
    args = parser.parse_args()
    run(args.batch, args.case_dir, args.team_id)


if __name__ == "__main__":
    main()
