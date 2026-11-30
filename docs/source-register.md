# Candidate data sources

No source has been acquired or permission verified. Record terms, retrieval date, version/hash, coverage, definitions, allowed uses and redistribution status before ingestion.

| Candidate | Potential coverage | Gate |
|---|---|---|
| Official club/league announcements | Manager appointments and departures | Verify dates and caretaker spells |
| FotMob | Fixtures, match xG and selected event summaries | Confirm access method, terms, historical coverage and metric definitions; no assumed API permission |
| Football-Data.co.uk | Historical results and pre-match odds | Check terms and season coverage |
| StatsBomb Open Data | Selected competitions, event data | Check license/attribution and actual coverage; do not assume current PL matches |
| Kaggle datasets/competitions | Historical benchmarks | Check each dataset license, source provenance and temporal coverage |
| Licensed tracking providers or club data | Running, sprinting, physiological measures | Access/consent/license required; not assumed available |

Source-specific adapters should produce canonical records and a manifest. Retain raw snapshots locally only where permitted. Do not commit credentials, private player information or restricted data. Keep xG/PPDA definitions consistent or analyze providers separately. Missing tracking data is a feasibility constraint, not a reason to manufacture proxies.

## Permission status (2026-11-29)
- **FotMob:** no written permission. The cache stays local and the fetcher is not committed. On 2026-11-30 the owner chose to publish **aggregate statistics only** (docs and site) and accepted the risk; see `docs/decisions.md`.
- **Football-Data.co.uk:** fair-use terms for private and academic use. The CSVs are not redistributed.
- **StatsBomb and SkillCorner open data:** licences require attribution. Neither covers current Premier League matches, so they are suitable only for method validation.
