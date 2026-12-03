# Football economics — ownership incentives and managerial decision quality

Status: proposed research track, separate from sporting attribution. Test whether United's commercial resilience permits a longer managerial horizon and whether dismissal was consistent with sporting, financial or governance objectives. Do not infer private motives from financial outcomes.

## Sources
Primary: https://ir.manutd.com/en ; SEC annual and interim filings, including https://www.sec.gov/Archives/edgar/data/1549107/000110465926110384/manu-20260630x20f.htm ; official appointment/dismissal statements, UEFA distributions and Premier League rules. Record publication dates and distinguish decision-date information from hindsight. Use audited accounts and independently corroborated reporting; no unsupported compensation estimates.

## Work
- Build annual/quarterly financial panel, preferably 2012 onward: commercial, broadcast, matchday, wages, operating profit before/after player disposals, EBITDA, operating cash, transfer cash flows, capex, debt, interest, dividends, equity injections, exceptional charges and FX. Separate accounting and cash metrics, nominal and real GBP.
- Estimate short/medium-term revenue sensitivity to league position, European qualification and lagged sporting success; control for rights cycles, COVID, inflation, sponsor renewals and stadium capacity. Benchmark comparable clubs with harmonised definitions and report uncertainty; small samples imply descriptive estimates and scenario bounds.
- Model actual financing vs counterfactual without acquisition-related debt and dividend extraction. Separate acquisition debt from operating borrowing, interest from FX, dividends from operating expenses; account for replacement funding and avoid assuming all saved cash would be retained. Model transfer and infrastructure commitments and liquidity.
- Compare retention, dismissal and delayed review scenarios: incremental compensation, coaching payroll, recruitment/system-switch costs, expected qualification revenue, player asset values and cash constraints. Use ranges and break-even qualification probabilities, avoid double counting sunk costs. Distinguish ex ante and ex post scenarios.
- Map documented governance objectives and public statements to observable actions; test alternative explanations including tactical disagreements, authority, squad fit, financial constraints and sporting ambition. No claim of private motives absent direct evidence.
- Link sporting attribution results only after validation; preserve independent conclusion and locked prediction holdout. Deliver reproducible financial dataset with provenance, scenario model, sensitivity figures and decision memo.

## Initial verified anchor (FY2026, retrospective only)
SEC 20-F reports revenue £677.649m, commercial £317.329m, operating profit £22.635m, operating loss before intangible disposals £24.246m, net finance costs £69.620m and cash interest paid £38.9m. Exceptional items £8.209m combine Amorim departure, restructuring and pension-related charges: do not attribute entire amount to dismissal. The club explicitly identifies sporting performance as a revenue risk. These anchors motivate testing resilience, not assuming independence.

## First implementation

`touchline_dynamics.research.football_economics` provides an audited FY2025–FY2026 baseline and a break-even threshold for comparing immediate dismissal with retention or delayed review. Enter incremental switch cost and net qualification value on the same present-value basis. The output is the required increase in qualification probability. Compare it with the feasible change between the comparator's probability and 100%. For example, an illustrative £10m switch cost and £40m qualification value imply a 25 percentage-point improvement. These inputs are synthetic.

| Audited metric | FY2025 | FY2026 |
|---|---:|---:|
| Revenue | £666.514m | £677.649m |
| Commercial share of revenue | 50.0% | 46.8% |
| Operating result before intangible disposals | −£67.172m | −£24.246m |
| Operating result after intangible disposals | −£18.430m | £22.635m |

The two-year comparison describes the composition of revenue and the dependence of the FY2026 operating profit on intangible disposals. Peer-relative commercial resilience and revenue sensitivity require a longer panel. Source is [FY2026 Form 20-F, Item 5.A](https://www.sec.gov/Archives/edgar/data/1549107/000110465926110384/manu-20260630x20f.htm). For the decision-date information set, the [original FY2025 Form 20-F](https://www.sec.gov/Archives/edgar/data/1549107/000110465925091251/0001104659-25-091251-index.htm) was filed on 18 September 2025. The subsequent interim filing's maximum settlement provision and asset write-off represent different quantities. Neither can be directly substituted for incremental cash cost. No Manchester United qualification scenario is calibrated in this first pass.
