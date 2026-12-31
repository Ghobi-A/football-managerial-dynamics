# Beyond the Scoreline
## Results, chances and physical output across Manchester United's 2026 managerial transition

*Working paper, v2 (29 November 2026). All numbers come from `docs/FINDINGS.md`.*

### Abstract
Michael Carrick took 2.29 points per match from his first 17 Premier League matches after
Rúben Amorim's dismissal, against 1.55 for Amorim earlier in 2025/26. I test whether that
reflected a better team, and whether some of it rested on a physical base inherited from
Amorim. The data are 500 Premier League matches with team and player running data and
12,847 located shots.

The results exceeded the chances: +12.7 points against shot-level expected points. Replaying
each match from its own shots, a residual that large arises in about 0.3–0.4% of replays. That
figure is conditional on the recorded chances and the xG model; it is not the probability that
luck caused the results. About +0.7 goals per match came from finishing and goalkeeping that
did not persist into 2026/27.

Carrick did make one genuine immediate change: a move to a back four that cut chances
conceded. Players' physical output in 2025/26 was statistically equivalent to Amorim-era levels within
±0.2 standard deviations. For 2026/27 the estimate is inconclusive once matches are resampled
as clusters. That is continuity of output, not evidence of inherited fitness, and the
conditioning half-life is not identifiable.

After preseason, performance fell, mainly through central-box chances conceded, which rose
to 1.45× the league average. More long-range shooting also concealed poorer shot selection.
United's bounce was the largest of the 15 managerial changes in the data. The outgoing
team's physical output did not predict the size of a bounce, though with n = 15 that test has
little power.

### 1. The football question
Clubs judge new managers on early results. Football is low-scoring, so 10–20 matches of
points are a noisy signal. A new manager also inherits players whose physical and tactical
habits were built by someone else. The original hypothesis had three parts:
- Carrick's bounce masked underlying performance;
- early physical output was inherited;
- deterioration came later as his own methods took hold.

The question is what the evidence supports, not which manager was better.

### 2. Data
- **FotMob match pages**, 2025/26 (all 380 matches) and 2026/27 (rounds 1–12):
  - team and half-by-half physical output (distance, running, sprinting, sprints);
  - player-level physical output and minutes;
  - shots with xG, xGOT and coordinates;
  - lineups, formations and coaches.
- **Football-Data.co.uk** results provide an independent fixture check (490/490 matched)
  and the bookmaker odds used in the prediction benchmark.
- **Manager attribution** comes from the coach on each match lineup, checked against
  official dates.
- **Permission:** FotMob data are used privately without written permission, so only
  aggregates are reported (§8).

### 3. Methods
1. **Results vs chances:**
   - shot-level Poisson-binomial expected points;
   - a Monte Carlo replay null, which tests against the observed residual and respects
     window dependence;
   - non-overlapping league block references.
2. **Decomposition:** chance quality (npxG), shot placement (xGOT − xG), post-shot
   conversion and goalkeeping, with penalties, own goals and red cards counted separately.
3. **Physical output:**
   - an opponent-relative physical index with five weighting schemes;
   - a hierarchical within-player model with a random intercept per player, using
     pre-match controls (position, venue, opponent) and a separate model that adds
     mediators (possession, match state);
   - TOST equivalence and minimum detectable effects;
   - a profile likelihood for the conditioning half-life.
