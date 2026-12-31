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

**Status:** v1.0.0 (30 Nov 2026). 500 validated Premier League matches, with headline numbers reproduced independently. The final prediction holdout (Dec 2026 to end of season) stays untouched until the season ends.

Pressing fell at the handover rather than at the end of the tenure. Opponents' pass completion rose 1.05 SD against Amorim's side, and Carrick's pressing partly recovered in his final matches.

The biggest available gain is rebuilding the screen in front of the back four, worth about
**+10 points a season if achieved**.

- **[Findings](docs/FINDINGS.md):** the seven questions answered, with numbers and intervals.
- **[Briefing](docs/briefing.md):** for the sporting director and coaches. It separates established findings, plausible mechanisms and data needs, with KPIs.
- **[Paper](reports/paper.md):** methods, results, competing explanations, limitations.
- **[Model cards](docs/models/model-cards.md):** the prediction benchmark. No model beats the market.
- **[Reproduction](docs/audit/reproduction.md)** and **[release checklist](docs/release-checklist.md).**
- **Site:** live at [ghobi-a.github.io/Portfolio/projects/touchline-dynamics](https://ghobi-a.github.io/Portfolio/projects/touchline-dynamics/index.html). The source in `site/` is also ready for Vercel.

## Quick start

Requires Python 3.12 or later (the pinned numpy 2.5 has no 3.11 build).

```bash
make install     # editable install with dev + analysis extras, pinned by requirements-lock.txt
make test lint   # pytest (incl. a synthetic end-to-end pipeline run) and ruff
make reproduce   # full analysis from data/raw; needs the private data archive (see data/README.md)
make check-site  # serve site/ and run the browser checks
```

### Phase 5 prediction benchmark

```bash
make fetch-football-data  # Football-Data.co.uk CSVs into data/raw/football_data (Holdout B rows dropped)
make benchmark            # verify frozen hashes, then results.json, reliability curves and figure
```

Result: no model beats the closing market on Holdout A (compromised, 490 matches); the best learned model is Elo + logit. Details: `docs/models/model-cards.md`.

Without the private data, `make test` still runs the whole pipeline on a synthetic league.

## Architecture

```text
configs/               case-study dates and analysis settings
data/                  private raw snapshots and regenerated outputs (not committed; see data/README.md)
docs/                  FINDINGS, briefing, recommendations, decisions log, model cards, audit, checklist
src/touchline_dynamics/
  sources/fotmob/      pure parsers for FotMob match payloads (no fetcher is published)
  data/                canonical schema and import validation
  features/            physical index, opponent adjustment, late-game xG
  models/              expected points, Elo, Dixon-Coles
  research/            validation, physical models, spatial, transitions, counterfactual, scenarios
  evaluation/          scoring rules and chronological splits
  pipeline/            orchestration and I/O only; `reproduce.py` runs everything
audit/reproduce.py     independent recomputation of headline numbers and doc consistency
reports/paper.md       research paper
site/                  static research site (Vercel)
tests/                 unit tests plus a synthetic 20-team end-to-end run
```

## Scientific boundaries

Results, chance quality, pressing behaviour and physiological capacity are distinct. PPDA and running output cannot independently identify fitness. A manager change is endogenous; before/after differences are not automatically causal. 

**Data permission.** Match and running data come from FotMob without written permission. Raw data and the fetcher stay private, and only aggregate statistics are published ([decision log](docs/decisions.md), [source register](docs/source-register.md)). Existing repository license applies to code, not external datasets.
