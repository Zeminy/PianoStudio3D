# PianoStudio3D | 2027 program roadmap

Period: 2027-01-01 to 2027-12-31. Status baseline: January 1, 2027.
Mission: a beginner-focused piano coach that detects exercise-specific hand-motion errors from calibrated RGB-D observations, explains corrective feedback and verifies learning benefit. Research, product and engineering claims require evidence. No sensor purchased or model trained is assumed.

## Scope and gates
| Month | Deliverable | Exit evidence |
|---|---|---|
| Jan | Engineering audit, reproducible environment, CI tests, architecture, data inventory | tests on a documented Python/OS matrix; backup/restore drill; issue backlog |
| Feb | Dataset schema v2 proposal, migration, synthetic generator, design system | migration tests, synthetic/real isolation, reproducible generation, UI prototype tests |
| Mar | Experimental training studio, dataset QA, sensor evaluation protocol | reproducible synthetic-only benchmark, failure cases, requirements and budget comparison |
| Apr | Sensor shortlist and calibration prototype, subject protocol | measured tracking/occlusion/latency on representative motions; ethics/consent plan |
| May | Capture adapter, MIDI synchronization, label workflow | persistent end-to-end recordings, synchronized timestamps, reviewer audit |
| Jun | Pilot dataset and UX iteration | pilot quality report, inter-rater agreement, privacy review, data collection go/no-go |
| Jul | Real dataset expansion and baseline comparisons | participant-disjoint splits, provenance, per-class metrics, failure analysis |
| Aug | Real-time feedback and Unity integration | latency distribution, abstention, accessible exercise UI, sensor-loss tests |
| Sep | Beginner pilot study and beta candidate | teacher-validated corrections, usability results, defect list |
| Oct | Controlled evaluation and hardening | pre-specified analysis, security/restore/load tests, documented limitations |
| Nov | Research manuscript draft, product packaging, business validation | reproducible results, independent review, install/run documentation, interviews |
| Dec | Release decision, manuscript submission readiness and year-end review | all release gates passed or documented beta scope; archived evidence and next-year plan |

## Quarterly decision gates
Q1: reproducible software and data foundation; no claim of real-world accuracy from synthetic data.
Q2: calibrated, reliable capture and approved pilot data; hardware selection based on measured results and cost.
Q3: real-data model validated on unseen participants; useful feedback and usable integrated product.
Q4: release only if reliability, privacy, usability and research gates pass. A Q1/Q2 journal target is an aspiration, not a guarantee; funding is not a deliverable.

## Operating cadence
Weekly: review GitHub commits, issue status, verified test results, risks and next three priorities.
Monthly: compare milestone exit evidence, update risks and scope, review database, UX and research quality.
Quarterly: decide go/no-go, revise estimates with actual capacity, budget and findings.
Track progress by acceptance evidence, not number of files or arbitrary percentage. GitHub issues are work items; this document is the roadmap. Local data stays outside this public repo. Do not publish personal data, raw recordings, credentials or unapproved study records.
