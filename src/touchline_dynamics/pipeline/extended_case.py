"""Extended case-study analysis on top of ``analyze_case`` output.

Adds opponent adjustment, opponent-relative physical output, late-game chance
difference, league placebo references, Bayesian change points, a carryover
decay fit and same-player comparisons. Writes one JSON file of results.
"""

from __future__ import annotations

import argparse
import json
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

from touchline_dynamics.features.late_game import add_late_game
from touchline_dynamics.features.opponent import add_opponent_adjusted
from touchline_dynamics.features.physical_relative import add_half_retention, add_relative_poi
from touchline_dynamics.models.expected_points import expected_points, outcome_probabilities
from touchline_dynamics.research.association import within_team_slope
from touchline_dynamics.research.bayes_changepoint import detect_change
from touchline_dynamics.research.carryover_fit import compare_models
from touchline_dynamics.research.placebo import percentile_rank, placebo_break, rolling_window_sums
from touchline_dynamics.research.within_player import (
    add_position_zscores,
    bootstrap_mean_ci,
    paired_change,
    qualifying_appearances,
)

IDS = {"match_id": str, "team_id": str, "opponent_id": str, "player_id": str}
PHASES = [
    "outgoing_baseline",
    "incoming_1_5",
    "incoming_6_10",
    "incoming_11_plus",
    "post_preseason_1_7",
    "post_preseason_8_plus",
]
PHASE_METRICS = [
    "points", "xpts", "points_minus_xpts", "xgd", "npxgd", "xgd_adj", "xg_adj", "xga_adj",
    "opp_strength", "poi_rel", "running_m", "sprint_count", "hsr_retention_rel", "late_xgd",
]  # fmt: skip
CARRICK_SEASON_MATCHES = 17  # Carrick's 2025/26 league matches, the "honeymoon" window


def league_table(batch: Path, weights: dict[str, float]) -> pd.DataFrame:
    """League-wide match-team table with every extended feature."""
    matches = pd.read_csv(batch / "match_team.csv", dtype=IDS)
    shots = pd.read_csv(batch / "shots.csv", dtype=IDS)
    matches["points"] = np.select(
        [matches.goals_for > matches.goals_against, matches.goals_for == matches.goals_against],
        [3, 1],
        0,
    )
    matches["xpts"] = [
        expected_points(outcome_probabilities(a, b))
        for a, b in zip(matches["xg"], matches["opp_xg"], strict=True)
    ]
    matches["points_minus_xpts"] = matches["points"] - matches["xpts"]
    matches["xgd"] = matches["xg"] - matches["opp_xg"]
    matches["npxgd"] = matches["npxg"] - matches["opp_npxg"]
    matches = add_opponent_adjusted(matches)
    matches = add_relative_poi(add_half_retention(matches), weights)
    return add_late_game(matches, shots)


def phase_table(case: pd.DataFrame) -> dict:
    """Mean and bootstrap 95% interval of each metric in each phase."""
    table = {}
    for phase in PHASES:
        rows = case[case["phase"] == phase]
        table[phase] = {"matches": len(rows)}
        for metric in PHASE_METRICS:
            values = rows[metric].dropna().to_numpy()
            low, high = bootstrap_mean_ci(values)
            table[phase][metric] = {"mean": float(values.mean()), "ci95": [low, high]}
    return table


def changepoints(case: pd.DataFrame) -> dict:
    """Bayesian single change point for key series across both managers."""
    series = case[case["phase"].isin(PHASES)].sort_values("kickoff_utc")
    out = {}
    for metric in ("xgd_adj", "points_minus_xpts", "poi_rel", "running_m"):
        values = series[metric].to_numpy(dtype=float)
        result = detect_change(values, min_segment=5)
        out[metric] = {
            "prob_change": result.prob_change,
            "most_likely_after": series["kickoff_utc"].iloc[result.most_likely],
            "posterior_mass_within_3_matches_of_appointment": float(
                result.posterior[
                    np.abs(result.candidates - (series["phase"] == "outgoing_baseline").sum() + 1)
                    <= 3
                ].sum()
            ),
        }
    return out


def carryover(case: pd.DataFrame, appointment: str) -> dict:
    """Compare flat, linear and decay models for Carrick-era physical and xG series."""
    carrick = case[case["phase"].str.startswith(("incoming", "post_preseason"))]
    days = (
        pd.to_datetime(carrick["kickoff_utc"]) - pd.Timestamp(appointment, tz="UTC")
    ).dt.days.to_numpy()
    out = {}
    for metric in ("poi_rel", "running_m", "xgd_adj"):
        y = carrick[metric].to_numpy(dtype=float)
        keep = ~np.isnan(y)
        out[metric] = [
            {"model": f.name, "aic": f.aic, "params": {k: float(v) for k, v in f.params.items()}}
            for f in compare_models(days[keep], y[keep])
        ]
    return out


