"""Offline prediction with an abstention threshold (not calibrated confidence)."""
import argparse
import json
from pathlib import Path
import joblib
from dataset import SCHEMA_VERSION, validate
from features import features, FEATURE_VERSION

def predict(bundle,clip,threshold=.75):
    if not 0<=threshold<=1:
        raise ValueError("Threshold must be between zero and one")
    validate(clip)
    m=bundle["metadata"]
    if m["schema_version"]!=SCHEMA_VERSION or m["feature_version"]!=FEATURE_VERSION:
        raise ValueError("Incompatible model version")
    if clip["exercise"]!=m["exercise"] or clip["hand"]!=m["hand"]:
        raise ValueError("Model is not trained for this exercise and hand")
    model=bundle["model"]
    scores=model.predict_proba(features(clip).reshape(1,-1))[0]
    i=int(scores.argmax())
    return {"label":str(model.classes_[i]) if scores[i]>=threshold else "uncertain",
            "score":float(scores[i]),"scores":dict(zip(map(str,model.classes_),map(float,scores))),
            "review_required":True}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("model",type=Path);p.add_argument("clip",type=Path)
    p.add_argument("--threshold",type=float,default=.75)
    a=p.parse_args()
    # joblib files can execute code; load only models you trained or trust.
    print(json.dumps(predict(joblib.load(a.model),json.loads(a.clip.read_text(encoding="utf-8")),a.threshold),indent=2))
