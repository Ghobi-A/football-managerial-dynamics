"""Build an import manifest from the local FotMob cache and audit it independently.

Expected match IDs come from FotMob's own league fixture list. That list is then
reconciled against Football-Data.co.uk results, a separately maintained source,
on (date, home team, away team, score). Team names differ between the two
providers, so the crosswalk is learned from matches that agree on date and score.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

PERMISSION_NOTE = (
    "UNVERIFIED. Cached public FotMob pages for private non-commercial research. "
    "No written permission held; raw data must not be redistributed."
)


def fotmob_fixtures(league_file: Path) -> list[dict]:
    """Finished, non-cancelled fixtures from one cached FotMob league page."""
    props = json.loads(gzip.decompress(league_file.read_bytes()))
    fixtures = []
    for match in props["fixtures"]["allMatches"]:
        status = match["status"]
        if status.get("finished") and not status.get("cancelled"):
            home, away = (int(x) for x in status["scoreStr"].split(" - "))
            fixtures.append(
                {
                    "match_id": str(match["id"]),
                    "date": status["utcTime"][:10],
                    "home": match["home"]["name"],
                    "away": match["away"]["name"],
                    "score": (home, away),
                }
            )
    return fixtures


def football_data_rows(path: Path) -> list[dict]:
    """Results from a Football-Data.co.uk season CSV (dates are dd/mm/yyyy, UK time)."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = [r for r in csv.DictReader(handle) if r.get("HomeTeam")]
    return [
        {
            "date": datetime.strptime(r["Date"], "%d/%m/%Y").date().isoformat(),
            "home": r["HomeTeam"],
            "away": r["AwayTeam"],
            "score": (int(r["FTHG"]), int(r["FTAG"])),
        }
        for r in rows
    ]


def learn_crosswalk(fotmob: list[dict], other: list[dict]) -> dict[str, str]:
    """Map FotMob team names to Football-Data names via date-and-score agreement."""
    votes: dict[str, Counter] = {}
    by_key: dict[tuple, list[dict]] = {}
    for row in other:
        by_key.setdefault((row["date"], row["score"]), []).append(row)
    for fixture in fotmob:
        for row in by_key.get((fixture["date"], fixture["score"]), []):
            votes.setdefault(fixture["home"], Counter())[row["home"]] += 1
            votes.setdefault(fixture["away"], Counter())[row["away"]] += 1
    return {name: counter.most_common(1)[0][0] for name, counter in votes.items()}


def reconcile(fotmob: list[dict], other: list[dict]) -> dict:
    """Count fixtures present in both, only in FotMob, and only in Football-Data."""
    names = learn_crosswalk(fotmob, other)
    theirs = {(r["home"], r["away"]): r for r in other}
    matched, score_conflicts, fotmob_only = 0, [], []
    for fixture in fotmob:
        key = (names.get(fixture["home"]), names.get(fixture["away"]))
        row = theirs.pop(key, None)
        if row is None:
            fotmob_only.append(fixture["match_id"])
        elif row["score"] != fixture["score"]:
            score_conflicts.append(fixture["match_id"])
        else:
            matched += 1
    return {
        "matched": matched,
        "score_conflicts": score_conflicts,
        "fotmob_only": fotmob_only,
        "football_data_only": [f"{h} v {a}" for h, a in theirs],
    }


def manifest_entries(fixtures: list[dict], cache: Path, season: str) -> list[dict]:
    """Manifest rows for cached matches; retrieval time is the cache file's mtime."""
    entries = []
    for fixture in fixtures:
        path = cache / "matches" / f"{fixture['match_id']}.json.gz"
        if not path.exists():
            continue
        mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
        entries.append(
            {
                "match_id": fixture["match_id"],
                "path": str(path.relative_to(cache.parent)),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "retrieved_at": mtime.isoformat(),
                "finished": True,
                "season": season,
            }
        )
    return entries


def build(raw: Path, seasons: dict[str, Path]) -> dict:
    """Write ``raw/manifest.json`` and return the independent reconciliation report."""
    cache = raw / "fotmob"
    expected, entries, audit = [], [], {}
    for season, fd_csv in seasons.items():
        slug = season.replace("/", "-")
        fixtures = fotmob_fixtures(cache / "leagues" / f"47_{slug}.json.gz")
        expected += [f["match_id"] for f in fixtures]
        entries += manifest_entries(fixtures, cache, f"{season[:4]}/{season[-2:]}")
        report = reconcile(fixtures, football_data_rows(fd_csv))
        audit[season] = {"fotmob_finished": len(fixtures), **report}
    manifest = {
        "source": "fotmob",
        "permission_reference": PERMISSION_NOTE,
        "expected_completed_match_ids": expected,
        "matches": entries,
    }
    (raw / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return audit


def main() -> None:
    """CLI: ``build_manifest RAW_DIR SEASON=FD_CSV [SEASON=FD_CSV ...]``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("seasons", nargs="+", help="e.g. 2025/2026=path/E0_2526.csv")
    args = parser.parse_args()
    seasons = dict(item.split("=", 1) for item in args.seasons)
    audit = build(args.raw, {k: Path(v) for k, v in seasons.items()})
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
