# Longitudinal modelling

After a validated import and descriptive case analysis:

```bash
python -m pip install -e ".[analysis]"
python -m touchline_dynamics.pipeline.fit_case data/processed/case-001 configs/manchester_united.toml data/processed/case-001/longitudinal.json
```

The segmented model estimates the pre-intervention trend, immediate level change, and change in slope after the incoming appointment. Time is elapsed calendar weeks, not a count of matches. It reports a four-week contrast against extrapolated pretrend, with 95% t-based HAC intervals using a two-match lag and finite-sample correction. The same-season analysis avoids mixing the summer break with the first managerial transition; the full-spell sensitivity model includes a later-season indicator. The latter is not an isolated preseason effect.

Report xG difference, non-penalty xG difference and physical output index separately. Adjust for home advantage and the past-only opponent xG proxy. Compare unadjusted and adjusted estimates on the identical complete-case sample. Missing observations, insufficient segment sizes and singular designs are explicit. This is not a full opponent adjustment; rest, opponent quality uncertainty, availability, fixture congestion, match state and role require further data and sensitivity analysis. HAC is match-order based, with irregular match spacing, and small-sample coverage is not guaranteed.

The exploratory change-point search evaluates candidate match dates with minimum eight observations on each side and BIC penalization (including one extra searched-date parameter), comparing against a no-break trend. This is neither Bayesian change-point inference nor a valid post-selection confidence interval. Selection and all confidence intervals must be interpreted cautiously; placebo dates/clubs, autocorrelation sensitivity and independent validation remain planned.

No empirical models are fitted until a licensed, verified dataset is available. Tests use synthetic trajectories, including a known break and a no-break series. The code must not be used to claim that tactical changes caused fitness deterioration.
