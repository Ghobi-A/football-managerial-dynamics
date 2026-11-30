# Touchline Dynamics

**Beyond the Scoreline — managerial carryover, tactical evolution and performance regression in professional football.**

A research-driven football analytics framework investigating managerial transitions, inherited physical conditioning, tactical evolution and underlying performance regression through Bayesian modelling, causal inference and machine learning.

## Research question

Did Manchester United's transition from Rúben Amorim to Michael Carrick produce sustainable underlying improvement, or did an initial results uplift partly reflect inherited conditions and subsequent regression? The case study is a starting point for a wider Premier League transition framework, not a predetermined conclusion.

**Status:** audited second empirical pass (29 Nov 2026) on 500 validated Premier League matches. Headline numbers reproduced independently (14/14). Final prediction holdout (Dec 2026 to end of season) is untouched until the season ends.

- **Start here:** [Findings v2](docs/findings-v2.md) · [Briefing](docs/briefing.md) · [Paper](reports/paper.md) · [Release checklist](docs/release-checklist.md)

- [Research protocol](docs/research-protocol.md): hypotheses, estimands, confounding and falsification.
- [Data contract](docs/data-contract.md): canonical grain and feature timing.
- [Source register](docs/source-register.md): candidate sources and licensing gates.
- [Roadmap](docs/roadmap.md): milestones and acceptance criteria.

## Quick start

Python 3.11 or 3.12:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest
ruff check .
ruff format --check .
python -m touchline_dynamics demo
```

The demo uses hypothetical xG values, never real match observations. Install optional research dependencies with `python -m pip install -e ".[research]"`.

## Architecture

```text
configs/             case study parameters
data/                local raw/interim/processed data (not committed)
docs/                protocol, contracts, provenance, milestones
src/touchline_dynamics/
  data/              canonical schema and ingestion boundaries
  features/          past-only feature generation
  models/            expected-points baseline and conditioning sensitivity
  evaluation/        probabilistic scoring and temporal validation
  research/          intervention design
notebooks/           exploratory workflow
reports/             research paper and generated outputs
dashboard/           future presentation layer
tests/               deterministic unit tests
.github/workflows/   continuous integration
```

## Scientific boundaries

Results, chance quality, pressing behaviour and physiological capacity are distinct. PPDA and running output cannot independently identify fitness. A manager change is endogenous; before/after differences are not automatically causal. No restricted third-party data should be redistributed. Existing repository license applies to code, not external datasets.
