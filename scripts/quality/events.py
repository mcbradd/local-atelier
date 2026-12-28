"""Freeze one native, time-dependent image measurement per shot before evaluating candidates.

A rise/fall is delimited by its 20% and 80% crossings on predeclared source windows.
These thresholds define reproducible visible transitions. Separate semantic review must
establish contact, occlusion, and the identity of the subject that generated the signal.
"""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from compare import FILMS, chroma_mask, decoded, feature_shape, read, rectangle, require, sha


def crossing(values, level, rising):
    for i, (left, right) in enumerate(zip(values, values[1:])):
        if not np.isfinite(left) or not np.isfinite(right) or left==right:
            continue
        if (left <= level <= right) if rising else (left >= level >= right):
            return i + (level-left)/(right-left)
    return None


def smooth(values):
    return np.array([np.median(values[max(0,i-1):i+2]) for i in range(len(values))])


def reference_interval(values):
    # Find the largest coherent change in the private reference, before seeing the renderer.
    # Normalized thresholds are fixed against these reference values for both extractions.
    values=smooth(np.array(values,dtype=float))
    start,end=np.argmin(values),np.argmax(values)
    start,end=sorted((int(start),int(end)))
    require(end>start,"Time signal has no measurable variation")
    first,last=values[start],values[end]
    lo,hi=first+.2*(last-first),first+.8*(last-first)
    rising=last>first
    t0=crossing(values[start:end+1],lo,rising)
    t1=crossing(values[start:end+1],hi,rising)
    require(t0 is not None and t1 is not None and t1>t0,"Unresolved event")
    return dict(left=start,right=end,low=float(lo),high=float(hi),rising=bool(rising),
                times=[float(t0+start),float(t1+start)],durationFrames=float(t1-t0))


def candidate_times(values, event):
    vals=smooth(np.asarray(values,float))
    l,r=event["left"],event["right"]
    out=[crossing(vals[l:r+1],event[key],event["rising"]) for key in ("low","high")]
    return [v+l if v is not None else None for v in out]


def project(frame,spec,field):
    name,category,box,low,high=spec
    part=frame[rectangle(box,frame.shape)]
    mask=chroma_mask(cv2.cvtColor(part,cv2.COLOR_RGB2HSV),low,high)
    if field=="area":
        return int(mask.sum())
    shape=feature_shape(mask)
    if shape is None:
        return float("nan")
    if field=="width":
        return float(shape[1]-shape[0])
    return float(shape[{"centerX":4,"centerY":5}[field]])


def freeze(private):
    # Per shot, phenotype, units, and measurable temporal differential selected on calibration.
    plan={"forest-delivery":[(0,"centerY"),(0,"area"),(0,"centerX")],
          "last-orders":[(1,"area"),(1,"centerY"),(0,"area")],
          "contour":[(0,"width"),(0,"area"),(0,"area")],
          "still-water":[(1,"centerX"),(1,"area"),(0,"area")],
          "salt-circuit":[(0,"centerX"),(0,"area"),(0,"width"),(1,"area"),(1,"area"),(0,"area")]}
    films=read(private/"freeze.json")
    color=read(private/"color-labels.json")
    result={}
    for slug,(width,height,count,fps) in FILMS.items():
        rec=films[slug]
        images=iter(decoded(Path(rec["file"]),width,height,count))
        items=[]
        for j,(start,stop) in enumerate(rec["shots"]):
            spec_index,field=plan[slug][j]
            spec=color[slug][j][spec_index]
            # Exclude authored fades from event extrema. Grade fades with registered image.
            lower=max(start,6)
            upper=min(stop, (421 if slug=="salt-circuit" else 226))
            values=[]
            for n in range(start,stop):
                frame=next(images)
                if lower<=n<upper: values.append(project(frame,spec,field))
            # A missing center is not a center at zero. Use the longest visible run.
            runs=[]
            first=None
            for k,v in enumerate([*values,float("nan")]):
                if np.isfinite(v):
                    if first is None:first=k
                elif first is not None:
                    runs.append((first,k));first=None
            first,last=max(runs,key=lambda pair:pair[1]-pair[0])
            values=values[first:last]
            upper=lower+last
            lower+=first
            event=reference_interval(values)
            event.update(name=spec[0],field=field,spec=spec_index,start=lower,stop=upper,
                         category=spec[1],uncertaintyFrames=1,
                         status="subframe ambiguity" if event["durationFrames"]*.05<=1 else "source threshold timing")
            items.append(event)
        require(next(images,None) is None,"Unexpected source endpoint")
        result[slug]=items
    path=private/"events.json"
    with path.open("x",encoding="utf8") as out:json.dump(result,out,indent=2,allow_nan=False)
    print(sha(path))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private",type=Path)
    freeze(parser.parse_args().private)
