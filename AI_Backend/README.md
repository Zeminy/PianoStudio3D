# PianoStudio3D — Dataset & ML foundation (v0.2)

Sensor-independent prototype. It does not yet connect to a RealSense or contain a trained model. No real participant data is included. Run from this directory using Python 3.10 or newer:

```sh
python -m venv .venv
# Activate the virtual environment for your OS
python -m pip install -r requirements.txt
python dataset.py init
python dataset.py classes
python -m unittest -v
```

## Data contract

Import one JSON file per motion clip. Fields:
- schema_version: 1
- participant_id: pseudonymous, stable across sessions (do not use names)
- session_id: unique per recording session
- exercise: e.g. five_finger_c
- hand: left or right
- source: realsense, other_calibrated, or synthetic
- coordinate_system: keyboard_m (X along keyboard to the player's right, Y up from top of unpressed white key surfaces, Z away from player; right-handedness of this basis is not assumed)
- frames: 5–600 frames, each with t_ms (strictly increasing milliseconds), valid (true), landmarks (21 arrays of [x,y,z] in meters, standard MediaPipe hand ordering 0–20). A future capture adapter must calibrate the camera-to-keyboard transform and validate depth/occlusion before emitting a clip. Never set invalid depth to zero. Use consistent windows around a keystroke or a defined exercise gesture, e.g. one second with synchronized timestamps.

Storage: local SQLite database at data/piano.sqlite3, not tracked by Git. Each imported clip is pending by default. One teacher-reviewed class per clip in v1; later extend to multilabel annotation and finger/joint IDs. Keep recordings local, obtain consent, use pseudonymous IDs, and avoid deliberately forcing painful or extreme postures. Class names and IDs are persisted in SQLite; IDs are not assumed to be contiguous or zero-based.

## Collect, create a class, review

```sh
python dataset.py add-class curved_finger_error "Teacher-defined example error"
python dataset.py import clip.json
python dataset.py pending
python dataset.py label CLIP_ID flat_fingers --reviewer teacher_01
python dataset.py stats
```

The import command prints the actual CLIP_ID. Predictions never become ground truth automatically. Synthetic clips are accepted for plumbing tests but excluded from training.

## Train and evaluate

```sh
python train.py --exercise five_finger_c --hand right --output models/baseline_v1.joblib
python predict.py models/baseline_v1.joblib clip.json
```

Random Forest uses normalized joint geometry, unsigned joint angles, height and temporal statistics. It performs a participant-disjoint holdout with every observed class represented in both sets, and refuses insufficient data. Report includes per-class precision/recall/F1, macro average, clip IDs and participant counts. A model only knows reviewed classes actually observed during training. Collect many independent participants and varied sessions; retain a separate untouched external test cohort before claiming accuracy. Small holdouts are not evidence of generalization. Prediction scores are not calibrated probabilities; the default abstention threshold is an experimental setting. Only load trusted joblib files. This baseline does not explicitly compute signed hyperextension or infer muscle tension; teacher validation is essential.

## Next integration

RealSense RGB/depth alignment -> 21 hand landmarks -> robust metric 3D reconstruction -> keyboard calibration -> valid clip buffer -> import_clip -> teacher review -> training -> live prediction -> Unity. Add per-finger labels, MIDI synchronization, and live UI only after the recording pipeline is verified. Existing Unity scripts remain unchanged.
