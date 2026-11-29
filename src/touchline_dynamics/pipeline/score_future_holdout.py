"""Score the reserved, untouched holdout: 2026/27 Premier League matches from 13 Dec 2026.

This refuses to run until (a) the 2026/27 season is complete in the Football-Data
file and (b) the model code still matches the frozen hashes in
``docs/models/frozen_spec.json``. Both guards exist so the evaluation stays honest.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

from touchline_dynamics.pipeline.benchmark import (
    goal_model_probs,
    load,
    market_probs,
    prematch_features,
    scores,
)

HOLDOUT_START = pd.Timestamp("2026-12-01")  # after the last match inspected (round 12)
SEASON_MATCHES = 380
SPEC = Path("docs/models/frozen_spec.json")


def file_hashes(paths: list[str]) -> dict[str, str]:
    """SHA-256 of each model source file."""
    return {p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}


def check_guards(raw: Path) -> None:
    """Raise unless the season is complete and the frozen specification is unchanged."""
    season = pd.read_csv(raw / "E0_2627.csv", encoding="utf-8-sig").dropna(subset=["HomeTeam"])
    if len(season) < SEASON_MATCHES:
        raise SystemExit(
            f"Holdout not complete: {len(season)}/{SEASON_MATCHES} matches. Do not score yet."
        )
    frozen = json.loads(SPEC.read_text())["sha256"]
    if file_hashes(list(frozen)) != frozen:
        raise SystemExit("Model code changed since freezing; the holdout would not be untouched.")


def run(raw: Path, out: Path) -> dict:
    """Score Elo-free goal models and market on the reserved holdout."""
    check_guards(raw)
    data = load(raw)
    data = data.join(prematch_features(data))
    mask = data.date >= HOLDOUT_START
    y = data.y[mask].to_numpy()
    result = {
        "poisson": scores(goal_model_probs(data, False)[mask.to_numpy()], y),
        "dixon_coles": scores(goal_model_probs(data, True)[mask.to_numpy()], y),
        "market": scores(market_probs(data)[mask.to_numpy()], y),
    }
    out.write_text(json.dumps(result, indent=1))
    return result


def main() -> None:
    """CLI: ``score_future_holdout RAW_DIR OUT_JSON``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    run(args.raw, args.out)


if __name__ == "__main__":
    main()
