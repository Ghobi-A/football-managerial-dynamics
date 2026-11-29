# Descriptive case study

Run the import first, using a complete and independently verified league fixture inventory. Then:

```bash
python -m touchline_dynamics.pipeline.analyze_case data/processed/run-001 configs/manchester_united.toml data/processed/case-001 --team-id 10260
```

The analysis refuses partial batches because managerial match numbers would otherwise be misleading. A complete manifest is not proof of actual complete league coverage; verify against independent fixtures. The pre-intervention physical reference requires at least 100 complete team-match rows and 20 distinct clubs, all from the baseline season, before the outgoing manager's departure, with recorded zero red cards on both sides. The composite uses PR #2's fixed weights. Score both teams against the same reference; do not score games with unknown or nonzero red-card counts. No imputed zeros. Raw physical metrics remain available even when composite scoring is excluded.

Phase assignment uses recorded coach, season, dates and chronological match counts. The outgoing final-ten view overlaps the outgoing full baseline. Interim, unexpected or missing coaches are explicitly excluded. Date and season definitions must be verified before interpretation. Case matches beyond cutoff are omitted. Match-count groups are not elapsed training exposure. The first seven post-preseason matches are pre-specified as a secondary comparison with later matches separately. Inspect unknown or unexpected coaches before interpreting numbered phases; unresolved mismatches may shift numbering.

The output includes per-match xG differential, npxG differential, independent-Poisson expected points based on realized xG (post-match diagnostic), shot quality, accuracy, passing completion, physical metrics, half-to-half output changes and a simple past-only opponent xG differential proxy. The opponent proxy uses the preceding five observed matches and requires three complete values, with a conservative three-hour availability gap. It is not a fitted opponent adjustment. Half changes are raw differences, not per-minute intensity or fitness estimates. Stoppage time, game state, and substitutions affect them.

Within-player comparisons restrict to recorded starters, non-goalkeepers, exact position IDs, at least 30 played minutes, no red cards, and at least two observed appearances in each phase per metric. Rates are minutes-weighted per 90. No pooling across roles, no causal or physiological claims. Position IDs are provider-specific and require validation across formations. Selection and availability bias remain.

Outputs: case_matches.csv, matched_players.csv and summary.json (reference parameters, metric-specific phase counts and means, excluded count, manifest hash). Further work: verify real coverage, model context-adjusted slopes with uncertainty, placebo and change-point sensitivity, and publish only permitted aggregate outputs.
