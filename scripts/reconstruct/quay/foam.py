"""Measure sparse whitewater centerlines on the calibrated physical water plane."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from skimage.morphology import skeletonize

FRAMES=[[5,9,13,17,21,25,29,33,37,40,57,61,65,69,73,77,79],
        [80,84,93,97,101,105,109,113,117,119,128,132,136,140,144,148,152,156,159]]
SCALE=84
SIZE=420
def measure(frame,cam,ref,masks):
    side=SIZE
    ii,jj=np.meshgrid(np.arange(side),np.arange(side))
    x=(ii-side/2)/SCALE;z=(jj-side/2)/SCALE
    a,e,s,u,v=cam
    px=(u+s*(np.cos(a)*x+np.sin(a)*z)).astype('float32')
    py=(v+s*(np.sin(e)*(-np.sin(a)*x+np.cos(a)*z)-np.cos(e)*.02)).astype('float32')
    img=cv2.imread(str(ref/f'{frame:04}.png'))
    b,g,r=cv2.remap(img,px,py,cv2.INTER_LINEAR).astype(float).transpose(2,0,1)
    ids=cv2.imread(str(masks/f'{frame}-0-ids.png'))
    blue=np.max(abs(ids.astype(float)-[130,93,23]),axis=2)<4
    blue=cv2.dilate(blue.astype(np.uint8),np.ones((5,5),np.uint8))
    floor=cv2.remap(blue,px,py,cv2.INTER_NEAREST).astype(bool)&(abs(x)<2.403)&(abs(z)<2.403)
    if frame<80: mask=(r>155)&(g>201)&(b>191)&(r<g+3)&(g-r<90)
    else:mask=(r>85)&(g>103)&(b>119)&(b>r*1.03)&(g<r*1.71)&(g>r*.95)
    mask=(mask&floor).astype(np.uint8)
    dist=cv2.distanceTransform(mask,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
    labels,cc,stats,_=cv2.connectedComponentsWithStats(mask)
    result=[]
    for n in range(1,labels):
        if stats[n,cv2.CC_STAT_AREA]<14:continue
        ox,oy,w,h=stats[n,:4]
        if max(w,h)<12:continue
        view=cc[oy:oy+h,ox:ox+w]==n
        center=skeletonize(view)
        yy,xx=np.nonzero(center)
        if len(xx)<5:continue
        ix=np.full(center.shape,-1,int);ix[yy,xx]=np.arange(len(xx))
        ss=[];tt=[];dd=[]
        for dy,dx in [(0,1),(1,1),(1,0),(1,-1)]:
            ny=yy+dy;nx=xx+dx
            ok=(ny>=0)&(nx>=0)&(ny<h)&(nx<w)
            ends=ix[ny[ok],nx[ok]];begins=np.where(ok)[0]
            valid=ends!=-1
            ss+=begins[valid].tolist();tt+=ends[valid].tolist()
            dd.extend([float(np.hypot(dy,dx))]*int(valid.sum()))
        graph=coo_matrix((dd,(ss,tt)),shape=(len(xx),len(xx))).tocsr()
        def far(d):return np.argmax(np.where(np.isfinite(d),d,-1))
        start=far(dijkstra(graph,directed=False,indices=0))
        costs,pre=dijkstra(graph,directed=False,indices=start,return_predecessors=True)
        end=far(costs);length=costs[end]
        if length<14:continue
        seq=[end]
        while seq[-1]!=start:
            seq.append(int(pre[seq[-1]]))
        k=np.array(seq[::-1]);coords=costs[k]
        target=np.linspace(0,length,18)
        path=np.stack([(np.interp(target,coords,xx[k]+ox)-side/2)/SCALE,
                 (np.interp(target,coords,yy[k]+oy)-side/2)/SCALE,
                 np.interp(target,coords,dist[yy[k]+oy,xx[k]+ox])/SCALE],axis=1)
        path[:,2]=np.clip(path[:,2],.006,.14)
        path[0,2]*=.35;path[-1,2]*=.35
        result.append(path)
    return sorted(result,key=lambda p:-np.sum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1)))[:22]
def fit(ref,masks,stage):
    allowed=set(json.loads((ref/'indices.json').read_text()))
    cam=json.loads(stage.read_text())['camera']
    out=[]
    for shot,keys in enumerate(FRAMES):
        frames=[];previous={};next_id=0
        for f in keys:
            if f not in allowed:raise ValueError(f'{f} outside calibration set')
            curves=measure(f,cam[f],ref,masks)
            distances=np.zeros((len(previous),len(curves)))
            flip=distances.astype(bool)
            items=list(previous.items())
            for a,(_,old) in enumerate(items):
                for b,path in enumerate(curves):
                    direct=np.linalg.norm(old[:,:2]-path[:,:2],axis=1).mean()
                    reverse=np.linalg.norm(old[:,:2]-path[::-1,:2],axis=1).mean()
                    distances[a,b]=min(direct,reverse)
                    flip[a,b]=reverse<direct
            current={};used=set()
            if distances.size:
                for a,b in zip(*linear_sum_assignment(distances)):
                    if distances[a,b]>.59:continue
                    current[items[a][0]]=curves[b][::-1] if flip[a,b] else curves[b]
                    used.add(b)
            for b,path in enumerate(curves):
                if b not in used:
                    current[next_id]=path;next_id+=1
            frames.append([f,{k:np.round(v,4).tolist() for k,v in current.items()}])
            previous=current
        out.append(frames)
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for flag in ['reference','masks','stage','output']:p.add_argument(flag,type=Path)
    a=p.parse_args()
    a.output.write_text(json.dumps(fit(a.reference,a.masks,a.stage),separators=(',',':'))+'\n')
