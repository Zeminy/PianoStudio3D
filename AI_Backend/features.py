"""Versioned, fixed-length features for calibrated 3D hand-motion clips."""
import numpy as np
from dataset import validate

FEATURE_VERSION = 1
CHAINS = ((1,2,3,4),(5,6,7,8),(9,10,11,12),(13,14,15,16),(17,18,19,20))
TRIPLES = [(a,b,c) for chain in CHAINS for a,b,c in zip(chain,chain[1:],chain[2:])]
TRIPLES += [(0,i,i+1) for i in (5,9,13,17)] # approximate MCP angle

def features(clip):
    validate(clip)
    frames=clip["frames"]
    p=np.asarray([f["landmarks"] for f in frames],dtype=float)
    t=np.asarray([f["t_ms"] for f in frames],dtype=float)/1000
    scale=np.median(np.linalg.norm(p[:,9]-p[:,0],axis=1))
    q=(p-p[:,0:1])/scale # retain keyboard axes and directional geometry
    angles=[]
    for a,b,c in TRIPLES:
        u=p[:,a]-p[:,b]; v=p[:,c]-p[:,b]
        denom=np.linalg.norm(u,axis=1)*np.linalg.norm(v,axis=1)
        if np.any(denom<1e-9):
            raise ValueError("Degenerate finger segment")
        angles.append(np.arccos(np.clip(np.sum(u*v,axis=1)/denom,-1,1)))
    ang=np.asarray(angles).T
    heights=p[:,[0,4,8,12,16,20],1]/scale
    x=np.concatenate([q.reshape(len(t),-1),ang,heights],axis=1)
    vel=np.diff(x,axis=0)/np.diff(t)[:,None]
    result=np.concatenate([x.mean(0),x.std(0),x.min(0),x.max(0),
                          np.abs(vel).mean(0),np.abs(vel).max(0)])
    if not np.isfinite(result).all():
        raise ValueError("Non-finite feature vector")
    return result
