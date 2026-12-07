# Changelog

## Unreleased: Phase 5 close-out (2026-12-06)
- **`make benchmark`:** runs from raw Football-Data CSVs through the frozen `benchmark.py` to `data/processed/benchmark/results.json`. Also writes per-model reliability CSVs, `reports/figures/holdout_a_reliability.png`, and a diff of the model-card table against the results.
- **`make verify-frozen`:** checks the three frozen files against `frozen_spec.json` and fails on any mismatch. It runs in CI and before `make benchmark`.
- **Model card:** the Holdout A table is now rendered by `make model-card` and checked with `make model-card-check`.
- **Reproduction:** 41 of 42 table values reproduce at 3 d.p. One Δ Brier bound (Elo + logit, +0.021) did not reproduce; the table was regenerated from the code (+0.020) with the owner's approval. Holdout A is pinned to the 490-match snapshot. See `docs/audit/reproduction.md`.
- **Tests:** Holdout B guards (season incomplete, hash mismatch, on temporary copies), plus a synthetic Football-Data smoke run of the whole Phase 5 pipeline.
- **Kaggle:** not adopted. See `docs/decisions.md`.

## 1.0.0 (2026-11-30)
- **Findings:** a single canonical `docs/FINDINGS.md`, checked against the pipeline by `audit/reproduce.py`. Earlier drafts are archived.
- **Reproducibility:** `make reproduce` (or `python -m touchline_dynamics reproduce`) runs the full analysis from raw snapshots to the site data and the audit, in about 3.5 minutes.
- **Tests:** 65 tests, including a synthetic 20-team end-to-end pipeline run. Coverage is 81%, with a 78% floor in CI.
- **CI:**
  - Python 3.12 and 3.13, installed from `requirements-lock.txt`;
  - ruff with AGENTS.md rules (docstrings, annotations, complexity);
  - pip-audit;
  - Playwright site checks.
- **Site:** theme toggle, OG metadata, CSP and security headers, committed aggregate data, Vercel-ready.
- **Publication:** the owner chose to publish aggregates only (`docs/decisions.md`).
- **Python:** minimum raised to 3.12, because the pinned numpy 2.5 has no 3.11 build.

## 0.x
Research scaffold (PRs #2–5), first and second empirical passes, audit (PRs #6–11).
