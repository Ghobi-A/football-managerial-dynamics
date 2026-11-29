# Recommendations and opportunity matrix

Recommendations follow from `findings-v2.md`. "Impact" is the scenario tool's
projection on United's 2026/27 shots (`pipeline/scenario_case.py`): what the
change would be worth *if achieved*, holding shot volumes fixed. Its interval
reflects match-to-match variation only. It is not the probability that coaching
achieves the change.

## Opportunity matrix

| # | Intervention | Horizon | Evidence | Impact (xPts / 38 matches) | Confidence | Feasibility | Cost if wrong |
|---|---|---|---|---|---|---|---|
| 1 | Protect the central box: restore Carrick 2025/26's back-four spacing and midfield screen | Immediate tactical | Central-box xGA rose from 0.66 to 1.06; xG/shot conceded 0.14 → 0.22; 1.45× league. Measured by two methods, at two time scales | **+9.8 [7.4, 12.3]** | Medium-high | High: the team did this in 2025/26 with largely the same players | Low |
| 2 | Shot selection: cut speculative long-range shots back to Amorim-era share, work the ball into the central box | Medium-term coaching | Outside-box share 34% → 45%, permutation p = 0.017; xG/shot outside box 0.04 | +0.7 [−0.1, 1.6] | Medium | Medium | Low |
| 3 | Wide-area defending to league average | Immediate / medium | Wide-box vulnerability 1.42× in 2026/27 vs 0.56× in 2025/26 | +1.3 [0.6, 2.2] | Medium | Medium | Low |
| 4 | Combined 1–3 | — | — | +12.1 [9.1, 15.2] | — | — | — |
| 5 | Judge managers on opponent-adjusted xG difference and xPts, not points, for the first 10–15 matches | Governance | Carrick's +12.7 residual had a 0.3% replay probability, and the other 12 changes averaged −0.14/match | Avoids decisions on noise | High | High | Moderate if ignored |
| 6 | Recruit a central midfielder/centre-back profile that limits central-box shots | Long-term recruitment | Rec 1 is structural across two managers' shapes after preseason; event/tracking data needed to locate the role | Underpins rec 1 | Low-medium | Low (window, cost) | High |
| 7 | Do **not** prioritise a conditioning overhaul on these data | — | Physical output equivalent to Amorim-era within ±0.2 SD; no physical decline found | — | Medium | — | Wasted resource |

Not recommended: anything that depends on repeating the 2025/26 finishing or
goalkeeping. The +10% finishing scenario (+2.5 xPts) is shown only as a reference;
the data say it is not controllable.

## What to retain

- From **Amorim:** chance creation (npxG 1.68 per match, a central attacking mix) and the physical base, which stayed level.
- From **Carrick 2025/26:** the 4-2-3-1 defensive organisation that forced opponents wide and outside the box.

Both are supported by evidence. A side that combines Amorim-level creation with Carrick-2025/26 chance prevention would project at about +0.53 xGD per match, the best of the three periods on both components.

## KPIs to monitor (rolling 6 matches, opponent-adjusted)

| KPI | Target | Why |
|---|---|---|
| Central-box xGA per match | ≤ 0.70 | Recommendation 1 |
| xG per central-box shot conceded | ≤ 0.15 | Quality, not just volume |
| Outside-box share of own shots | ≤ 35% | Recommendation 2 |
| Opponent-adjusted xG difference | ≥ +0.3 | Manager evaluation |
| Points − xPts, cumulative | Flag beyond ±6 | Variance alarm, both directions |
| Same-player high-intensity z-score | Within ±0.2 SD of baseline | Physical-output guardrail |

## What needs better data

- Rest-defence structure, pressing triggers and transition losses need event data (e.g. StatsBomb, licensed).
- Line height, compactness and off-ball spacing need tracking data (e.g. SkillCorner, licensed).
- Fitness and training load need club physiology data; match running is not a substitute.
