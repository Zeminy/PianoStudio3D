"""Persistent dataset inbox and consistent SQLite backups."""
import argparse
import hashlib
import json
import os
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from dataset import DEFAULT_DB, connect, validate

def folders(db_path=DEFAULT_DB):
    root=Path(db_path).resolve().parent
    result={name:root/name for name in ("inbox","processed","rejected","backups")}
    for p in result.values(): p.mkdir(parents=True,exist_ok=True)
    return result

def enqueue(clip, db_path=DEFAULT_DB):
    """Future capture adapter calls this after metric calibration and clip validation."""
    validate(clip)
    inbox=folders(db_path)["inbox"]
    target=inbox/(uuid.uuid4().hex+".json")
    tmp=target.with_suffix(".tmp")
    try:
        with tmp.open("x",encoding="utf-8") as f:
            json.dump(clip,f,allow_nan=False,separators=(",",":"))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp,target)
    finally:
        tmp.unlink(missing_ok=True)
    return target

def store_clip(db, clip):
    """Atomic, idempotent insert. Existing manual imports are also checked."""
    validate(clip)
    payload=json.dumps(clip,allow_nan=False,sort_keys=True,separators=(",",":"))
    digest=hashlib.sha256(payload.encode("utf-8")).hexdigest()
    db.execute("""CREATE TABLE IF NOT EXISTS imported_content(
        digest TEXT PRIMARY KEY, clip_id TEXT NOT NULL REFERENCES clips(id))""")
    with db:
        # Serialize competing writers before checking the digest.
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT clip_id FROM imported_content WHERE digest=?",(digest,)).fetchone()
        if row:
            return row[0],False
        # Prior dataset.py imports are not indexed until encountered here.
        for row in db.execute("""SELECT id,payload FROM clips WHERE participant_id=? AND session_id=?
            AND exercise=? AND hand=? AND source=?""",
            (clip["participant_id"],clip["session_id"],clip["exercise"],clip["hand"],clip["source"])):
            old=json.dumps(json.loads(row["payload"]),allow_nan=False,sort_keys=True,separators=(",",":"))
            if old==payload:
                db.execute("INSERT INTO imported_content VALUES (?,?)",(digest,row["id"]))
                return row["id"],False
        sid=uuid.uuid4().hex
        db.execute("""INSERT INTO clips(id,participant_id,session_id,exercise,hand,source,payload)
            VALUES (?,?,?,?,?,?,?)""",(sid,clip["participant_id"],clip["session_id"],clip["exercise"],
            clip["hand"],clip["source"],payload))
        db.execute("INSERT INTO imported_content VALUES (?,?)",(digest,sid))
        return sid,True

def archive_file(path, folder):
    dst=folder/(uuid.uuid4().hex+"_"+path.name)
    os.replace(path,dst)
    return dst

def drain(db_path=DEFAULT_DB, limit=25):
    """Single consumer recommended. Database commit precedes archiving; replay is safe."""
    paths=folders(db_path)
    results=[]
    with closing(connect(db_path)) as db:
        for path in sorted(paths["inbox"].glob("*.json"))[:limit]:
            try:
                clip=json.loads(path.read_text(encoding="utf-8"))
                sid,new=store_clip(db,clip)
            except (ValueError,TypeError,KeyError) as exc:
                try:
                    dst=archive_file(path,paths["rejected"])
                    dst.with_suffix(".error.txt").write_text(str(exc),encoding="utf-8")
                    results.append(("rejected",dst.name,str(exc)))
                except OSError as e:
                    results.append(("retry",path.name,str(e)))
                continue
            except (OSError,sqlite3.Error) as exc:
                results.append(("retry",path.name,str(exc)))
                continue
            try:
                archive_file(path,paths["processed"])
                results.append(("imported" if new else "duplicate",path.name,sid))
            except OSError as exc:
                results.append(("retry",path.name,str(exc)))
    return results

def backup(db_path=DEFAULT_DB):
    folder=folders(db_path)["backups"]
    name=datetime.now(timezone.utc).strftime("piano_%Y%m%dT%H%M%S_")+uuid.uuid4().hex[:8]+".sqlite3"
    target=folder/name
    tmp=target.with_suffix(".tmp")
    try:
        with closing(connect(db_path)) as src, closing(sqlite3.connect(tmp)) as dest:
            src.backup(dest)
            if dest.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
                raise RuntimeError("Backup integrity check failed")
        os.replace(tmp,target)
    finally:
        tmp.unlink(missing_ok=True)
    return target

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,default=DEFAULT_DB)
    s=p.add_subparsers(dest="cmd",required=True)
    i=s.add_parser("enqueue");i.add_argument("file",type=Path)
    s.add_parser("drain");s.add_parser("backup")
    a=p.parse_args()
    if a.cmd=="enqueue": print(enqueue(json.loads(a.file.read_text(encoding="utf-8")),a.db))
    elif a.cmd=="drain":
        for result in drain(a.db): print(*result)
    else: print(backup(a.db))

if __name__=="__main__": main()
