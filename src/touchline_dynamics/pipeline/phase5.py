"""Phase 5 orchestration: raw Football-Data CSVs to every published benchmark number.

Steps: stage the raw season files (dropping any Holdout B rows), run the frozen
``benchmark.run`` (features, expanding-window development folds, Holdout A
scoring, metrics and the 2,000-draw seed-42 bootstraps), then write
``results.json`` and one reliability-curve CSV per model. This module only moves
files; every statistic comes from ``benchmark.py``, which is not modified.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import pandas as pd

from touchline_dynamics.pipeline import benchmark
from touchline_dynamics.pipeline.fetch_football_data import HOLDOUT_B_SEASON, rows_before

BOOTSTRAP = {"draws": 2000, "seed": 42, "interval": "95% paired match bootstrap"}
HOLDOUT_A_STATUS = "COMPROMISED"
# The frozen Holdout A numbers were scored on a snapshot that ended with round 11
# (last match 23 Nov 2026, 490 matches in all). Round 12 (27-29 Nov) was never
# scored and is excluded so that the published results are reproduced, not changed.
# See docs/audit/reproduction.md (Phase 5) and docs/decisions.md.
HOLDOUT_A_END = pd.Timestamp("2026-11-24")
HOLDOUT_B_STATUS = "UNTOUCHED: not loaded, scored or inspected by this pipeline"


def stage_raw(raw: Path, staged: Path) -> dict[str, str]:
    """Copy each season file into ``staged``; return the SHA-256 of each raw input.

    The 2026/27 file is cut at ``HOLDOUT_A_END``, which also guarantees that no
    Holdout B row is staged even if the raw copy holds them.
    """
    staged.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for season in benchmark.SEASONS:
        src = raw / f"E0_{season}.csv"
        hashes[src.name] = hashlib.sha256(src.read_bytes()).hexdigest()
        dst = staged / src.name
        if season == HOLDOUT_B_SEASON:
            text = rows_before(src.read_text(encoding="utf-8-sig"), HOLDOUT_A_END)
            dst.write_text(text, encoding="utf-8")
        else:
            shutil.copyfile(src, dst)
    return hashes


def reliability_tables(curves: dict) -> dict[str, pd.DataFrame]:
    """One long table per model: class, bin, mean forecast, observed frequency."""
    tables = {}
    for model, by_class in curves.items():
        rows = [
            {"class": c, "bin": b, "mean_forecast": f, "observed_frequency": o}
            for c, bins in by_class.items()
            for b, (f, o) in enumerate(bins)
        ]
        tables[model] = pd.DataFrame(rows)
    return tables


def run(raw: Path, out: Path) -> dict:
    """Run the whole Phase 5 benchmark and write ``out/results.json``."""
    out.mkdir(parents=True, exist_ok=True)
    staged = out / "staged_raw"
    hashes = stage_raw(raw, staged)
    result = benchmark.run(staged, out / "benchmark.json")
    result["holdout_a_status"] = HOLDOUT_A_STATUS
    result["holdout_b_status"] = HOLDOUT_B_STATUS
    result["holdout_a_end_exclusive"] = HOLDOUT_A_END.date().isoformat()
    result["bootstrap"] = BOOTSTRAP
    result["raw_sha256"] = hashes
    (out / "results.json").write_text(json.dumps(result, indent=1))
    curves = out / "reliability"
    curves.mkdir(exist_ok=True)
    for model, table in reliability_tables(result["holdout_reliability"]).items():
        table.to_csv(curves / f"{model}.csv", index=False)
    return result


def main() -> None:
    """CLI: ``phase5 RAW_DIR OUT_DIR``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    run(args.raw, args.out)


if __name__ == "__main__":
    main()
