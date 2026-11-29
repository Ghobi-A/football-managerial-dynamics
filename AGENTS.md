# Engineering standards
Read docs/research-protocol.md and docs/physical-output.md before changing research code.
Keep pull requests focused on one research or engineering concern. Describe hypothesis, inputs, outputs, tests, limitations and data provenance. Avoid mega-PRs.
Use typed, small functions, explicit units, docstrings for public interfaces and comments for non-obvious statistical assumptions. Separate acquisition, parsing, features, estimation and presentation.
Do not commit restricted source data, credentials, raw snapshots or fabricated empirical results. Synthetic fixtures must be clearly labelled.
Run ruff check ., ruff format --check ., python -m pytest and the demo before review. No future-derived features in forecasts. Preserve missingness and do not call output fitness.
