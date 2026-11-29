# Research protocol (draft, retrospective)

## Motivation
Managerial effects need not be instantaneous or homogeneous. Tactical roles and selection can change immediately; physiological adaptation, fatigue, cohesion and training exposure may evolve over weeks. An incoming manager can inherit useful or detrimental conditions. Initial wins can also arise from finishing, goalkeeping, opponent mix and outcome variance. The Manchester United case study evaluates these competing explanations rather than assuming Amorim was superior.

The original working hypothesis is that Carrick initially benefited from conditioning established under Amorim while altering tactical instructions, and that subsequent performance may have regressed as the inherited training influence diminished. This is a hypothesis, not a factual finding.

## Testable hypotheses
| ID | Hypothesis | Operational test |
|---|---|---|
| H1 | Early results exceed chance-based expectation | Points minus post-match xPts, with uncertainty and sensitivity to scoring model |
| H2 | Underlying effectiveness deteriorates after transition | Opponent-adjusted non-penalty xG differential where consistently available; otherwise consistently defined total xG differential |
| H3 | Physical capacity is persistent across the transition | Within-player repeated direct measurements, or clearly labelled indirect exploratory evidence |
| H4 | High-intensity output/off-ball effectiveness changes with training exposure | Context-adjusted player-match output and temporal slopes, including preseason as a separate exposure |
| H5 | Changes in physical output associate with effectiveness | Within-player/team associations and uncertainty, not automatic causal mediation |

Null/alternative: no meaningful shift, sustained improvement, tactical-only explanation, opponent composition, personnel changes or a pre-existing decline. Report effect sizes and intervals regardless of direction.

## Scope and estimands
- Primary descriptive estimand: change in mean and trajectory of match-level xG differential after the verified intervention, conditional on pre-match context.
- Secondary outcomes: xGA, xG per shot, PPDA (provider definition), points residual, high turnovers, late-game chance quality and direct physical output where licensed.
- Separate final Amorim season (exclude his first season in primary case analysis), final 10 matches, first five Carrick matches, subsequent blocks and post-preseason. Verify calendar dates and caretaker matches; use elapsed days as well as match index. Do not select windows by outcome. Earlier seasons are sensitivity/reference data, not silently pooled.
- Set analysis cutoff, inclusion rules, primary endpoint and practical effect threshold before inspecting new outcome data. Earlier exploratory comparisons motivated the hypothesis; this is not a prospective preregistration.
- Estimate immediate level and slope changes via segmented regression; check serial dependence, sparse samples, season effects and robust uncertainty. Compare change-point estimates that do not force the intervention date.
- Counterfactual extension: matched clubs/synthetic control with pre-fit diagnostics, placebo dates/clubs and donor sensitivity. Managerial dismissal is endogenous, so causal identification is conditional and may not be defensible.
- Use opponent ratings calculated strictly before kickoff, venue, rest, fixture congestion, season and pre-match squad availability as covariates. Match state, tactical formation and substitutions may be post-treatment mediators; use separate descriptive models rather than indiscriminate adjustment.
- Use within-player comparisons where role and exposure overlap; distinguish selection effects and non-random missing tracking data.

## Physical mechanism
A latent state model can represent persistence: F(t) = rho F(t-1) + (1-rho) mu(manager) + noise, with persistence scaled by elapsed time. Fit only if direct or sufficiently informative measurements support identification. Without direct fitness measurements, report running/pressing behaviour, not physiological decline. PPDA is a tactical proxy; a lower value does not prove greater fitness. Sensitivity scenarios must be labelled hypothetical.

## Prediction vs explanation
Separate pre-match W/D/L forecasts from post-match xPts computed using realised chances. Never use realised xG, final scores, end-of-season ratings or future manager information as pre-match inputs. Start with independent Poisson, Elo and logistic regression; then compare Dixon-Coles, gradient boosting and Bayesian dynamic strength models. Use chronological expanding windows, grouped kickoff times, nested tuning and an untouched final period. Report log loss, multiclass Brier, calibration and baseline comparisons.

## Robustness and reporting
Check alternate windows, opponent adjustments, source definitions, penalty treatment, missingness, player overlap, placebo transitions and multiple comparisons. Report sample sizes, uncertainty, negative findings, model diagnostics and deviations from this draft. Treat the current case as hypothesis-generating; use later or separate clubs for confirmation.
