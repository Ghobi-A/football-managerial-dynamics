# Analysis decisions log

Record each choice before inspecting its effect on conclusions. Changes need a dated entry with the reason.

| Date | Decision | Value | Reason |
|---|---|---|---|
| 2026-11-29 | Primary baseline | Amorim 2025/26 league matches (n=20) | Protocol: exclude his first season |
| 2026-11-29 | Carrick blocks | 1–5, 6–10, 11–17; post-preseason 1–7, 8+ | Set in PR #4 before data import |
| 2026-11-29 | POI weights | 0.20 / 0.30 / 0.25 / 0.25 | A priori, PR #2 |
| 2026-11-29 | Late-game threshold | minute ≥ 76 | Final quarter of regulation |
| 2026-11-29 | Within-player eligibility | outfield starters, ≥ 60 min, ≥ 3 apps per period | Avoid substitute per-90 inflation |
| 2026-11-29 | Equivalence bound (SESOI) | ±0.2 SD of per-90 high-intensity z | Conventional small effect; set before the equivalence test |
| 2026-11-29 | Monte Carlo draws | 10,000, seed 42 | Tail resolution of 1e-4 |
| 2026-11-29 | Prediction holdout | 2025/26 + 2026/27 to round 12 | Fixed before the first holdout scoring |
| 2026-11-29 | **Deviation:** Dixon-Coles/Poisson promoted-team prior (−0.3/+0.3) and ridge (1.0) | Added *after* the first holdout scoring | The first run gave probability 0 to two matches because promoted teams' parameters diverged. This is a bug fix, but the goal models' holdout is no longer strictly untouched. Rounds 13+ of 2026/27 will be the clean holdout for these models |
| 2026-11-30 | **Publication:** the project owner accepts the risk of publishing aggregate statistics derived from FotMob data | Aggregates only (`site/data/case_study.json`, docs) | No written FotMob permission is held. Raw pages, the fetcher and match-, player- or shot-level tables stay private. `tests/test_end_to_end.py` checks that the export contains no match-level rows. The decision is revisited if FotMob objects |
| 2026-12-06 | **Clarification:** Holdout A boundary | 2026/27 before 24 Nov 2026 (rounds 1–11; 490 matches in all) | Recorded after reproduction, not as a new choice; confirmed 2026-12-07. Including round 12 would redefine the holdout after its effect was seen in the diagnostic run. The frozen numbers were scored on this snapshot. Round 12 (27–29 Nov) was not in it, so it stays unscored and outside both holdouts. Holdout B still starts on 1 Dec 2026. See `docs/audit/reproduction.md` |
| 2026-12-06 | Kaggle benchmark | **Not adopted.** No suitable dataset found | The Premier League odds datasets on Kaggle are re-uploads of Football-Data.co.uk, which is already the primary source. They add no independent provenance. At least one widely mirrored dataset is labelled CC0, but upstream terms allow only private and academic use, so its licence is not credible. That dataset covers 2011–2021, ends before Holdout A, and its pre-match odds were not confirmed as closing prices. No dataset was found that combines documented pre-kickoff closing odds, clear provenance and a valid licence. Revisit if one appears |
| 2026-12-29 | Block percentile input validation | Require a positive window, a finite case residual and at least one complete comparison block with finite residuals throughout | Stop before writing an undefined percentile or counting missing comparisons as losses. Synthetic tests cover these conditions. |
