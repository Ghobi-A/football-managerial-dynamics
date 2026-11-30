# Touchline Dynamics: one-command workflows. Run `make help`.
PY ?= python
RAW := data/raw
RUN := data/processed/run-001
CASE := data/processed/case-001
CFG := configs/manchester_united.toml
TEAM := 10260

.PHONY: help install test lint reproduce site check-site clean-outputs

help:
	@echo "install | test | lint | reproduce | site | check-site | clean-outputs"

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
