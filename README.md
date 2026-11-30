# Touchline Dynamics

**Beyond the Scoreline — managerial carryover, tactical evolution and performance regression in professional football.**

An open research project asking what really changed when Manchester United replaced Rúben Amorim with Michael Carrick: the results, the chances, or the running.

## What we found

Carrick's early run at Manchester United (2.29 points a match in his first 17 league games) was
mostly finishing and goalkeeping, not a better team. Shot placement, conversion and saves were
worth about +0.7 goals a match above Amorim's level, and all of it reverted the next season.
Points ran **12.7** ahead of shot-level expected points. A surplus that large appears in about
0.3–0.4% of replays of those same chances.

He did make one real change: a back four that cut chances conceded from 1.32 to 1.15 a match. The
decline after preseason was defensive and central, with central-box danger rising to **1.45×** the
league average. It was not a measurable drop in running. The same players' physical output held at
Amorim-era levels in 2025/26, which is continuity, not proof of inherited fitness.

The biggest available gain is rebuilding the screen in front of the back four, worth about
**+10 points a season if achieved**.

- **[Findings](docs/FINDINGS.md):** the seven questions answered, with numbers and intervals.
- **[Briefing](docs/briefing.md):** for the sporting director and coaches. It separates established findings, plausible mechanisms and data needs, with KPIs.
- **[Paper](reports/paper.md):** methods, results, competing explanations, limitations.
- **[Model cards](docs/models/model-cards.md):** the prediction benchmark. No model beats the market.
- **[Reproduction](docs/audit/reproduction.md)** and **[release checklist](docs/release-checklist.md).**
- **Site:** `site/`, a static page ready for Vercel.

## Quick start

Requires Python 3.11 or later.

```bash
make install     # editable install with dev + analysis extras, pinned by requirements-lock.txt
make test lint   # pytest (incl. a synthetic end-to-end pipeline run) and ruff
make reproduce   # full analysis from data/raw; needs the private data archive (see data/README.md)
make check-site  # serve site/ and run the browser checks
```

Without the private data, `make test` still runs the whole pipeline on a synthetic league.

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
