# Findings v2: second empirical pass (29 Nov 2026, audited)

> **Audit corrections (see `docs/audit/`).**
> - **Decomposition:** recomputed with penalties and own goals separated, and checked to sum exactly to the recorded goals. The bounce components are placement +0.25, conversion +0.20 and goalkeeping +0.26 per match (previously reported as +0.29, +0.25 and +0.25).
> - **Physical 2026/27:** inconclusive once matches are resampled as clusters (95% interval [−0.37, +0.27] SD). Equivalence is claimed for Carrick 2025/26 only.
> - **Transitions:** interim spells are now bridged, which adds United, Chelsea and Wolves (n = 15).
> - **Replay p-value:** it is conditional on the observed shots and the xG model. It is not the probability that luck caused the results.
> - **Scenario intervals:** they show projection variability only.

v2 replaces the headline claims in `findings-v1.md`. The data are the same (500
validated Premier League matches; see v1 for coverage). The methods are stronger, and
each result below names the module that produced it. Everything is reproducible with
the commands at the end.

## 1. What drove Carrick's initial bounce?

**The results ran well ahead of the chances, and most of the gap was finishing and shot-stopping.**

| Check | Result |
|---|---|
| Residual, independent-Poisson xPts | +12.97 points over 17 matches |
| Residual, shot-level Poisson-binomial xPts | +12.68 |
| P(replayed residual ≥ +12.68) | **≈0.003–0.004** (10,000–20,000 replays from each match's own shots, two seeds). This is conditional on the recorded chances and an independent-shot xG model: it measures how unusual the results were given the chances, not the probability that luck caused them |
| Non-overlapping 17-match blocks, other clubs | 97th percentile (38 blocks) |
| Window sensitivity, first 5 / 10 / 12 / 15 matches | +5.0 / +7.2 / +9.2 / +11.5 (tail p 0.04 / 0.015 / 0.007 / 0.005) |
| The other 14 league manager changes in the data (n = 15 including United) | mean bounce −0.09 points/match against xPts. United's +0.72/match (first 10) is the largest of the 15 |

Per-match decomposition, Carrick 2025/26 vs Amorim 2025/26 (`research/validation.py::decompose`):

| Component | Amorim | Carrick 25/26 | Change |
|---|---|---|---|
| Chances created (npxG) | 1.68 | 1.49 | **−0.19** (worse) |
| Shot placement, own (xGOT − xG, non-penalty; misses count as xGOT 0) | −0.27 | −0.02 | +0.25 |
| Post-shot conversion (goals − xGOT, non-penalty) | +0.09 | +0.29 | +0.20 |
| Chances conceded (npxGA) | 1.32 | 1.15 | **−0.17** (better) |
| Goalkeeper goals prevented (non-penalty) | +0.05 | +0.31 | +0.26 |
| Opponent red cards per match | 0.10 | 0.18 | +0.08 |

Senne Lammens started all 17 of Carrick's 2025/26 matches. With the same keeper,
goals prevented fell to +0.03 in 2026/27, which points to shot-stopping variance
rather than a lasting change. Shot placement and conversion also reverted in 2026/27
(−0.36 and −0.18). About +0.7 goals per match of the bounce came from finishing and
goalkeeping that did not persist.

## 2. What did Amorim leave behind, and what did Carrick genuinely improve?

- **Amorim's side created more**: npxG 1.68, the highest of the three periods. Its
  attacking zone mix was the most central.
- **Carrick changed the system at once**: 3-4-2-1 → 4-2-3-1 in all 27 of his matches.
  In 2025/26 that came with a real defensive improvement:
  - non-penalty xGA fell from 1.32 to 1.15;
  - opponents were pushed outside the box (their outside-box share rose from 27% to 39%);
  - xG conceded from wide box areas was 0.56× the league-average team.

  This is the strongest *genuine* Carrick improvement in the data. It is an immediate
  tactical effect, consistent with the "tactics change quickly" half of the original idea.
- **Physical output (not fitness) was continuous across the change.** In the
  hierarchical within-player model (23 players, 395 starts, pre-match controls),
  Carrick 2025/26 vs Amorim is **+0.01 SD [−0.12, +0.14]**. That is statistically
  equivalent to no change within ±0.2 SD (TOST p = 0.002). The minimum detectable
  effect at 80% power is 0.18 SD.

What this does and does not show about inheritance:
- Running output stayed at Amorim-era levels while Carrick altered the shape. That fits
  the original idea that he worked with a physical base built before he arrived. It is continuity, not evidence of causal inheritance.
- It does **not** show the base was *caused* by Amorim's training. Nor does it show that
  Amorim contributed nothing: we observed output, not fitness.
- The conditioning half-life is **not identifiable**. Every value from 7 to 365 days is
  within the 95% support of the profile likelihood.
- Physical output did not explain chance difference better under either manager. The
  efficiency interaction terms are near zero with wide intervals.

## 3. Why did underlying performance deteriorate?

The decline arrived after preseason (Carrick 2026/27, n = 10) and was **defensive and central**:

| Per match | Amorim | Carrick 25/26 | Carrick 26/27 |
|---|---|---|---|
| npxGA | 1.32 | 1.15 | 1.64 |
| Central-box xGA | 0.64 | 0.66 | **1.06** |
| Central-box xG per shot conceded | 0.13 | 0.14 | **0.22** |
| Central-box vulnerability vs league | 0.87× | 0.91× | **1.45×** |
| Late (76'+) central xG per shot conceded | 0.10 | 0.17 | 0.29 |
| Outside-box share of own shots | 34% | 35% | **45%** |

- The attacking zone mix changed significantly against Amorim's (permutation p = 0.017):
  more long-range shots and fewer central-box shots. Higher shot volume concealed poorer
  shot selection.
- United spent 32 minutes per match trailing in 2026/27, against 12 in 2025/26.
  Game state confounds the late-game numbers.
- No physical decline was detected (same-player change −0.01 SD). But the match-clustered
  interval [−0.37, +0.27] is too wide to claim equivalence for 2026/27, so a modest
  decline cannot be ruled out.

How strong the evidence is:
- The change-point models do not find a single sharp break in adjusted xG difference.
  The probability is 3–14% across three priors.
- The synthetic control failed its pre-fit gate (pre-RMSPE 0.34 against the threshold),
  so no counterfactual effect is reported.

**Current period (Pochettino, n = 2, preliminary):** two league matches, 0–4 and 0–4.
Adjusted xGD −3.77 and −0.76. That is too few matches for a diagnosis, beyond noting that
the 2026/27 central defensive problem has not visibly eased.

## 4. Status of the original hypothesis

| Hypothesis | v2 verdict |
|---|---|
| H1: results masked underlying performance | **Supported** (tail p = 0.003, robust to the xPts model and window length) |
| H2: underlying performance deteriorated | **Supported for 2026/27, mostly defensive.** No sharp break at the transition itself |
| H3: early physical output carried over | **Consistent.** Output was equivalent to Amorim-era levels, but inheritance of *fitness* is not testable with these data |
| H4: delayed physical decline | **Not supported, not excluded.** No decline was detected; 2025/26 is equivalent within ±0.2 SD, and 2026/27 is inconclusive under match-clustered uncertainty |
| H5: physical output relates to effectiveness | **League-wide association only** (within-team slope +0.033 xGD per POI point) |
| Generalisation: does the outgoing state predict the bounce? | n = 15, so power is minimal. The outgoing team's physical output does **not** predict the points bounce (r = 0.05 [−0.55, 0.59]). Outgoing adjusted xGD is negatively related to the later xGD change (r = −0.54 [−0.78, −0.17]), consistent with regression to the mean |

## 5. Robustness

- **Physical index weights:** five schemes give Carrick 25/26 − Amorim between −0.14 and
  +0.02 SD. The conclusion does not depend on the weights.
- **Change-point priors:** points − xPts break probability ranges from 3% to 47% across
  priors, so that series is prior-sensitive. Adjusted xGD and relative POI stay low
  (≤ 14%) under every prior.
- **Playing-time proxy:** relative POI is uncorrelated with total passes (r = −0.01).
  Total passes is an imperfect proxy for effective playing time.
- **Score reconstruction:** rebuilt from shots plus own goals (credited to the opponent),
  it matches the recorded score in 100% of team-matches.

## 6. Prediction benchmark

Data: Football-Data, 2016/17–2026/27. Development seasons are 2018/19–2024/25; the
holdout is 2025/26 plus 2026/27 to date (490 matches).

| Model | Dev log loss | Holdout log loss | Holdout Brier |
|---|---|---|---|
| Market (Pinnacle, overround removed) | **0.946** | **1.017** | 0.611 |
| Elo + logit | 0.973 | 1.030 | 0.620 |
| Multinomial logistic | 0.985 | 1.031 | 0.621 |
| Independent Poisson | 0.966 | 1.032\* | 0.619 |
| Dixon-Coles | 0.968 | 1.031\* | 0.618 |
| LightGBM (nested tuning) | 1.016 | 1.048 | 0.630 |
| Base rate | 1.065 | 1.084 | 0.656 |

\* The goal models were fixed after the first holdout scoring (`docs/decisions.md`).

No model beats the market. Elo, logistic and the goal models trail it by 0.013–0.015
log loss, within bootstrap noise of zero. Gradient boosting on form features
overfits relative to simpler models. The honest conclusion: public pre-match
features carry little information beyond Elo-style strength.

## Reproduce

Run after the five v1 commands:

```bash
python -m touchline_dynamics.pipeline.validate_case data/processed/run-001 data/processed/case-001 --team-id 10260
python -m touchline_dynamics.pipeline.physical_case data/processed/run-001 data/processed/case-001 --team-id 10260
python -m touchline_dynamics.pipeline.spatial_case data/processed/run-001 data/processed/case-001 --team-id 10260
python -m touchline_dynamics.pipeline.counterfactual_case data/processed/run-001 data/processed/case-001 --team-id 10260
python -m touchline_dynamics.pipeline.scenario_case data/processed/run-001 data/processed/case-001 --team-id 10260
python -m touchline_dynamics.pipeline.benchmark data/raw/football_data data/processed/benchmark/benchmark.json
```
