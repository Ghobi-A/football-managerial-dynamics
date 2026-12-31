# Touchline Dynamics: one-command workflows. Run `make help`.
PY ?= python
RAW := data/raw
RUN := data/processed/run-001
CASE := data/processed/case-001
CFG := configs/manchester_united.toml
TEAM := 10260
FD := $(RAW)/football_data
BENCH := data/processed/benchmark

.PHONY: help install test lint reproduce site check-site clean-outputs fetch-football-data benchmark verify-frozen model-card model-card-check

help:
	@echo "install | test | lint | reproduce | site | check-site | clean-outputs"
	@echo "fetch-football-data  download Football-Data CSVs (Holdout B rows dropped)"
	@echo "benchmark            Phase 5: raw CSVs -> $(BENCH)/results.json, curves, table, figures"
	@echo "verify-frozen        check model code hashes against docs/models/frozen_spec.json"
	@echo "model-card           re-render the Holdout A table in docs/models/model-cards.md"
	@echo "model-card-check     fail if model-cards.md differs from $(BENCH)/results.json"

install:
	$(PY) -m pip install -c requirements-lock.txt -e ".[dev,analysis]"

test:
	$(PY) -m pytest --cov=touchline_dynamics --cov-report=term-missing:skip-covered

lint:
	ruff check . && ruff format --check .

reproduce:
	$(PY) -m touchline_dynamics reproduce --raw $(RAW) --run $(RUN) --case $(CASE) --config $(CFG) --team-id $(TEAM)

site:
	$(PY) -m touchline_dynamics.pipeline.export_site $(RUN) $(CASE) --team-id $(TEAM)

check-site:
	$(PY) -m http.server -d site 8765 >/dev/null 2>&1 & echo $$! > .site.pid; sleep 1; \
	node site/check_site.js /tmp; status=$$?; kill `cat .site.pid`; rm -f .site.pid; exit $$status

clean-outputs:
	$(PY) -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ('$(RUN)', '$(CASE)')]"

fetch-football-data:
	$(PY) -m touchline_dynamics.pipeline.fetch_football_data $(FD)

verify-frozen:
	$(PY) -m touchline_dynamics.pipeline.verify_frozen

benchmark: verify-frozen
	$(PY) -c "import shutil; shutil.rmtree('$(BENCH)', ignore_errors=True)"
	$(PY) -m touchline_dynamics.pipeline.phase5 $(FD) $(BENCH)
	$(PY) -m touchline_dynamics.pipeline.calibration_figures $(BENCH)/results.json reports/figures
	$(PY) -m touchline_dynamics.pipeline.model_card $(BENCH)/results.json docs/models/model-cards.md --diff-out $(BENCH)/model_card_drift.diff

model-card:
	$(PY) -m touchline_dynamics.pipeline.model_card $(BENCH)/results.json docs/models/model-cards.md

model-card-check:
	$(PY) -m touchline_dynamics.pipeline.model_card $(BENCH)/results.json docs/models/model-cards.md --check
