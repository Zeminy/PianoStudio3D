# Quality and acceptance gates

## Engineering
- Every change has a scoped issue, acceptance criteria, reviewable commit, tests and release notes when user-facing.
- Separate source-controlled code/configuration from local data and secrets. Establish reproducible Python and Unity versions; test compatibility before selecting dependencies.
- CI: unit tests, integration tests, lint/type checks as appropriate, and documented Windows smoke test. Do not claim CI exists until configured and a run is verified.
- Pin tested dependency versions; no silent database breaking changes. Use feature branches and reviewable pull requests for substantial changes.
- Release: installation on a clean machine, rollback instructions, no unresolved critical data-loss/security defects.

## Database / backend
- SQLite initially; migration versioning, foreign keys, transactions, integrity checks, idempotent ingestion, timestamps and audit trail. WAL/concurrency policy and bounded ingestion limits must be tested rather than assumed.
- Keep real, synthetic and rejected inputs distinct. Version schema, labels, calibration and dataset manifests. Track recording participant pseudonym, session, hand, exercise, capture source and validity.
- Design multi-label and finger/joint localization explicitly; current schema is single-label per clip. Plan migration preserving existing records.
- Backup and restore drill; separate secured backup drive; document retention, consent, access and deletion policy. Do not send identifiable/raw study data to GitHub.
- API authentication, loopback by default; any remote access requires a separate threat model, TLS, authentication and authorization design. Never expose current prototype server directly.

## UX/UI
- Separate researcher Dataset Studio from beginner Piano Coach. Design tokens, type, spacing, responsive layouts, keyboard navigation, readable contrast and meaningful status/error/empty states.
- Avoid relying on color alone. Provide tracking-quality indicators, concise corrections, safe pause and actionable feedback. Do not claim a single universal ideal hand angle or diagnose injuries.
- Usability tasks: start a lesson, calibrate sensor, record/review a clip, recover from disconnect, understand correction, and track progress. Observe task completion and feedback; define targets before formal tests.

## AI / research
- Synthetic data is for plumbing and experimental benchmarking, never evidence of real-world accuracy. Keep synthetic models and reports separately marked.
- Teachers define contextual labels; document inter-rater agreement, ambiguous cases, dataset provenance and participant-disjoint splits. Reserve an untouched external evaluation set.
- Compare simple geometry/rule baselines with learned models. Report macro F1, per-class precision/recall, confusion matrix, uncertainty/abstention, coverage and failure cases.
- Candidate performance objectives (not achieved results): 30 fps tracking, p95 feedback latency <=150 ms, macro F1 >=0.85 on unseen participants. Revise based on feasibility and pre-specified evaluation.
- Sensor selection based on measured depth/landmark error, occlusion, frame rate, coverage, cost and support. Reference measurements needed for any accuracy claim.
- Obtain institutional/ethics approval as applicable and informed consent before participant collection. Use pseudonyms and study IDs, not names. Determine sample size from study design/power analysis. Do not intentionally force painful motion.
- Study learning effects with appropriate comparison, teacher assessment and retention test. Record protocol and limitations; no guaranteed journal acceptance.

## Definition of done
An issue is complete only when acceptance tests and relevant evidence are linked, documentation is updated, data safety is checked, and remaining limitations are recorded. Code pushed alone is not completion.
