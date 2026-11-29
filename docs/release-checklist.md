# Release-readiness checklist (audit of 29 Nov 2026)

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
| Tests | Ready | 62 passing; ruff clean |
| Coverage | Partial | Research and model modules 45–100%. Pipeline CLIs are mostly integration-only (0%), exercised by the reproduction run |
| Dependency lock | Partial | `requirements-lock.txt` (Python 3.13). CI runs 3.11/3.12 unpinned |
| Deterministic seeds | Ready | Every random number generator is seeded (42; 7 in the audit) |
| AGENTS.md docstring and annotation rules | Partial | New modules comply. Pre-existing PR #2–5 modules still have about 60 strict-rule findings (D104, ANN401, two C901) |
| No credentials, raw data or fetcher in git history | Ready | History scan: the fetcher exists only in a local stash and the private tarball |
| Private artefacts preserved | Ready | Tarball delivered to the owner |
| Reviewable PR units | Ready | PR #6 split into stacked PRs |

## Publication
| Item | Status | Evidence |
|---|---|---|
| Site: accuracy, mobile, dark mode, error state, keyboard | Ready | `site/check_site.js`, 10/10 checks |
| Public deployment (Vercel) | **Blocked** | No FotMob permission for derived publication; the owner must sign off |
| Aggregate findings in the public repo | **Blocked / owner decision** | Docs contain only aggregates, but they are still derived from FotMob |
