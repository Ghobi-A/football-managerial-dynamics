# Model cards: pre-match W/D/L benchmark

These cards are shared by every model. They cover data, evaluation and holdout status.

| Item | Value |
|---|---|
| Data | Football-Data.co.uk Premier League CSVs, 2016/17 to 2026/27 round 12 (fair-use, not redistributed) |
| Target | Full-time home win / draw / away win |
| Development | Expanding window: train on all seasons before the test season. Test seasons are 2018/19 to 2024/25 (2,660 matches) |
| Holdout A | 2025/26 + 2026/27 to 30 Nov 2026 (490 matches). **COMPROMISED**: inspected, and the goal models were corrected after the first scoring |
| Holdout B | 2026/27 from 1 Dec 2026 to season end. **Untouched.** `pipeline/score_future_holdout.py` refuses to run until the season is complete and the code still matches `frozen_spec.json` |
| Leakage controls | Features are computed per calendar day before that day's results update state (`tests/test_leakage.py`). Goal models fit only on earlier dates. Market odds are pre-kickoff closing prices |
| Metrics | Log loss, multiclass Brier, ECE, per-class reliability, and paired match bootstrap differences against the market (2,000 draws, seed 42) |

Holdout A results. Δ is log loss minus the market's, with a 95% paired bootstrap interval:

| Model | Dev log loss | Holdout A log loss | Δ log loss | Δ Brier |
|---|---|---|---|---|
| Market | 0.946 | 1.017 | — | — |
| Elo + logit | 0.973 | 1.030 | [−0.005, +0.030] | [−0.004, +0.021] |
| Logistic | 0.985 | 1.031 | [−0.002, +0.028] | [−0.001, +0.020] |
| Dixon-Coles | 0.968 | 1.031 | [−0.004, +0.032] | [−0.005, +0.019] |
| Poisson | 0.966 | 1.032 | [−0.003, +0.032] | [−0.004, +0.020] |
| LightGBM | 1.016 | 1.048 | [+0.010, +0.052] | [+0.005, +0.032] |
| Base rate | 1.065 | 1.084 | [+0.036, +0.097] | [+0.022, +0.066] |

## Market (benchmark)
- **Inputs:** Pinnacle closing odds (PSCH/D/A). Fallbacks, in order: Pinnacle opening, then market average, then BetBrain average. The overround is removed proportionally.
- **Use:** the external reference. Proportional removal ignores favourite–longshot bias; Shin's method was not used.

## Elo + logit
- **Ratings:** K = 20, home advantage 60, goal-difference multiplier. Ratings regress 1/3 to the mean between seasons, and promoted teams start 100 below the mean.
- **Probabilities:** a multinomial logit maps the Elo difference to W/D/L, refit on each training window.
- **Status:** the constants are a priori, not tuned. Best learned model on Holdout A.

## Multinomial logistic regression
- **Features:**
  - Elo difference;
  - each team's mean goals, shots and shots on target, for and against, over its last 10 league matches;
  - days of rest.
- **Training:** missing values filled with the training mean. C = 1, no tuning.

## Independent Poisson and Dixon-Coles
- **Model:** attack and defence log-rates plus home advantage. Dixon-Coles adds the low-score correction ρ ∈ [−0.2, 0.2]; Poisson fixes ρ = 0.
- **Fitting:** time decay ξ = 0.0019/day over the last 3 years, refit every 28 days.
- **Frozen 29 Nov:**
  - ridge 1.0 on team parameters;
  - promoted-team prior: attack −0.3, defence +0.3.

  Both were added after the first Holdout A scoring, because two promoted-team matches got probability 0.
- **Limitation:** recovers strength only from goals, so it is slow to react to transfers.

## LightGBM
- **Features:** the same as logistic regression. Tuned per fold on a 4-configuration grid (inner split: the last training season).
- **Why it loses:** with all training data, train log loss is 0.82 against 1.04 on validation (logistic: 0.96 vs 1.00). The gap narrows as data grows (0.56 vs 1.17 at 25%), which is textbook overfitting.

  There are only about 3,000 training rows, the outcome is mostly noise, and the 15 features are strongly correlated (max |r| = 0.86).

  Elo carries 37% of the split gain. The tree spends the rest fitting noise in the form features.
- **What would help:** stronger regularisation, monotone constraints on Elo, or more informative inputs (xG, lineups). None was tried here, to avoid tuning on the holdout.

## Intended use and limits
These models are a benchmark of public pre-match information. They are not for betting. Nothing here beats the closing market, and Holdout A differences between the simple models are within noise.
