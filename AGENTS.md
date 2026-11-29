# Engineering standards
Read docs/research-protocol.md and docs/physical-output.md before changing research code.
Keep pull requests focused on one research or engineering concern. Describe hypothesis, inputs, outputs, tests, limitations and data provenance. Avoid mega-PRs.
Use typed, small functions, explicit units, docstrings for public interfaces and comments for non-obvious statistical assumptions. Separate acquisition, parsing, features, estimation and presentation.
Do not commit restricted source data, credentials, raw snapshots or fabricated empirical results. Synthetic fixtures must be clearly labelled.
Run ruff check ., ruff format --check ., python -m pytest and the demo before review. No future-derived features in forecasts. Preserve missingness and do not call output fitness.

## Layout and dependency direction
| Path | Responsibility |
|---|---|
| `sources/` | Parse one provider. Parsers are pure functions. No fetcher is committed until permission is resolved. |
| `features/` | DataFrame in, new DataFrame out. Never mutate inputs. |
| `models/` | Small numeric models with no I/O. |
| `research/` | Statistical methods that test a stated hypothesis. |
| `pipeline/` | Orchestration and file I/O only. No statistics. |

## Concrete limits
- Functions stay under about 30 statements and cyclomatic complexity 8. Split anything that needs "step 2" comments.
- Name thresholds and windows as module constants. Record every analysis choice, and any later change to it, in `docs/decisions.md` before looking at its effect on conclusions.
- One concern per pull request, about 300 changed lines excluding data.
- New statistical code ships with a synthetic test whose answer can be checked by hand.

## Wording rules for findings
- Physical-output continuity is not proof of inherited conditioning. No detected decline is not proof that the outgoing manager contributed nothing.
- Report effect sizes with intervals. Do not rest a conclusion on significance alone, and give contradicting results the same prominence.
- Label post-transition samples under 10 matches "preliminary".
