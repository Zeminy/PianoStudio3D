import unittest
import tempfile
from pathlib import Path
from contextlib import closing
from dataset import connect,add_class,import_clip,label_clip,approved,validate

def example():
    # Synthetic geometry for schema smoke test only. Not piano training data.
    return dict(schema_version=1,participant_id="test_001",session_id="s1",
        exercise="five_finger_c",hand="right",source="synthetic",
        coordinate_system="keyboard_m",frames=[
        dict(t_ms=i*33,valid=True,landmarks=[[j*.001,.03,j*.002] for j in range(21)])
        for i in range(5)])

class DatasetTests(unittest.TestCase):
    def test_dynamic_class_and_review(self):
        with tempfile.TemporaryDirectory() as d, closing(connect(Path(d)/"test.sqlite3")) as db:
            add_class(db,"new_error","Example custom error")
            sample=import_clip(db,example())
            self.assertIsNone(db.execute("SELECT class_id FROM clips WHERE id=?",(sample,)).fetchone()[0])
            label_clip(db,sample,"new_error","teacher_01")
            self.assertIsNotNone(db.execute("SELECT class_id FROM clips WHERE id=?",(sample,)).fetchone()[0])
            self.assertEqual(approved(db,"five_finger_c","right"),[])
    def test_bad_timestamp(self):
        clip=example();clip["frames"][1]["t_ms"]=0
        with self.assertRaises(ValueError): validate(clip)
    def test_occluded_frame(self):
        clip=example();clip["frames"][0]["valid"]=False
        with self.assertRaises(ValueError): validate(clip)

if __name__=="__main__": unittest.main()