def placebos(league: pd.DataFrame, case: pd.DataFrame, team: str, appointment: str) -> dict:
    """Where United's honeymoon and transition break sit among all other teams."""
    honeymoon = case[case["phase"].str.startswith("incoming")]
    observed = float(honeymoon["points_minus_xpts"].sum())
    windows = rolling_window_sums(league, "points_minus_xpts", len(honeymoon), team)
    out = {
        "honeymoon_points_minus_xpts": observed,
        "honeymoon_matches": len(honeymoon),
        "league_window_percentile": percentile_rank(observed, windows),
        "league_windows": len(windows),
    }
    season = case.loc[case["phase"] == "outgoing_baseline", "season"].iloc[0]
    base = case[case["season"] == season]
    after = base["kickoff_utc"] >= appointment
    for metric in ("xgd_adj", "poi_rel", "points_minus_xpts"):
        effect = float(base.loc[after, metric].mean() - base.loc[~after, metric].mean())
        reference = placebo_break(league, metric, appointment, season, team)
        out[f"break_{metric}"] = {
            "united_post_minus_pre": effect,
            "league_percentile": percentile_rank(effect, reference),
            "other_teams": len(reference),
        }
    return out


def players(batch: Path, case: pd.DataFrame) -> dict:
    """Same-player high-intensity z-score changes from Amorim's baseline."""
    raw = pd.read_csv(batch / "player_match.csv", dtype=IDS)
    raw["started"] = raw["started"].map({True: True, "True": True}).fillna(False)
    apps = add_position_zscores(qualifying_appearances(raw))
    apps = apps.merge(case[["match_id", "team_id", "phase"]], on=["match_id", "team_id"])
    apps["block"] = apps["phase"].map(
        lambda p: "amorim" if p == "outgoing_baseline"
        else "carrick_2526" if p.startswith("incoming")
        else "carrick_2627" if p.startswith("post") else None
    )  # fmt: skip
    apps["phase"] = apps["block"]
    out = {}
    for after in ("carrick_2526", "carrick_2627"):
        for metric in ("z_high_intensity", "z_distance_m"):
            table = paired_change(apps, "amorim", after, metric)
            low, high = bootstrap_mean_ci(table["change"].to_numpy())
            out[f"{after}_{metric}"] = {
                "players": len(table),
                "mean_change_sd": float(table["change"].mean()),
                "ci95": [low, high],
                "per_player": table[["player", "before", "after", "change"]]
                .round(3)
                .to_dict("records"),
            }
    return out


def run(batch: Path, case_dir: Path, config: Path, team: str) -> dict:
    """Compute every extended result and write ``extended.json`` in ``case_dir``."""
    with config.open("rb") as handle:
        settings = tomllib.load(handle)
    appointment = settings["study"]["incoming_appointment_date"]
    league = league_table(batch, settings["physical_output"]["weights"])
    phases = pd.read_csv(case_dir / "case_matches.csv", dtype=IDS)[["match_id", "team_id", "phase"]]
    case = league[league["team_id"] == team].merge(phases, on=["match_id", "team_id"])
    case = case.sort_values("kickoff_utc")
    result = {
        "phases": phase_table(case),
        "changepoints": changepoints(case),
        "carryover_fits": carryover(case, appointment),
        "placebos": placebos(league, case, team, appointment),
        "same_players": players(batch, case),
        "association_poi_rel_vs_xgd": within_team_slope(league, "poi_rel", "xgd"),
        "association_hsr_retention_vs_late_xgd": within_team_slope(
            league, "hsr_retention_rel", "late_xgd"
        ),
    }
    (case_dir / "extended.json").write_text(json.dumps(result, indent=1, default=str))
    league.to_csv(case_dir / "league_features.csv", index=False)
    return result


def main() -> None:
    """CLI: ``extended_case BATCH CASE_DIR CONFIG --team-id ID``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("case_dir", type=Path)
    parser.add_argument("config", type=Path)
    parser.add_argument("--team-id", required=True)
    args = parser.parse_args()
    run(args.batch, args.case_dir, args.config, args.team_id)


if __name__ == "__main__":
    main()
