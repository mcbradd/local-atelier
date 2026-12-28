"""Prepare isolated Forest subjects and run one local Pixal reconstruction at a time."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

from paths import CACHE,ROOT,observations

RECIPES={
    "courier": (20,529,42000),
    "rain-body": (90,530,50000),
    "free-hand": (224,524,50000)
}


def isolate(name,folder,files):
    key=RECIPES[name][0]
    a=np.asarray(Image.open(files[key]).convert("RGB"))
    m=dict(np.load(folder/f"{key:04}-masks.npz"))
    if name=="courier":
        area=np.logical_or.reduce([v for n,v in m.items() if not n.startswith(("east-","west-"))])
        area=cv2.morphologyEx(area.astype('u1'),cv2.MORPH_CLOSE,np.ones((3,3),'u1')).astype(bool)
        rgb=np.where(area[:,:,None],a,235);pad=12
    elif name=="rain-body":
        day=np.asarray(Image.open(files[20]).convert("RGB"))
        src=dict(np.load(folder/"0020-masks.npz"))
        rgb=np.full_like(a,235);area=np.zeros(a.shape[:2],bool)
        for n in ["near-eye","far-eye","head","near-foreleg","far-foreleg","near-hindleg","far-hindleg","pack","sweater","courier"]:
            region=m[n]&~area&~m["shelter"]&~m["berry"]
            v=a[region].astype(float);original=day[src[n]].astype(float);new=np.zeros_like(v)
            quantiles=np.linspace(0,100,22)
            for c in range(3):
                new[:,c]=np.interp(v[:,c],np.percentile(v[:,c],quantiles),np.percentile(original[:,c],quantiles))
            rgb[region]=np.uint8(new.clip(0,255));area|=region
        filled=cv2.morphologyEx(area.astype('u1'),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9))).astype(bool)
        _,nearest=distance_transform_edt(~area,return_indices=True)
        rgb[filled&~area]=rgb[nearest[0],nearest[1]][filled&~area];area=filled;pad=10
    else:
        names=["head","near-eye","far-eye","near-foreleg","far-hindleg","near-hindleg","sweater","courier"]
        area=np.logical_or.reduce([m[n] for n in names])
        area &= ~m["near-berry"]&~m["ground-berry"]
        area |= m["near-foreleg"] & (a[:,:,1]>a[:,:,0]*.73)
        gy,gx=np.mgrid[:area.shape[0],:area.shape[1]]
        area &= ~((a[:,:,0]>a[:,:,1]*1.5)&(gx>400)&(gy>315))
        area |= np.load(folder/"0220-arm.npy") & (a[:,:,1]>a[:,:,0]*.72)
        area=cv2.morphologyEx(area.astype('u1'),cv2.MORPH_CLOSE,np.ones((3,3),'u1')).astype(bool)
        rgb=np.where(area[:,:,None],a,235);pad=12
    x,y,w,h=cv2.boundingRect(area.astype('u1'))
    rgb=rgb[max(0,y-pad):y+h+pad,max(0,x-pad):x+w+pad].copy()
    if name=="free-hand":
        known=np.any(rgb!=235,axis=2)
        fill=cv2.morphologyEx(known.astype('u1'),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(19,19)))
        _,near=distance_transform_edt(~known,return_indices=True);gap=fill.astype(bool)&~known
        rgb[gap]=rgb[near[0],near[1]][gap]
    return Image.fromarray(np.uint8(rgb))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("name",choices=RECIPES)
    p.add_argument("--run",action="store_true",help="Run Pixal through the configured local Atelier service")
    p.add_argument("--atelier-python",default=os.environ.get("ATELIER_PYTHON",sys.executable))
    args=p.parse_args()
    root=CACHE/"forest-delivery";files=observations("forest-delivery")
    dest=root/"inputs";dest.mkdir(parents=True,exist_ok=True)
    png=dest/(args.name+".png")
    isolate(args.name,root,files).save(png)
    key,seed,faces=RECIPES[args.name]
    receipt={"calibration":key,"seed":seed,"faces":faces,"isolatedSha256":hashlib.sha256(png.read_bytes()).hexdigest()}
    if args.run:
        proc=subprocess.run([args.atelier_python,str(ROOT/"atelier.py"),"pixal","--input",str(png),
                             "--seed",str(seed),"--faces",str(faces),"--name","realtime-forest-"+args.name],
                            check=True,capture_output=True,text=True)
        result=json.loads(proc.stdout.strip().splitlines()[-1])
        glb=next(Path(fn) for fn in result["files"] if fn.lower().endswith(".glb"))
        shutil.copyfile(glb,dest/(args.name+".glb"))
        receipt["modelSha256"]=hashlib.sha256(glb.read_bytes()).hexdigest()
    (dest/(args.name+".json")).write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt))


if __name__=="__main__":
    main()
