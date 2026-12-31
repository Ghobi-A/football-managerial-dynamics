# Briefing: sporting director and coaching staff

*Manchester United, league matches to 28 Nov 2026. This briefing reads with `docs/FINDINGS.md`, `audit/` and `recommendations.md`.*

## Tier 1: established findings (reproduced independently; see `docs/audit/reproduction.md`)

1. **Carrick's early results ran well ahead of the chances.**
   - Over his first 17 league matches the team took 12.7 more points than shot-level expected points.
   - Replaying every match from its own shots under an independent-shot xG model, a gap that large appears in roughly 0.3–0.4% of replays.
   - What this means: the results were very unusual *given the chances recorded and that model*. It does **not** mean luck caused the results, and it is not the probability that the team was "really" worse.
2. **Most of the gap was finishing and shot-stopping that did not last.** Per match against Amorim's 2025/26 baseline:

   | Component | Change |
   |---|---|
   | Shot placement | +0.25 |
   | Post-shot conversion | +0.20 |
   | Goalkeeper goals prevented | +0.26 |

   All three reverted in 2026/27 with the same goalkeeper. The accounting sums exactly to the recorded goals.
3. **One genuine early improvement:** chances conceded fell (npxGA from 1.32 to 1.15) after the switch to a back four.
4. **After preseason, chances conceded in the central box rose to 1.06 xG per match**, against 0.64 under Amorim and 0.66 under Carrick in 2025/26. That is 1.45× the league-average team.
5. **Physical output: the evidence differs by season.**
   - *Carrick 2025/26:* running output by the same players was equivalent to Amorim-era levels within ±0.2 SD, with or without match-clustered resampling.
   - *Carrick 2026/27:* the result is **inconclusive**. The clustered interval is [−0.37, +0.27] SD.
   - Neither season shows a decline, and neither shows that fitness was inherited.

## Tier 2: plausible explanations for the central vulnerability (consistent with the data, not established)

| Mechanism | What the data show | Why it is not established |
|---|---|---|
| **Loss of midfield screening** | Casemiro started 15 of Carrick's 17 matches in 2025/26 and none of 10 in 2026/27. Open-play central xG conceded per match rose from 0.55 to 0.82 | Every 2026/27 change is confounded with his absence: opponents, preseason, other personnel. A defensive midfielder's screening cannot be measured from shot data |
| **Set-piece and penalty defending** | Central xG conceded from set pieces rose from 0.13 to 0.32 per match, and from penalties from 0.04 (Amorim) to 0.16. Together that is about a third of the 2026/27 rise | Ten matches. Set-piece xG is lumpy, and penalties depend on refereeing |
| **Defensive transitions** | Fast-break xG conceded did *not* rise (0.13 → 0.11) | FotMob's "FastBreak" tag is narrow. Transitions that end in settled possession are labelled open play |
| **Full-back positioning** | Wide-box xG conceded rose to 1.42× the league average in 2026/27 | Wide-box shots are few. Crosses allowed, full-back height and cut-backs need event data |
| **Centre-back pairing** | Open-play central xG conceded was higher when Martínez started in 2026/27 (1.05, n=7) than when he did not (0.28, n=3) | n=3 against 7, and confounded by opponent. Not a basis for selection |

## Tier 3: hypotheses that need more data

| Question | Data needed |
|---|---|
| Is the screen broken by passes between the lines? | Event data: pass end locations into zone 14 and the box, and the defending midfielders' positions at the pass |
| Is rest defence too thin when attacking? | Tracking data: number of players behind the ball at possession loss, and distance to the nearest defender |
| Is the line too deep or too high? | Tracking data: defensive line height and team compactness by phase of play |
| Are full-backs caught upfield? | Tracking and event data: full-back average position, and crosses or cut-backs allowed from their side |
| Is any physical decline hidden by tactics? | Club GPS and training load. Match running cannot answer this |
| Validation of all the above | A video protocol: code every central-box chance conceded (n ≈ 50 in 2026/27) for its origin, the defenders present and the screening failure, with two analysts blind to each other |

## Recommendations

**Immediate (next 4 matches).**
- Re-establish a single-pivot screening role with explicit zone-14 responsibility. Review set-piece marking assignments.
- *KPI:* open-play central-box xG conceded ≤ 0.60 per match, and set-piece xG conceded ≤ 0.20 per match (rolling 6 matches).

**Medium term (to the January window).**
- Run the video coding protocol above on every 2026/27 central chance conceded, then rebuild the defensive-block principles around the failure modes it identifies.
- Improve shot selection: cut the outside-box share of shots from 45% to 35% or below.
- *KPIs:* central-box xG per shot conceded ≤ 0.15; outside-box share ≤ 35%.

**Long term (recruitment).**
- If the video coding confirms a screening deficit, prioritise a defensive midfielder profiled on ball-winning *in front of* the box. Use event and tracking data from a licensed provider for the shortlist.

**Governance.**
- Evaluate the head coach on opponent-adjusted xG difference and points minus xPts over at least 10 matches.
- Treat a cumulative points−xPts residual beyond ±6 as a variance alarm, not a verdict.

**Not recommended:** a conditioning overhaul. No evidence of physical decline was found, and the 2026/27 estimate is inconclusive rather than negative.

## Validation plan

- Fix the KPI thresholds above in advance. Review at 6 and 12 matches.
- Count an intervention as working only if the rolling KPI crosses its threshold and stays there for 6 matches.
- Compare against the same matches' opponent baselines (opponent-adjusted) so a soft run of fixtures does not count as success.
- The scenario tool's "+9.8 xPts" is what restoring 2025/26 central-box protection *would* be worth on 2026/27 shots. Its interval reflects match-to-match variation in that projection only. It does not measure the likelihood that any tactical change achieves the restoration.
