# Dataset Manager v0.3

## Start

From AI_Backend, activate your Python environment, then:
```sh
python -m pip install -r requirements-gui.txt
python dataset_manager.py
```
The default database is data/piano.sqlite3. For a different drive:
```sh
python dataset_manager.py --db "D:/PianoDataset/piano.sqlite3"
```
Use the same --db for storage.py, dataset.py and train.py. Keep your external folder outside the public repository. In the GUI, the database location is displayed at the top. The local data and model folders are ignored by Git. Models trained by the GUI are stored under models/ next to the database (default data/models/).

## Collect and review

Create classes, import JSON, filter and preview motion clips, confirm a label with a reviewer ID, export an individual clip or back up the entire database. The GUI scans the inbox every 2.5 seconds while open. It does not need RealSense to test the workflow. Import examples/synthetic_clip.json or enqueue it:
```sh
python storage.py enqueue examples/synthetic_clip.json
python storage.py drain
python storage.py backup
python -m unittest -v
```
A future RealSense capture adapter should call storage.enqueue(clip, db_path) after producing a validated clip in calibrated keyboard_m coordinates, per README.md. Do not write incomplete files directly to the inbox; use the atomic enqueue function. The adapter is not included yet. One clip is one hand and one exercise gesture; keep timestamps and participant/session metadata. Only use pseudonymous IDs and consented data.

The inbox keeps pending files even after restart; a successful database transaction precedes archiving to processed/. Replays of the same canonical JSON are deduplicated, including existing direct CLI imports. Invalid JSON is moved to rejected/ with an error note. Transient disk/database errors leave input for retry. Use a single inbox consumer at a time. Exact-content deduplication does not identify similar motion or recordings with modified metadata.

The Backup database button creates a consistent SQLite snapshot with an integrity check. For recovery, close all programs using the database, keep a copy of the original, and open the backup as a separate database with --db to verify it. A same-drive backup does not protect against drive failure; periodically copy verified snapshots to a separate secured drive. Backups include imported records and labels but not unprocessed inbox files or model artifacts. Copy those separately if needed. Processed JSON is retained as a second copy and takes additional disk space. No automatic deletion is implemented.

The GUI labels single clips and trains the existing participant-disjoint Random Forest baseline in a separate process. Synthetic data is excluded from training. No pre-trained model, live camera streaming, automatic semantic labeling, raw RGB/depth recording, or simultaneous multi-hand capture is included. Preview renders top and side projections of stored 3D points, not a video. Training only works once enough real reviewed clips are available. Tests are provided; hardware and desktop UI require local verification.
