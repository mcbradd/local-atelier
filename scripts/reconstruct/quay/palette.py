"""Estimate a single static per-channel material response for each shot and part.

Spatial detail never enters the runtime palette. Per-part eroded image masks
supply robust display-code quantiles pooled across approved orbit angles.
"""
import argparse
import json
import re
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
FRAMES=[[10,40,57,79],[80,100,130,159],[169,185,200,220]]
def load(p):
    return np.array(Image.open(p).convert('RGB'))
def fit(reference,capture):
    ids=dict(re.findall(r"'([\w-]+)':0x(\w+)",(ROOT/'src/realtime/scenes/last-orders.js').read_text()))
    allowed=set(json.loads((reference/'indices.json').read_text()))
    palette=[]
    for frames in FRAMES:
        data={}
        for f in frames:
            if f not in allowed:raise ValueError(f'Frame {f} is outside calibration')
            src=load(reference/f'{f:04}.png')
            dst=load(capture/f'{f}-0.png')
            groups=load(capture/f'{f}-0-ids.png').astype(float)
            for name,value in ids.items():
                if name in {'water','rain','steam','fish'}: continue
                v=np.frombuffer(bytes.fromhex(value),dtype=np.uint8)
                mask=np.max(np.abs(groups-v),axis=2)<2
                mask=cv2.erode(mask.astype('uint8'),np.ones((5,5),np.uint8)).astype(bool)
                if mask.sum()<50:continue
                data.setdefault(name,[[],[]])
                data[name][0].append(dst[mask][::3])
                data[name][1].append(src[mask][::3])
        values={}
        for name,(rgb,ref) in data.items():
            current,target=[np.quantile(np.vstack(v)/255,[.15,.5,.85],axis=0) for v in (rgb,ref)]
            slope=np.clip((target[2]-target[0]+.16)/(current[2]-current[0]+.16),.75,1.65)
            scale=.87 if name not in {'lantern','window'} else .45
            slope=1+scale*(slope-1)
            offset=np.clip((target[1]-current[1])*scale+current[1]*(1-slope),-.49,.30)
            values[name]=[slope.round(5).tolist(),offset.round(5).tolist()]
        palette.append(values)
    return palette
if __name__=='__main__':
    args=argparse.ArgumentParser()
    for flag in ('reference','capture','output'):args.add_argument(flag,type=Path)
    a=args.parse_args();a.output.write_text(json.dumps(fit(a.reference,a.capture),separators=(',',':'))+'\n')
