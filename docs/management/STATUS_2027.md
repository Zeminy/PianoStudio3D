# Status baseline | 2027-01-01

## Verified from user-provided local evidence
- Git main synced at 832a5a5 before this planning update; clean tree.
- Python 3.14.5 and PySide6 6.12.1 installed per terminal output.
- Dataset Manager opened with F:/PianoDataset/piano.sqlite3.
- GUI showed 5 classes, 1 synthetic clip, 1 unlabeled clip and 1 participant ID; preview showed frame 1/30.
- Data Hub printed startup URL http://127.0.0.1:8765 and database path. Startup is not an end-to-end API test.

## Not verified
- Full unit tests (previous terminal command concatenation failed); automated CI, backup/restore, API authenticated upload/deduplication and persistence after restart.
- Synthetic generator beyond the single demo, real-data model, sensor compatibility/calibration, raw depth capture, MIDI, live feedback, Unity runtime and research outcomes.
- No real training clips or chosen sensor confirmed.

## Initial risks
| Risk | Severity | Response |
|---|---|---|
| Hardware/software compatibility | High | test a supported Python environment and compare sensor models before purchase |
| Data quality/occlusion | High | calibration protocol, validity masks, teacher review, abstention |
| Dataset leakage | High | participant-disjoint split, provenance and duplicate detection |
| Public repository/privacy | High | external local storage, no credentials or identifiable recordings |
| Data loss | High | backup restore tests and separate secured drive |
| Scope creep / limited capacity | High | quarterly gates; time-box features; prefer small working vertical slices |
| Research novelty uncertain | High | structured literature review, explicit hypotheses and baseline comparisons |
| Overcorrecting beginners | High | teacher-defined exercise criteria, uncertainty and no pain-inducing instructions |

## Weekly review template
Date / Git HEAD / issue changes / evidence of completed work / local test logs and dataset counts (aggregate only) / risks and blockers / three next actions / decisions required. Explicitly distinguish observed vs unverified. Do not infer local state from remote commits.
