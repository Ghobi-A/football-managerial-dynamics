"""Spatial shot analysis by manager block; writes ``spatial.json`` and shot-map figures."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from touchline_dynamics.pipeline.validate_case import manager_block  # noqa: E402
from touchline_dynamics.research.spatial import (  # noqa: E402
    LATE_MINUTE,
    add_zones,
    vulnerability_index,
    zone_mix_permutation,
    zone_profile,
)

IDS = {"match_id": str, "team_id": str}
BLOCKS = ("amorim_2526", "carrick_2526", "carrick_2627")


def block_results(shots: pd.DataFrame, blocks: pd.Series, team: str) -> dict:
    """Attacking, defensive and late-concession zone profiles per block."""
    league_matches = shots["match_id"].nunique() * 2
    out = {}
    for name in BLOCKS:
        ids = blocks.index[blocks == name]
        here = shots[shots.match_id.isin(ids)]
        att, dfn = here[here.team_id == team], here[here.team_id != team]
        n = len(ids)
        out[name] = {
            "matches": n,
            "attack": zone_profile(att, n).round(3).to_dict("index"),
            "defence": zone_profile(dfn, n).round(3).to_dict("index"),
            "defence_late": zone_profile(dfn[dfn.minute >= LATE_MINUTE], n).round(3).to_dict("index"),
            "vulnerability_vs_league": vulnerability_index(dfn, shots, n, league_matches).round(2).to_dict(),
        }  # fmt: skip
    return out


def shot_maps(shots: pd.DataFrame, blocks: pd.Series, team: str, path: Path) -> None:
    """Shots for and against per block, marker area proportional to xG."""
    fig, axes = plt.subplots(2, 3, figsize=(12, 7), sharex=True, sharey=True)
    for col, name in enumerate(BLOCKS):
        here = shots[shots.match_id.isin(blocks.index[blocks == name])]
        for row, (label, side) in enumerate(
            (("For", here.team_id == team), ("Against", here.team_id != team))
        ):
            ax, s = axes[row, col], here[side]
            ax.scatter(s.x, s.y, s=s.xg * 300, alpha=0.35, color="#b3261e" if row else "#1f4e79")
            ax.set_xlim(60, 105)
            ax.set_ylim(0, 68)
            ax.set_title(f"{name} — {label} ({len(s)} shots)", fontsize=9)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)


def run(batch: Path, case_dir: Path, team: str, figures: Path) -> dict:
    """Compute spatial results and write outputs."""
    shots = add_zones(pd.read_csv(batch / "shots.csv", dtype=IDS))
    phases = pd.read_csv(case_dir / "case_matches.csv", dtype=IDS)
    phases = phases[phases.phase != "excluded"]
    blocks = phases.set_index("match_id")["phase"].map(manager_block)
    ours = shots[shots.team_id == team]
    result = {
        "blocks": block_results(shots, blocks, team),
        "attack_zone_mix_amorim_vs_carrick_2526": zone_mix_permutation(ours, blocks, BLOCKS[0], BLOCKS[1]),
        "attack_zone_mix_amorim_vs_carrick_2627": zone_mix_permutation(ours, blocks, BLOCKS[0], BLOCKS[2]),
        "defence_zone_mix_amorim_vs_carrick_2627": zone_mix_permutation(
            shots[shots.team_id != team], blocks, BLOCKS[0], BLOCKS[2]
        ),
    }  # fmt: skip
    (case_dir / "spatial.json").write_text(json.dumps(result, indent=1))
    shot_maps(shots, blocks, team, figures / "shot_maps_by_block.png")
    return result


def main() -> None:
    """CLI: ``spatial_case BATCH CASE_DIR --team-id ID [--figures DIR]``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("case_dir", type=Path)
    parser.add_argument("--team-id", required=True)
    parser.add_argument("--figures", type=Path, default=Path("reports/figures"))
    args = parser.parse_args()
    run(args.batch, args.case_dir, args.team_id, args.figures)


if __name__ == "__main__":
    main()
