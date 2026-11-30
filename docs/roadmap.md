# Roadmap

Status as of 30 Nov 2026. `[x]` done, `[~]` work done but blocked or partial, `[ ]` not started.
Evidence for each item is in [`release-checklist.md`](release-checklist.md).

- [x] Phase 0: research question, Python package, data contract, baseline functions and CI configuration.
- [~] Phase 1: appointments, case boundaries, match parsers and provenance-controlled import are done (`docs/match-import.md`, `docs/manager-timeline.md`). **The source and licence audit is not passed:** FotMob's terms of use (22 Oct 2026) prohibit reproduction or redistribution of its data without written consent, and bulk retrieval. Permission has not been obtained.
- [~] Phase 2: exploratory match analysis, xPts residuals and opposition adjustment are done (`docs/findings-v1.md`, `docs/findings-v2.md`). Gated by Phase 1.
- [~] Phase 3: segmented regression, change points, placebo checks and a gated synthetic control are done. The synthetic control failed its pre-fit gate, so no causal effect is identified. Gated by Phase 1.
- [~] Phase 4: matched-player physical-output models with match-clustered intervals are done. Equivalence holds for Carrick 2025/26 only; 2026/27 is inconclusive. Gated by Phase 1.
- [~] Phase 5: Elo and Dixon-Coles chronological benchmarks, calibration and frozen specs are done. Holdout A is labelled compromised. **Holdout B (Dec 2026 to season end) is untouched until the season ends.**
- [~] Phase 6: figures, paper, briefing, model cards and site are done, and the headline numbers are reproduced 14/14 (`docs/audit/reproduction.md`). **Public release is blocked** pending FotMob permission.

Gate: do not advance to empirical claims until data provenance and quality checks pass. The provenance gate (Phase 1 licence audit) is currently **not met**.
