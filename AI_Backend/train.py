"""Baseline supervised classifier; never trains on unreviewed or synthetic samples."""
import argparse
import json
from pathlib import Path
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import classification_report
from dataset import connect, approved, DEFAULT_DB, ROOT, SCHEMA_VERSION
from features import features, FEATURE_VERSION

def train(db, exercise, hand, output):
    rows=approved(db,exercise,hand)
    if not rows:
        raise ValueError("No reviewed, real clips for this exercise and hand")
    y=np.asarray([r["label"] for r in rows])
    groups=np.asarray([r["participant_id"] for r in rows])
    labels=set(y)
    if len(labels)<2:
        raise ValueError("At least two reviewed classes required")
    for label in labels:
        if len(set(groups[y==label]))<2:
            raise ValueError("Each class needs at least two distinct participants: "+label)
    x=np.stack([features(json.loads(r["payload"])) for r in rows])
    split=None
    for a,b in GroupShuffleSplit(n_splits=100,test_size=.25,random_state=42).split(x,y,groups):
        if set(y[a])==labels and set(y[b])==labels:
            split=(a,b); break
    if split is None:
        raise ValueError("Cannot create a participant-disjoint split containing every class; collect more data")
    a,b=split
    model=RandomForestClassifier(n_estimators=300,class_weight="balanced",random_state=42,n_jobs=-1)
    model.fit(x[a],y[a])
    report=classification_report(y[b],model.predict(x[b]),labels=sorted(labels),output_dict=True,zero_division=0)
    metadata={"schema_version":SCHEMA_VERSION,"feature_version":FEATURE_VERSION,
        "exercise":exercise,"hand":hand,"classes":list(model.classes_),
        "created_at":datetime.now(timezone.utc).isoformat(),
        "train_counts":dict(Counter(y[a])),"test_counts":dict(Counter(y[b])),
        "train_participants":len(set(groups[a])),"test_participants":len(set(groups[b])),
        "metrics":report,"training_clip_ids":[rows[i]["id"] for i in a],
        "test_clip_ids":[rows[i]["id"] for i in b]}
    output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists():
        raise FileExistsError("Choose a new model path to preserve the old model")
    joblib.dump({"model":model,"metadata":metadata},output)
    print(json.dumps(metadata,indent=2,default=lambda x:x.item()))
    return metadata

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,default=DEFAULT_DB)
    p.add_argument("--exercise",required=True)
    p.add_argument("--hand",required=True,choices=["left","right"])
    p.add_argument("--output",type=Path,default=ROOT/"models"/"baseline.joblib")
    a=p.parse_args()
    with closing(connect(a.db)) as db: train(db,a.exercise,a.hand,a.output)

if __name__=="__main__":
    main()
