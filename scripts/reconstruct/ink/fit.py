"""Fit the tree branch network and animation landmarks from released calibration views.

Only indices.json in the supplied calibration directory may select an input image.
The output contains tree centerlines/radii and measured joint tracks in native pixels.
"""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import convolve
from scipy.optimize import linear_sum_assignment
from skimage.morphology import skeletonize


def paths(mask):
    radius = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 5)
    skeleton = skeletonize(mask)
    degree = convolve(skeleton.astype('i2'), np.ones((3, 3)), mode='constant') - skeleton
    nodes = set(zip(*np.where(skeleton & (degree != 2))))
    pixels = set(zip(*np.where(skeleton)))
    visited = set()
    result = []
    for start in sorted(nodes):
        for dy, dx in ((-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)):
            p = start[0]+dy, start[1]+dx
            if p not in pixels or (start, p) in visited:
                continue
            points = [start]
            last = start
            while True:
                visited.add((last,p))
                visited.add((p,last))
                points.append(p)
                if p in nodes:
                    break
                choices = [(p[0]+a,p[1]+b) for a in (-1,0,1) for b in (-1,0,1)
                           if (a or b) and (p[0]+a,p[1]+b) in pixels and (p[0]+a,p[1]+b)!=last]
                if not choices:
                    break
                last,p = p, choices[0]
            if len(points)<2:
                continue
            dense = np.array([[x,y] for y,x in points],np.float32)
            selected=[]
            for start_index in range(0,len(dense)-1,7):
                piece = dense[start_index:start_index+8]
                line = cv2.approxPolyDP(piece,.63,False).reshape(-1,2)
                selected.extend(line[:-1])
            selected.append(dense[-1])
            if len(selected)<2:
                continue
            result.append([[int(x),int(y),round(float(radius[int(y),int(x)]),1)] for x,y in selected])
    return result


def landscape(img):
    grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    yy,xx = np.indices(grey.shape)
    cutoff = np.interp(xx, [0,70,140,220,300,340,365,389,420,465,470,510,515],
                       [221,211,219,231,225,236,223,203,193,181,123,118,0])
    inside = (xx>26)&(yy>26)&(yy<cutoff)&(xx<518)
    branch_paths=paths((grey<46)&inside)
    # The cut paper cuts out the blades of the shoreline sedges. Trace their
    # individual medial axes/thickness, leaving the earth and water separate.
    ceiling=np.interp(xx,[0,32,59,93,140,175,205,250,275,314,343,375,850,878,905,940],
                      [310,308,310,316,322,341,324,348,347,362,370,391,332,317,306,320])
    floor=np.interp(xx,[0,80,128,230,295,375,850,942],[389,392,393,398,396,397,348,356])
    within=((xx>24)&(xx<375)|(xx>849)&(xx<942))&(yy>=ceiling)&(yy<floor)
    sedges=paths((grey>53)&(grey<203)&within)
    # Infer the bank silhouette along the base-connected treeline. Search
    # below the mountain and above the bank, avoiding overhanging near boughs.
    x=np.arange(960)
    window=np.interp(x,[0,88,160,243,323,347,376,420,467,520,571,614,647,680,711,747,782,821,860,907,942],
        [147,160,176,187,218,223,244,253,272,281,293,315,316,285,272,261,231,245,203,198,211])
    roof=[]
    for x in range(350,942):
        g=grey[:,x]<50
        y0=int(window[x])
        filled=np.flatnonzero(g[y0:355])+y0
        if len(filled):
            holes=np.flatnonzero(np.diff(filled)>7)
            tip=int(filled[holes[-1]+1] if len(holes) else filled[0])
            roof.append([x,tip])
    return branch_paths,sedges,roof


def flock(img, frame, previous):
    grey = cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
    # Exclude stationary pine needles, red sun and the mountain ridge.
    fade = min(1,(240-frame)/14)
    yy,xx = np.indices(grey.shape)
    mask = (img[:,:,2]<112*fade)&(grey<87*fade)&(xx>475)&(xx<925)&(yy>39)&(yy<158)
    n,labels,stats,cent=cv2.connectedComponentsWithStats(np.uint8(mask),8)
    birds=[]
    for i in range(1,n):
        x,y,w,h,area=stats[i]
        if 8<w<115 and 2<h<70 and area>18 and not (x<513 and y<82) and not (x>775 and y+h>=150):
            birds.append([float(cent[i,0]),float(cent[i,1]),int(w),int(h),int(area),int(x),int(y)])
    if previous is None:
        chosen=sorted(birds,key=lambda item: item[4],reverse=True)[:4]
        return sorted(chosen,key=lambda item:item[0])
    if not birds:
        return [list(b) for b in previous]
    cost=np.linalg.norm(np.array(previous)[:,None,:2]-np.array(birds)[None,:,:2],axis=2)
    ri,ci=linear_sum_assignment(cost)
    current=[list(b) for b in previous]
    for r,c in zip(ri,ci):
        if cost[r,c]<125:
            current[r]=birds[c]
    return current


