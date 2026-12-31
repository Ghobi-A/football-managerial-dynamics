# Roadmap

- [x] Phase 0: research question, Python package, data contract, baseline functions and CI configuration.
- [ ] Phase 1: verify appointments and case boundaries; source and license audit; reproducible match snapshots with manifests; schema and reciprocity tests.
- [ ] Phase 2: exploratory match analysis, provider definition checks, xPts residuals and opposition adjustment; freeze analysis settings.
- [ ] Phase 3: segmented regression, uncertainty, change points, placebo tests and conditional counterfactual analysis.
- [ ] Phase 4: player-level intensity/conditioning feasibility; fit a latent state only if identified; otherwise report limitations and sensitivity scenarios.
- [x] Phase 5: chronological prediction benchmarks, calibration and untouched holdout; select a documented Kaggle benchmark if suitable. Rebuilt by `make benchmark`. Holdout B to be scored after 2026/27 ends (May 2027) via score_future_holdout.py; Kaggle benchmark: not adopted (no dataset with documented closing odds, clear provenance and a valid licence; see `docs/decisions.md`).
- [ ] Phase 6: reproducible figures, research report and dashboard; independent reproduction and claims audit.

Gate: do not advance to empirical claims until data provenance and quality checks pass. Lock resolved dependencies and archive run configurations before publishing results.
