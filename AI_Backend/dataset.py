"""Local, sensor-independent dataset registry. One clip = one hand, one exercise."""
import argparse
import json
import math
import re
import sqlite3
import uuid
from pathlib import Path
from contextlib import closing

ROOT = Path(__file__).resolve().parent
DEFAULT_DB = ROOT / "data" / "piano.sqlite3"
SCHEMA_VERSION = 1
DEFAULT_CLASSES = {
    "correct_posture": "Teacher-approved technique for the specified exercise.",
    "flat_fingers": "Excessively extended fingers for this exercise.",
    "collapsed_joint": "Teacher-confirmed reverse bending of a finger joint.",
    "excessive_finger_lift": "Unnecessary finger lifting during the exercise.",
}

def connect(path=DEFAULT_DB):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    with db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS classes(
            id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, description TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS clips(
            id TEXT PRIMARY KEY, participant_id TEXT NOT NULL, session_id TEXT NOT NULL,
            exercise TEXT NOT NULL, hand TEXT NOT NULL, source TEXT NOT NULL,
            payload TEXT NOT NULL, class_id INTEGER REFERENCES classes(id),
            reviewer TEXT, reviewed_at TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        """)
        for name, desc in DEFAULT_CLASSES.items():
            db.execute("INSERT OR IGNORE INTO classes(name,description) VALUES (?,?)", (name,desc))
    return db

def add_class(db, name, description):
    if not re.fullmatch(r"[a-z][a-z0-9_]{1,63}", name) or not description.strip():
        raise ValueError("Use a snake_case class name and nonempty description")
    with db:
        db.execute("INSERT INTO classes(name,description) VALUES (?,?)", (name,description))

def valid_number(x):
    return type(x) in (float,int) and math.isfinite(x)

def validate(clip):
    if not isinstance(clip,dict) or clip.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("Expected schema_version 1")
    for k in ("participant_id","session_id","exercise"):
        if not isinstance(clip.get(k),str) or not clip[k].strip():
            raise ValueError("Missing " + k)
    if clip.get("hand") not in ("left","right"):
        raise ValueError("hand must be left or right")
    if clip.get("source") not in ("realsense","other_calibrated","synthetic"):
        raise ValueError("Invalid source; webcam-only relative depth is not metric")
    if clip.get("coordinate_system") != "keyboard_m":
        raise ValueError("Expected calibrated keyboard_m coordinates")
    frames = clip.get("frames")
    if not isinstance(frames,list) or not 5 <= len(frames) <= 600:
        raise ValueError("Expected 5 to 600 frames")
    prev = -math.inf
    for f in frames:
        if not isinstance(f,dict):
            raise ValueError("Invalid frame")
        t = f.get("t_ms")
        if not valid_number(t) or t < 0 or t <= prev:
            raise ValueError("Frame times must be nonnegative and strictly increasing")
        prev = t
        if f.get("valid") is not True:
            raise ValueError("Invalid or occluded frame; segment a clean clip first")
        points = f.get("landmarks")
        if not isinstance(points,list) or len(points)!=21 or any(
            not isinstance(p,list) or len(p)!=3 or not all(valid_number(x) for x in p)
            for p in points):
            raise ValueError("Expected 21 finite XYZ landmark triples in meters")
        palm = math.dist(points[0],points[9])
        if palm <= 1e-6:
            raise ValueError("Degenerate wrist-to-middle-MCP distance")
    return clip

def import_clip(db, clip):
    validate(clip)
    sample_id = uuid.uuid4().hex
    with db:
        db.execute("""INSERT INTO clips(id,participant_id,session_id,exercise,hand,source,payload)
        VALUES (?,?,?,?,?,?,?)""", (sample_id,clip["participant_id"],clip["session_id"],
            clip["exercise"],clip["hand"],clip["source"],json.dumps(clip,allow_nan=False)))
    return sample_id

def label_clip(db, sample_id, name, reviewer):
    if not reviewer.strip():
        raise ValueError("Reviewer ID required")
    row = db.execute("SELECT id FROM classes WHERE name=?", (name,)).fetchone()
    if row is None:
        raise ValueError("Unknown class; create it first")
    with db:
        cur = db.execute("""UPDATE clips SET class_id=?,reviewer=?,reviewed_at=CURRENT_TIMESTAMP
        WHERE id=?""", (row["id"],reviewer,sample_id))
        if cur.rowcount != 1:
            raise ValueError("Unknown clip ID")

def approved(db, exercise, hand):
    return db.execute("""SELECT clips.*,classes.name AS label FROM clips JOIN classes
        ON clips.class_id=classes.id WHERE reviewer IS NOT NULL AND source!='synthetic'
        AND exercise=? AND hand=? ORDER BY clips.id""", (exercise,hand)).fetchall()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",type=Path,default=DEFAULT_DB)
    sub=parser.add_subparsers(dest="cmd",required=True)
    sub.add_parser("init")
    sub.add_parser("classes")
    p=sub.add_parser("add-class"); p.add_argument("name"); p.add_argument("description")
    p=sub.add_parser("import"); p.add_argument("file",type=Path)
    p=sub.add_parser("label"); p.add_argument("id"); p.add_argument("name"); p.add_argument("--reviewer",required=True)
    sub.add_parser("pending")
    sub.add_parser("stats")
    args=parser.parse_args()
    with closing(connect(args.db)) as db:
        if args.cmd=="init": print(args.db)
        elif args.cmd=="classes":
            for row in db.execute("SELECT * FROM classes ORDER BY id"): print(dict(row))
        elif args.cmd=="add-class": add_class(db,args.name,args.description)
        elif args.cmd=="import": print(import_clip(db,json.loads(args.file.read_text(encoding="utf-8"))))
        elif args.cmd=="label": label_clip(db,args.id,args.name,args.reviewer)
        elif args.cmd=="pending":
            for row in db.execute("SELECT id,participant_id,exercise,hand,source FROM clips WHERE class_id IS NULL"): print(dict(row))
        elif args.cmd=="stats":
            for row in db.execute("""SELECT COALESCE(classes.name,'UNLABELED') AS label,source,exercise,hand,
                    COUNT(*) AS clips,COUNT(DISTINCT participant_id) AS participants
                    FROM clips LEFT JOIN classes ON clips.class_id=classes.id
                    GROUP BY label,source,exercise,hand"""): print(dict(row))

if __name__=="__main__":
    main()
