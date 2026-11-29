# Recovered match import pipeline

This reconstructs the pure parsing portion of the interrupted external coding session. The session log described a partial cache, not a committed dataset. No real snapshots are bundled. Do not fetch or publish restricted data without documented permission.

The importer consumes authorized decoded match page JSON, including the gzip-trimmed format from the earlier session (general, header.teams, content.stats/playerStats/shotmap/lineup). It also accepts a full Next.js JSON object with props.pageProps. It does not retrieve pages. Claude's original `sprints` column is mapped to the canonical `sprint_count` used by the POI. Half-level metrics retain both teams' values. Provider metric definitions, coordinates and speed thresholds still need independent confirmation.

Create a local manifest under data/raw with source, permission reference, expected completed fixture IDs, and a matches list. Example (replace placeholders with actual authorized files and independently verified fixture metadata; not real observations):

```json
{
  "source": "fotmob",
  "permission_reference": "documented authorization reference",
  "expected_completed_match_ids": ["example-id"],
  "matches": [
    {
      "match_id": "example-id",
      "path": "fotmob/matches/example-id.json.gz",
      "sha256": "SHA-256 of exact compressed file bytes",
      "retrieved_at": "2026-11-29T00:00:00+00:00",
      "finished": true,
      "season": "2025/26"
    }
  ]
}
```

Record expected IDs from an independently checked fixture inventory, not from downloaded files. The manifest is a declaration, not verification of legal rights or fixture completion. Never guess retrieval timestamps. If the original cache is unavailable or unlicensed, substitute a permitted source with an adapter rather than silently filling missing observations.

```bash
python -m touchline_dynamics.pipeline.import_matches data/raw/manifest.json data/processed/run-001
```

The command verifies source declaration, hashes, expected IDs, reciprocal team records, foreign team IDs, unique players/shots, scores and timestamps. It writes match_team.csv, player_match.csv, shots.csv and coverage.json into a new output directory only after validation. It refuses missing expected IDs unless --allow-partial is specified. Partial runs must not be interpreted as league coverage. The per-season audit counts complete physical and xG rows and known coaches; absent measurements remain blank, never zero. Missing player/shot blocks are not proof that no players/shots existed. A subsequent quality gate must compare fixture coverage, shot counts/xG totals, minutes, player/team totals and provider definitions before inference.

Data remains outside Git. PPDA is not available in this export mapping and must not be invented from unrelated statistics.
