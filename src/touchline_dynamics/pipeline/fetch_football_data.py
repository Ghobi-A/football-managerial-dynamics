"""Fetch Football-Data.co.uk Premier League CSVs for the Phase 5 benchmark.

Football-Data.co.uk permits private and academic use (``docs/source-register.md``);
the files stay under ``data/raw/`` and are never committed.

Holdout B (2026/27 from ``HOLDOUT_START``) must stay untouched, so rows dated on or
after that day are dropped before the 2026/27 file is written. Only the ``Date``
column is parsed to do this; no result or odds column is read. Once the season
has ended, ``score_future_holdout.py`` needs a full refetch with ``--full``.
"""

from __future__ import annotations

import argparse
import io
import urllib.request
from pathlib import Path

import pandas as pd

from touchline_dynamics.pipeline.benchmark import SEASONS

URL = "https://www.football-data.co.uk/mmz4281/{season}/E0.csv"
HOLDOUT_B_SEASON = "2627"
HOLDOUT_B_START = pd.Timestamp("2026-12-01")  # equal to score_future_holdout.HOLDOUT_START


def rows_before(text: str, cutoff: pd.Timestamp = HOLDOUT_B_START) -> str:
    """Return the CSV with every row dated on or after ``cutoff`` removed (Date column only)."""
    frame = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    dates = pd.to_datetime(frame["Date"], dayfirst=True, errors="coerce")
    return frame[dates < cutoff].to_csv(index=False)


def fetch(out: Path, full: bool = False) -> list[Path]:
    """Download every benchmark season to ``out/E0_<season>.csv``."""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for season in SEASONS:
        with urllib.request.urlopen(URL.format(season=season), timeout=60) as resp:  # noqa: S310
            text = resp.read().decode("utf-8-sig", errors="replace")
        if season == HOLDOUT_B_SEASON and not full:
            text = rows_before(text)
        path = out / f"E0_{season}.csv"
        path.write_text(text, encoding="utf-8")
        written.append(path)
    return written


def main() -> None:
    """CLI: ``fetch_football_data OUT_DIR [--full]``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "--full", action="store_true", help="keep Holdout B rows (only after the season ends)"
    )
    args = parser.parse_args()
    fetch(args.out, args.full)


if __name__ == "__main__":
    main()
