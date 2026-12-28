"""Propagate independent calibration marks on each reference shot. Nominal source
tracks need semantic inspection after changes of shape or occlusion. Never fit a
candidate or use candidate IDs to define the source marks."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from compare import FILMS, decoded, pixel_point, read, require, sha


def advances(a, b, positions, alive):
    positions = positions.astype(np.float32).reshape(-1, 1, 2)
    target, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, positions, None, winSize=(19,19), maxLevel=3)
    origin, reverse_ok, _ = cv2.calcOpticalFlowPyrLK(b, a, target, None, winSize=(19,19), maxLevel=3)
    target, origin = target[:,0,:], origin[:,0,:]
    h,w = b.shape
    ok = (ok[:,0] > 0) & (reverse_ok[:,0] > 0)
    ok &= (target[:,0] >= 2) & (target[:,0] < w-2) & (target[:,1] >= 2) & (target[:,1] < h-2)
    uncertainty = np.linalg.norm(origin - positions[:,0,:],axis=1)
    ok &= uncertainty < .75
    return target, ok & alive, uncertainty


def trace(images, key, labels):
    point_specs = []
    seeds = []
    for cat, observations in labels["groups"].items():
        if cat == "lighting":
            continue
        for region in observations:
            point_specs.append((cat,region["name"]))
            for pt in region["ends"]:
                seeds.append(pixel_point(pt,images[key]))
    seeds = np.array(seeds,dtype=np.float32)
    frames = {key:(seeds,np.ones(len(seeds),bool),np.zeros(len(seeds)))}
    for order in (range(key+1,len(images)),range(key-1,-1,-1)):
        prev = key
        for i in order:
            targets, valid, error = advances(images[prev],images[i],frames[prev][0],frames[prev][1])
            frames[i] = (targets,valid,error)
            prev = i
    result={}
    for i,(targets,alive,error) in frames.items():
        observations=[]
        for j,(category,name) in enumerate(point_specs):
            coords=targets[2*j:2*j+2].round(2)
            visible=bool(alive[2*j:2*j+2].all())
            observations.append(dict(category=category,name=name,ends=coords.tolist() if visible else None,
                  uncertaintyPx=round(float(error[2*j:2*j+2].max()),3) if visible else None))
        result[i] = observations
    return result


def build(slug, private):
    width,height,count,fps=FILMS[slug]
    record=read(private/"freeze.json")[slug]
    labels=read(private/"key-labels.json")[slug]
    decoded_frames=iter(decoded(Path(record["file"]),width,height,count))
    out={}
    for a,b in record["shots"]:
        images=[cv2.cvtColor(next(decoded_frames),cv2.COLOR_RGB2GRAY) for _ in range(b-a)]
        key,= [int(n) for n in labels if a<=int(n)<b]
        tracks=trace(images,key-a,labels[str(key)])
        out.update({a+n:rows for n,rows in tracks.items()})
    require(next(decoded_frames,None) is None,"Unexpected source frame count")
    return {"sourceSha256":record["sha256"],"labelSha256":sha(private/"key-labels.json"),"frames":out}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private",type=Path)
    opts=parser.parse_args()
    cv2.setNumThreads(2)
    for film in FILMS:
        out=opts.private/(film+"-tracks.json")
        with out.open("x",encoding="utf8") as stream:json.dump(build(film,opts.private),stream,allow_nan=False)
        print(film,sha(out))
