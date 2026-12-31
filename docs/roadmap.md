# Roadmap

Status on 31 December 2026: `[x]` done, `[~]` partly done, `[ ]` not started. The
[release checklist](release-checklist.md) points to the evidence.

- [x] Phase 0: research question, Python package, data contract, baseline functions and CI configuration.
- [~] Phase 1: appointments, case boundaries, match parsers and checked imports are done ([match import](match-import.md), [manager timeline](manager-timeline.md)). FotMob has not given written permission, so raw data stay private and only aggregate statistics are published ([permission status](source-register.md#permission-status)).
- [~] Phase 2: exploratory match analysis, xPts residuals and opposition adjustment are done ([findings](FINDINGS.md)). The [source register](source-register.md) still lists the provider's metric definitions to confirm.
- [x] Phase 3: segmented regression, change points, placebo checks and a synthetic control. The synthetic control failed its pre-fit check, so no causal effect is identified ([details](archive/findings-v2.md)).
- [x] Phase 4: the same players' physical output compared across managers, with match-clustered intervals. The conditioning half-life cannot be identified from these data: 7 to 365 days all fit ([findings](FINDINGS.md)).
- [x] Phase 5: chronological prediction benchmarks, calibration and untouched holdout; select a documented Kaggle benchmark if suitable. Rebuilt by `make benchmark`. Holdout B to be scored after 2026/27 ends (May 2027) via score_future_holdout.py; Kaggle benchmark: not adopted (no dataset with documented closing odds, clear provenance and a valid licence; see `docs/decisions.md`).
- [x] Phase 6: figures, [findings](FINDINGS.md) and [site](https://ghobi-a.github.io/Portfolio/projects/touchline-dynamics/index.html) are published, and the headline numbers are [reproduced independently](audit/reproduction.md).

Gate: do not advance to empirical claims until data provenance and quality checks pass. Lock resolved dependencies and archive run configurations before publishing results.
