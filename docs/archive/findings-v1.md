# First empirical findings (v1, 29 Nov 2026)

> **Superseded by `findings-v2.md` and `docs/audit/`.** v1 overstated two things: the physical result ("not supported" should read "no decline detected") and the precision of the decomposition. It is kept for the record.

These are the first results from real data. They are hypothesis-testing on a
single case with small samples. Read the caveats before the numbers.

## Data

| Item | Coverage |
|---|---|
| Source | FotMob match pages, cached locally (`data/raw`, not committed) |
| Seasons | 2025/26 complete (380/380), 2026/27 rounds 1–12 (120 finished) |
| Independent fixture check | Football-Data.co.uk: 380/380 and 110/110 matched on date, teams and score, with no score conflicts. The 10 FotMob-only fixtures are round 12 (28–29 Nov), which Football-Data has not published yet |
| Team-match rows | 1,000. Physical, xG and coach present in 100% |
| Player-match rows | 15,199 (13,832 with physical data) |
| Shots | 12,847, each with xG, minute and coordinates |
| Manager attribution | From the coach on each match lineup, checked against `docs/manager-timeline.md`. One Fletcher interim match is excluded |

Permission: there is **no written permission** from FotMob. The manifest says so.
Raw pages and per-match tables stay local. Only aggregate findings are published here.

Phases (league matches only): Amorim 2025/26 baseline n=20; Carrick 1–5, 6–10 and
11–17 of 2025/26; Carrick after preseason 1–7 and 8–10 (to his departure on 12 Nov 2026).

## Results by hypothesis

Values are per-match means. `xgd_adj` is xG difference relative to what each opponent
usually allows and creates at that venue. `poi_rel` is physical output relative to the
opponent in the same match, where 50 means the two sides ran equally.

| | Amorim | C 1–5 | C 6–10 | C 11–17 | C post-pre 1–7 | C post-pre 8–10 |
|---|---|---|---|---|---|---|
| Points | 1.55 | 2.60 | 2.00 | 2.29 | 1.00 | 0.33 |
| xPts | 1.63 | 1.59 | 1.58 | 1.46 | 1.42 | 1.02 |
| Points − xPts | −0.08 | **+1.01** | +0.42 | +0.83 | −0.42 | −0.68 |
| xG diff | +0.46 | +0.38 | +0.25 | +0.27 | +0.25 | −0.69 |
| Opp-adjusted xG diff | +0.45 | +0.55 | +0.43 | +0.19 | +0.18 | −0.80 |
| Opp-adjusted xGA | −0.04 | −0.42 | −0.21 | +0.12 | +0.01 | +1.30 |
| Relative POI | 43.5 | 44.2 | 46.1 | 37.6 | 42.3 | 48.6 |
| Running distance (m) | 21,661 | 21,658 | 21,115 | 20,508 | 20,324 | 23,419 |

**H1 — results ran ahead of performance: supported.** Carrick's first 17 league matches
earned 12.97 points more than xPts. That is in the 98.7th percentile of every 17-match
window of every other Premier League team in the two seasons (610 windows). United's
jump in points − xPts across the January break was larger than that of every other club
at the same date (19 of 19). After preseason the gap reversed to below expectation.
This is the pattern you would expect from finishing and goalkeeping variance regressing
back, not from a better team.

**H2 — underlying performance deteriorated: weak, delayed, mostly defensive.**
Opponent-adjusted xG difference held up for the first ten Carrick matches (+0.55, +0.43,
against a +0.45 baseline). It then fell to about +0.18, and to −0.80 in the last three
matches. The fall comes from chances conceded (adjusted xGA moved from −0.42 to +1.30), not
chances created. At the transition date itself, United's change was not unusual: 26th
percentile of the other 19 clubs. The Bayesian change-point model gives only 14% probability
of any single mean shift in adjusted xG difference across the whole series. The PR #5
segmented regression gives a 4-week contrast of −0.76 xGD (95% CI −2.45 to +0.93). Both
point estimates follow the hypothesis, but the uncertainty does not rule out no change.

**H3/H4 — inherited physical output, then decline: not supported.**
- Relative physical output showed no change at the transition. The change-point probability
  is 7%, and the post-minus-pre change sits at the 32nd league percentile.
- On the same players, Amorim vs Carrick 2025/26 (14 players with three or more 60-minute
  starts in each), high-intensity output changed by −0.01 SD (95% CI −0.13 to +0.11).
  Against Carrick 2026/27 (9 players) the change was +0.10 SD (−0.20 to +0.39).
- A carryover-decay curve fits worse than a flat line on AIC, for both relative POI and
  running distance. The data cannot identify a conditioning half-life.
- Amorim's United already ran *less* than their opponents (relative POI 43.5), so there was
  little surplus to inherit.
- Absolute running distance did dip during Carrick's 11–17 block and the first seven matches
  after preseason (about −1,300 m per match), then recovered. The strongest change point in
  running sits in May 2026, which is end-of-season, not the transition.

**H7 — physical output and football effectiveness: associated league-wide.** Within the
same team and season, a 10-point higher relative POI goes with +0.33 xG difference (95%
cluster-bootstrap CI +0.25 to +0.41). Better second-half intensity retention goes with
better late xG difference. Game state confounds both: a team chasing a game runs and shoots
more. This is an association, not a mechanism.

## What this means

Most of the evidence supports the "results masked performance" half of the original idea.
The "inherited conditioning" half is not supported. Carrick's early run looks like a
favourable streak of finishing and saves around a team performing at roughly Amorim's level.
The later decline was defensive and tactical in character. It was not a measurable drop in
running by the same players. For a sporting director, the practical lesson is to judge a new
manager's first 10–15 matches on opponent-adjusted chance difference, not points. Here that
measure was flat while the table said the team had transformed.

## Caveats

- n is small. The last post-preseason block has 3 matches. Intervals are wide.
- Running statistics are physical output, not fitness. Units and speed thresholds are
  FotMob's and are not documented publicly.
- Opponent adjustment uses whole-season data. It is descriptive and must not be used for
  forecasting.
- Squad composition changed over summer 2026. The within-player analysis addresses this only
  for players who started in both periods.
- Match state, formation and substitutions are not yet controlled. They are partly mediators.

## Reproduce

```bash
python -m touchline_dynamics.pipeline.build_manifest data/raw 2025/2026=data/raw/football_data/E0_2526.csv 2026/2027=data/raw/football_data/E0_2627.csv
python -m touchline_dynamics.pipeline.import_matches data/raw/manifest.json data/processed/run-001
python -m touchline_dynamics.pipeline.analyze_case data/processed/run-001 configs/manchester_united.toml data/processed/case-001 --team-id 10260
python -m touchline_dynamics.pipeline.fit_case data/processed/case-001 configs/manchester_united.toml data/processed/case-001/longitudinal.json
python -m touchline_dynamics.pipeline.extended_case data/processed/run-001 data/processed/case-001 configs/manchester_united.toml --team-id 10260
```

The FotMob cache was built by the adapter on branch history (`sources/fotmob/client.py`,
not merged, pending a permission decision). Football-Data CSVs come from
football-data.co.uk under its fair-use terms.