4. **Temporal:**
   - segmented regression with HAC errors (from PR #5);
   - Bayesian single change point under three priors;
   - a gated synthetic control with in-space placebos.
5. **Spatial:**
   - pitch zones based on the pitch markings;
   - match-level permutation tests of the zone mix;
   - zone vulnerability against the league.
6. **Generalisation:** the 12 other in-data managerial changes, compared on outgoing
   state, squad continuity and preseason.
7. **Prediction:** Elo, Poisson, Dixon-Coles, logistic regression and LightGBM against
   overround-free market probabilities, with chronological folds and a holdout.

### 4. Results
**4.1 The bounce was mostly variance.** The headline numbers:
- Points minus shot-level xPts over the first 17 matches: +12.68. The tail probability
  under replay is about 0.003–0.004 (conditional on the recorded chances), and the same
  pattern holds over windows of 5 to 17 matches.
- Shot placement, conversion and goalkeeping were +0.25, +0.20 and +0.26 goals per match
  against Amorim's baseline (non-penalty; the accounting sums exactly to recorded goals), and
  all three reverted in 2026/27.
- Chance creation actually fell (npxG 1.68 → 1.49).
- The 15 changes in the data (including United) averaged −0.09 points per match against xPts.

**4.2 One genuine improvement.** Carrick's move from a back three to 4-2-3-1 came with
better defending:
- npxGA fell from 1.32 to 1.15;
- opponents took more shots from outside the box;
- wide-box vulnerability fell to 0.56× the league average.

**4.3 Physical output: continuity in 2025/26, inconclusive in 2026/27.** In 2025/26 the
same-player change was +0.01 SD (match-clustered 95% interval [−0.17, 0.14]), equivalent to zero
within ±0.2 SD. In 2026/27 it was −0.01 SD, but the clustered interval [−0.37, 0.27] is too wide
for equivalence. The model converged; 65% of the variance is between players. The result is
stable across minutes thresholds, dropping the three most-used players, and five weighting
schemes. Equivalence fails at a stricter ±0.1 SD bound. The conditioning half-life is not
identifiable from these data.

**4.4 Deterioration after preseason was defensive and central.**
- Central-box xGA rose from 0.66 to 1.06, and xG per shot conceded from 0.14 to 0.22.
- Own outside-box shot share rose from 34% to 45% (p = 0.017).
- Neither the change-point models nor the synthetic control find a sharp break: the
  synthetic control failed its pre-fit gate, and no effect is claimed.

**4.5 Generalisation (n = 15, low power).** The outgoing team's physical output did not
track the points bounce (r = 0.05, [−0.55, 0.59]), and neither did squad continuity. Outgoing
xGD was negatively related to its later change (r = −0.54, [−0.78, −0.17]), consistent with
regression to the mean. Fifteen transitions cannot rule out moderate effects in either
direction.

**4.6 Prediction.** No model beat the market. Simple models (Elo, Poisson) matched richer
feature models, and LightGBM did worst among the learned models.

### 5. Competing explanations
- **Finishing and goalkeeping variance** explains most of the bounce. This explanation is
  favoured by the data.
- **Opponent mix** was slightly tougher in Carrick's first 10 matches (opponent strength
  +0.17), which works against a schedule explanation.
- **Game state:** Carrick's 2025/26 side led more and trailed less (35 vs 12 minutes per
  match). That colours its running and late-game numbers, and is partly a consequence of
  the finishing streak.
- **Tactical shape:** the change of system is an immediate and real effect. It explains
  better chance prevention, not the size of the points surplus.
- **Physical inheritance:** consistent with the data but not identifiable. Match running is
  output, not fitness.

### 6. Implications
- **Sporting directors:** evaluate the first 10–15 matches on opponent-adjusted xG
  difference and points minus xPts. Flag cumulative residuals beyond ±6 points.
- **Coaching staff:** the largest available gain is central-box protection, worth about
  +10 xPts per season *if* restored to the 2025/26 level (a mechanical projection; no
  intervention is guaranteed to achieve it). The 2025/26 side included Casemiro, absent in
  2026/27, so "the same squad" is only partly true.
- **Performance staff:** no decline in running output was detected, so a conditioning
  overhaul is not supported by these data. The 2026/27 estimate is imprecise.
- **Recruitment:** profile central players by the shots they prevent in the box. Event
  and tracking data are needed to locate the role.

See `docs/briefing.md` for the tiered briefing (findings, plausible mechanisms, data needs)
and `docs/recommendations.md` for the opportunity matrix and KPIs.

### 7. Limitations
- **Small samples:** 20, 17 and 10 matches. Post-departure analysis rests on 2 matches.
- **Physical metrics:** definitions and speed thresholds are FotMob's own and are not
  publicly documented.
- **Opponent adjustment** uses whole-season data. It is descriptive, not for forecasting.
- **Prediction holdout:** the goal models were corrected after the first holdout scoring
  (logged in `docs/decisions.md`).
- **Not identified:** pressing, rest defence and off-ball structure cannot be identified
  from aggregate statistics.

### 8. Data permission and reproducibility
- FotMob pages are used privately without written permission. Raw data and the fetcher
  are not published. On 30 November 2026 the owner chose to publish aggregate
  statistics only and accepted the risk (`docs/decisions.md`).
- All analysis is reproducible with the commands in `docs/archive/findings-v1.md` and
  `docs/FINDINGS.md`, using fixed seeds and a validated manifest of SHA-256 hashes.
