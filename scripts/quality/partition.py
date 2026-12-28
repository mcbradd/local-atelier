"""Audit the private source-frame partition and regenerate approved calibration PNGs only."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from compare import FILMS, decoded, read, require, sha


def partition(record):
    count=record["frames"]
    ancestry=record["ancestry"]
    require(len(ancestry)==count and all(ancestry),"Incomplete source ancestry")
    exposures=set(record["exposed"])
    by_fold=[set(),set()]
    shots=record["shots"]
    require(shots[0][0]==0 and shots[-1][1]==count and all(a[1]==b[0] for a,b in zip(shots,shots[1:])),
            "Invalid edit boundaries")
    for a,b in shots:
        pair=record["reserve"][str(a)]
        require(len(pair)==2,"Expected primary and spare holdouts")
        for fold,block in enumerate(pair):
            require(block and block==list(range(block[0],block[-1]+1)) and a<=block[0]<=block[-1]<b,
                    "Reserve crosses an edit or is not a block")
            by_fold[fold].update(block)
    family=lambda ids:{ancestry[i] for i in ids}
    first,spare=by_fold
    sealed=first|spare
    require(not family(first)&family(spare),"Duplicate family across holdouts")
    require(not family(sealed)&family(exposures),"Pre-exposed reserve family")
    require({i for i in range(count) if ancestry[i] in family(sealed)}==sealed,"Unsealed ancestor repetition")
    guard=family(k for i in sealed for k in range(max(0,i-2),min(count,i+3)))
    dense={i for i in range(count) if ancestry[i] not in guard}
    sparse=set(record["calibration"])
    require(len(sparse)==len(record["calibration"]) and sparse and not family(sparse)&family(sealed),"Sparse calibration leakage")
    return dense,sparse


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("private",type=Path)
    p.add_argument("--mode",choices=("sparse","dense"),default="sparse")
    p.add_argument("--check",type=Path,help="Check every existing calibration PNG against the native reference")
    p.add_argument("--export",type=Path,help="Fresh destination for approved images")
    args=p.parse_args()
    require(not (args.export and args.check),"Choose one operation")
    if args.export:args.export.mkdir(parents=True,exist_ok=False)
    lock=read(args.private/"freeze.json")
    require(set(lock)==set(FILMS),"Incomplete freeze")
    for film,(w,h,n,fps) in FILMS.items():
        item=lock[film]
        require(sha(Path(item["file"]))==item["sha256"],"Source digest differs")
        dense,sparse=partition(item)
        indices=dense if args.mode=="dense" else sparse
        if args.check or args.export:
            target=(args.check or args.export)/film
            if args.export:
                target.mkdir()
                (target/"indices.json").write_text(json.dumps(sorted(indices))+"\n")
            else:
                require(read(target/"indices.json")==sorted(indices),"Index list differs")
                require({p.name for p in target.glob("*.png")}=={f"{i:04d}.png" for i in indices},"Unexpected or missing PNG")
            for i,frame in enumerate(decoded(Path(item["file"]),w,h,n)):
                if i not in indices:continue
                path=target/f"{i:04d}.png"
                if args.export:Image.fromarray(frame).save(path,compress_level=2)
                else:
                    with Image.open(path) as im:
                        require(im.mode=="RGB" and np.array_equal(np.asarray(im),frame),"Pixels differ "+str(path))
        print(film,len(indices),"approved images")
