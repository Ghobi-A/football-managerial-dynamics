# Release-readiness checklist (v1.0.0, 30 Nov 2026)

Status key: **Ready**, **Blocked** (with the reason), **Partial**, or **N/A**.

## Science
| Item | Status | Evidence |
|---|---|---|
| Headline numbers reproduced independently | Ready | `audit/reproduce.py`, 14/14 pass (`docs/audit/reproduction.md`) |
| Replay probability worded as conditional on chances and the model | Ready | findings-v2, paper, briefing, site |
| Decomposition sums to recorded goals (penalties and own goals separated) | Ready | `accounting_gap` test; exact on real data |
| Physical model: convergence, clustering, sensitivity, bounds | Ready | Converged; match-clustered intervals; minutes thresholds 45/60/75; top-3 players dropped; bounds ±0.1/0.2/0.3 |
| Continuity vs causal inheritance kept distinct | Ready | Wording audited across docs and site |
| Transitions: interim spells bridged; n = 15 and low power stated | Ready | `research/transitions.py` |
| Scenario intervals labelled as projection variability only | Ready | docs and site |
| Original hypothesis and contradicting results kept | Ready | paper §1, §4–5; findings-v1 kept as superseded |
| Causal effect of the transition | N/A | Not identified: the synthetic control failed its pre-fit gate |

## Prediction
| Item | Status | Evidence |
|---|---|---|
| Temporal leakage | Ready | Day-grouped feature updates; `tests/test_leakage.py`; metrics unchanged |
| Calibration and paired bootstrap against market | Ready | Reliability per class; log-loss and Brier differences |
| Goal-model specs frozen | Ready | `docs/models/frozen_spec.json` (SHA-256 of model code) |
| Holdout A labelled compromised | Ready | model cards, site, decisions log |
| Holdout B (Dec 2026 → end of season) untouched | Blocked | Season incomplete; the scorer refuses to run until it ends |
| Model cards | Ready | `docs/models/model-cards.md` |

## Engineering
| Item | Status | Evidence |
|---|---|---|
| Tests | Ready | 65 passing; ruff clean with AGENTS.md rules |
| Coverage | Ready | 81% total. A synthetic 20-team end-to-end test runs every pipeline stage. CI floor 78% |
| Dependency lock | Ready | `requirements-lock.txt` is used as constraints in CI on 3.12 and 3.13. pip-audit: no known vulnerabilities |
| Deterministic seeds | Ready | Every random number generator is seeded (42; 7 in the audit) |
| AGENTS.md docstring and annotation rules | Ready | Enforced by ruff (D1, ANN, C90 ≤ 10). Two pre-existing tested functions carry a documented C901 exception |
| No credentials, raw data or fetcher in git history | Ready | History scan: the fetcher exists only in a local stash and the private tarball |
| Private artefacts preserved | Ready | Tarball delivered to the owner |
| Reviewable PR units | Ready | PR #6 split into stacked PRs |

## Publication
| Item | Status | Evidence |
|---|---|---|
| Site: accuracy, mobile, dark mode, theme toggle, error state, keyboard, production CSP | Ready | `site/check_site.js`, 11/11 checks, also under the CSP preview |
| Public deployment (Vercel) | Ready (owner action) | Owner accepted publishing aggregates. CSP headers and site data are committed. The owner connects Vercel (root `site/`) |
| Aggregate findings in the public repo | Ready | Owner decision of 2026-11-30. A test checks the export has no match-level rows |

## Reproducibility
| Item | Status | Evidence |
|---|---|---|
| One command from raw data to site | Ready | `make reproduce`, about 3.5 minutes; audit 24/24 |
| Findings match the pipeline | Ready | Doc-consistency checks in `audit/reproduce.py` |
| Private data recoverable | Ready | Owner holds the tarball; restore steps in `data/README.md` |

## Remaining owner actions
- Connect the repository to Vercel.
- Review and merge the stacked PRs #7 → #11 into PR #5 (I cannot merge).
- Run `pipeline/score_future_holdout.py` after the 2026/27 season ends.