def wave_groups(image,shot):
    grey=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
    yy,xx=np.indices(grey.shape)
    # Exclude every object, its lower reflection and the moving foot rings.
    # Only isolated ribbons on the lake supply wave cross-sections.
    scale=.96235 if shot==0 else 1
    tx,ty=(15.16,11.07) if shot==0 else (0,0)
    x=(xx-tx)/scale;y=(yy-ty)/scale
    nearbank=np.interp(x,[23,125,245,345,375,405,565,630,925],[405,400,399,398,394,369,364,358,359])
    domain=(y>nearbank+1)&(y<519)&(x>28)&(x<940)
    domain &= ~((x<238)&(y>491)) & ~((x<166)&(y>405))
    domain &= ~((x>583)&(x<764)&(y>413)&(y<503))
    if shot<2:
        domain &= ~((x>(305 if shot==0 else 170))&(x<(557 if shot==0 else 554))&(y>437)&(y<510))
        domain &= ~((x>370)&(x<457)&(y<475)&(y>355))
    waves=[]
    for value,field in [(0,grey<95),(1,grey>111)]:
        n,labels,stats,cent=cv2.connectedComponentsWithStats(np.uint8(field&domain),8)
        for i in range(1,n):
            left,top,w,h,area=stats[i]
            if w<5 or h>11 or h<1 or w/h<2.8 or area<7 or w>315:
                continue
            shape=labels[top:top+h,left:left+w]==i
            samples=[]
            for u in np.linspace(0,w-1,min(7,w)):
                column=np.flatnonzero(shape[:,round(u)])
                if not len(column):
                    continue
                samples.append([round(float(left+u),1),round(float(top+column.mean()),1),round(float(np.ptp(column)/2+.46),1)])
            if len(samples)>2:
                waves.append({'tone':value,'cross':samples})
    return waves


def movement(calibration,indices,seed,shot):
    base=cv2.imread(str(calibration/f'{seed:04d}.png'))
    waves=wave_groups(base,shot)
    grey=cv2.cvtColor(base,cv2.COLOR_BGR2GRAY)
    pts=np.array([[w['cross'][1][:2],w['cross'][-2][:2]] for w in waves],np.float32).reshape(-1,1,2)
    selected=[f for f in indices if f//80==shot and 4<=f<=229 and (f%4==0 or f==seed)]
    for w in waves:
        w['motion']=[]
    for frame in selected:
        im=cv2.imread(str(calibration/f'{frame:04d}.png'),cv2.IMREAD_GRAYSCALE)
        found,_,_=cv2.calcOpticalFlowPyrLK(grey,im,pts,None,winSize=(17,11),maxLevel=2)
        back,_,_=cv2.calcOpticalFlowPyrLK(im,grey,found,None,winSize=(17,11),maxLevel=2)
        delta=(found-pts).reshape(-1,2,2)
        error=np.linalg.norm(back-pts,axis=2).reshape(-1,2)
        for i,w in enumerate(waves):
            reliable=(error[i]<.85)&(np.abs(delta[i,:,0])<12)&(np.abs(delta[i,:,1])<3)
            if np.any(reliable):
                center=delta[i][reliable].mean(0)
                w['motion'].append([frame,round(float(center[0]),1),round(float(center[1]),1)])
    for w in waves:
        keys=w['motion']
        if not keys or max(abs(x)+abs(y) for _,x,y in keys)<.55:
            w['motion']=[]
        elif len(keys)>2:
            current=[keys[0]]
            for i in range(1,len(keys)-1):
                if np.linalg.norm(np.subtract(current[-1][1:],keys[i][1:]))>.65:current.append(keys[i])
            w['motion']=current+[keys[-1]]
    return waves


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('calibration',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    indices=json.loads((args.calibration/'indices.json').read_text())
    tracks={}
    previous=None
    for f in indices:
        img=cv2.imread(str(args.calibration / f'{f:04d}.png'))
        if f==160:
            branches,sedges,roof=landscape(img)
        if 3<=f<80:
            h,s,v=cv2.split(cv2.cvtColor(img,cv2.COLOR_BGR2HSV))
            y,x=np.indices(h.shape)
            eye=(h>=8)&(h<34)&(s>71)&(v>94*min(1,f/5))&(x>490)&(x<618)&(y>79)&(y<316)
            n,_,stats,cent=cv2.connectedComponentsWithStats(eye.astype('u1'),8)
            candidates=[i for i in range(1,n) if 2<=stats[i,4]<=120 and stats[i,2]<16 and stats[i,3]<17]
            if candidates:
                winner=max(candidates,key=lambda i:stats[i,4])
                tracks[f]=[round(v,1) for v in cent[winner]]
        elif f>=160:
            previous=flock(img,f,previous)
            tracks[f]=[[round(v,1) for v in b] for b in previous]
    waves=[movement(args.calibration,indices,seed,i) for i,seed in enumerate((10,80,160))]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps({'branches':branches,'sedges':sedges,'waves':waves,'roof':roof,'tracks':tracks},separators=(',',':'))+'\n')


if __name__=='__main__':
    main()
