# Sprint 01 | Jan 1–17, 2027

Goal: establish a reliable baseline before adding AI features.

1. Run existing tests separately; document exact interpreter and dependency versions. Verify Git clean state.
2. Verify data hub /health, authenticated sample upload, duplicate upload, GUI refresh, persistence after restart. Use synthetic demo only; no private token in logs.
3. Create and restore SQLite backup into a separate test folder; verify row counts and integrity. Never overwrite active data.
4. Audit dataset schema, file retention, ingestion, database concurrency, migration and privacy; identify issues with reproductions.
5. Draft UX flows for Dataset Studio and beginner coach; prioritize error/empty states and sensor disconnected behavior.
6. Plan deterministic synthetic generation and evaluation isolation; do not train production model from fake data.

Exit criteria: evidence for existing system, clear defects/backlog, reproducible test commands, storage verification and agreed scope for sprint 02. No sensor purchase required. Dates are planning estimates and may be adjusted around available capacity.
