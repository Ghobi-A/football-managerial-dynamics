# Canonical data contract

Match-team grain: one row per (match_id, team_id), with UTC kickoff, competition, season, opponent_id, home flag, goals for/against, xG for/against (nullable together or separately if unavailable), source and source version. Team and match IDs must be stable across sources via explicit mappings. A completed match should have two reciprocal team rows; abandoned games must be marked/excluded.

Additional planned tables:
- manager spells: team_id, manager_id, effective_from, effective_to, role, source; intervals half-open and nonoverlapping.
- player-match: match_id, player_id, team_id, position, minutes, running/sprint measures and measurement definition; nullable when unobserved, never impute zero.
- events: match_id, event_id, elapsed time, team_id, player_id, event type, coordinates, provider.
- provenance: snapshot ID, source URI, retrieval UTC, SHA-256, license status, schema version.

Pre-match features may only use observations available strictly before kickoff; matches at equal kickoff must not inform each other. Match-level xG and goals are post-match values. Historical revisions require snapshot dates. Source-specific definitions of non-penalty xG and PPDA must be documented. Use explicit missingness and units.

The starter CSV validator enforces the minimal MatchTeam record only. Cross-row reciprocity, mapping, source-version columns and additional tables are ingestion milestone requirements.
