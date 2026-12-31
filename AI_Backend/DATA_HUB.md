# Local Data Hub v0.3.1

A local authenticated HTTP service for the future RealSense collector. It stores validated motion clips directly in the existing SQLite dataset, not in a second database. It is not a cloud service; only processes on this machine can connect. Do not expose this development server to the network. The database and token belong on a secured local drive, outside the public repository.

## Windows / VS Code
Open two PowerShell terminals at AI_Backend. In each, use the same virtual environment and exact database path. Terminal 1:
```powershell
python data_hub.py --db "F:/PianoDataset/piano.sqlite3"
```
Terminal 2:
```powershell
python dataset_manager.py --db "F:/PianoDataset/piano.sqlite3"
```
Open another terminal for a smoke test:
```powershell
python hub_client.py --db "F:/PianoDataset/piano.sqlite3" health
python hub_client.py --db "F:/PianoDataset/piano.sqlite3" send examples/synthetic_clip.json
python hub_client.py --db "F:/PianoDataset/piano.sqlite3" stats
python -m unittest -v
```
Sending the same JSON twice returns the same clip ID (exact-content deduplication). The GUI polls the database for external commits. Synthetic samples remain excluded from training. The API is available only while the hub process is running; stored records survive restart. If you already imported this sample, a duplicate response is expected.

## API
- GET http://127.0.0.1:8765/health — public loopback health check
- GET /v1/classes — authenticated class registry
- GET /v1/stats — authenticated counts
- POST /v1/clips — authenticated JSON motion clip, schema v1 in README.md. 201 new; 200 duplicate; 422 invalid; 503 database unavailable. Maximum body 4 MiB.
Authentication uses Authorization: Bearer <token> from hub.token next to the database. The local client reads it automatically. Never commit, share or paste the token into screenshots. It is not an Internet-facing authentication solution. Local file permissions should restrict access to the Windows user running the app.

## Collector contract
```python
from hub_client import HubClient
client = HubClient("F:/PianoDataset/piano.sqlite3")
# clip = output of future calibrated RealSense hand tracking adapter
receipt = client.send_clip(clip)
assert receipt["stored"]
```
Call once per motion clip, not per frame. The capture adapter must retain an unsent clip and retry exactly the same JSON after transient failures; the existing storage.enqueue() inbox is also available for local offline collection and GUI ingestion. The API acknowledges success only after the SQLite commit. Imported clips are unlabeled, even when a sender includes extra label fields. A reviewer creates/assigns classes in the GUI. This is a single-machine research prototype, not a production multi-user server. The RealSense capture and calibration adapter itself remains to be implemented. Only calibrated 21-landmark clips are stored, not raw RGB/depth video.
