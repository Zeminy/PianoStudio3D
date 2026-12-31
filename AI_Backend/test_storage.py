import unittest
import tempfile
import json
import sqlite3
from pathlib import Path
from contextlib import closing
from dataset import connect
from storage import enqueue,drain,backup,folders,store_clip
from test_dataset import example

class StorageTest(unittest.TestCase):
    def test_ingest_dedupe_backup(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"piano.sqlite3"
            clip=example()
            enqueue(clip,path);enqueue(clip,path)
            result=drain(path)
            self.assertCountEqual([r[0] for r in result],["imported","duplicate"])
            with closing(connect(path)) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM clips").fetchone()[0],1)
                self.assertIsNone(db.execute("SELECT class_id FROM clips").fetchone()[0])
                self.assertFalse(store_clip(db,clip)[1])
            with closing(sqlite3.connect(backup(path))) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM clips").fetchone()[0],1)
    def test_rejected_input(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"piano.sqlite3"
            p=folders(path)
            (p["inbox"]/"bad.json").write_text("{bad",encoding="utf-8")
            self.assertEqual(drain(path)[0][0],"rejected")
            self.assertEqual(len(list(p["rejected"].glob("*.json"))),1)

if __name__=="__main__": unittest.main()
