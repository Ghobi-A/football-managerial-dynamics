"""Pressing and physical-output falloff across Carrick's tenure; writes ``falloff.json``."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from touchline_dynamics.research.falloff import (  # noqa: E402
    PHYSICAL,
    PRESSING,
    add_falloff_metrics,
    block_means,
    step_change,
    tenure_trend,
)

IDS = {"match_id": str, "team_id": str, "opponent_id": str}
BLOCKS = {
    "outgoing_baseline": "Amorim 25/26", "incoming_1_5": "Carrick 1–5", "incoming_6_10": "Carrick 6–10",
    "incoming_11_plus": "Carrick 11–17", "post_preseason_1_7": "Carrick 26/27 1–7",
    "post_preseason_8_plus": "Carrick 26/27 8–10",
}  # fmt: skip


def case_table(case_dir: Path, team: str) -> pd.DataFrame:
    """United matches with falloff metrics, phases and tenure index."""
    league = add_falloff_metrics(pd.read_csv(case_dir / "league_features.csv", dtype=IDS))
    phases = pd.read_csv(case_dir / "case_matches.csv", dtype=IDS)
    case = league[league.team_id == team].merge(
        phases[["match_id", "team_id", "phase", "prior_opponent_xgd"]], on=["match_id", "team_id"]
    )
    case = case[case.phase.isin(BLOCKS)].sort_values("kickoff_utc").reset_index(drop=True)
    case["block"] = case["phase"].map(BLOCKS)
    case["is_home"] = case["is_home"].astype(str).eq("True").astype(int)
    carrick = case["phase"] != "outgoing_baseline"
    case.loc[carrick, "tenure_match"] = range(1, int(carrick.sum()) + 1)
    return case


def trends(case: pd.DataFrame) -> dict:
    """Tenure trends for the whole Carrick spell and for 2026/27 alone."""
    carrick = case[case["phase"] != "outgoing_baseline"]
    season = carrick[carrick["phase"].str.startswith("post")]
    out = {}
    for metric in [*PRESSING, *PHYSICAL]:
        out[metric] = {
            "whole_tenure": tenure_trend(carrick, metric),
            "whole_tenure_with_possession": tenure_trend(carrick, metric, with_possession=True),
            "season_2627": tenure_trend(season, metric),
        }
    return out


def steps(case: pd.DataFrame) -> dict:
    """Amorim 2025/26 against Carrick 2025/26, and Carrick 2025/26 against 2026/27."""
    amorim = case["phase"] == "outgoing_baseline"
    c1 = case["phase"].str.startswith("incoming")
    c2 = case["phase"].str.startswith("post")
    return {
        m: {
            "amorim_to_carrick_2526": step_change(case, m, amorim, c1),
            "carrick_2526_to_2627": step_change(case, m, c1, c2),
        }
        for m in [*PRESSING, *PHYSICAL]
    }


def figure(case: pd.DataFrame, path: Path) -> None:
    """Match-by-match round-standardised pressing and high-speed running with 5-match means."""
    fig, axes = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    for ax, metric, label in ((axes[0], "def_actions_per_100_opp_passes", "Pressing: defensive actions per 100 opponent passes (z)"),
                              (axes[1], "high_speed_m", "High-speed running vs same-round teams (z)")):  # fmt: skip
        z = case[f"z_{metric}"]
        ax.bar(
            range(len(z)),
            z,
            color=["#1d4e6e" if p == "outgoing_baseline" else "#c2410c" for p in case.phase],
            alpha=0.5,
        )
        ax.plot(range(len(z)), z.rolling(5, min_periods=3).mean(), color="#14202e")
        ax.axhline(0, color="grey", lw=0.5)
        ax.set_title(label, fontsize=10)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)


def run(case_dir: Path, team: str, figures: Path) -> dict:
    """Compute and write falloff results."""
    case = case_table(case_dir, team)
    result = {
        "definitions": {**PRESSING, **PHYSICAL},
        "block_means": {m: block_means(case, m) for m in [*PRESSING, *PHYSICAL]},
        "trends": trends(case),
        "step_changes": steps(case),
        "possession_by_block": case.groupby("block", sort=False)["possession"]
        .mean()
        .round(1)
        .to_dict(),
    }
    (case_dir / "falloff.json").write_text(json.dumps(result, indent=1))
    figure(case, figures / "falloff_pressing_running.png")
    return result


def main() -> None:
    """CLI: ``falloff_case CASE_DIR --team-id ID``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_dir", type=Path)
    parser.add_argument("--team-id", required=True)
    parser.add_argument("--figures", type=Path, default=Path("reports/figures"))
    args = parser.parse_args()
    run(args.case_dir, args.team_id, args.figures)


if __name__ == "__main__":
    main()
