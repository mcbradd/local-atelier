"""Fit rigid marked set dressing and an orthographic orbit using approved views."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares

# Mark screen coordinates in the order x-negative through x-positive.
# Forward points project to the bottom of the frontal view at frame 57.
marks = {
    10: [[131,340],[449,535],[802,386],[358,152],[514,91],[422,244],[577,181],[282,164],[610,361],[426,271],[573,210],[290,202],[444,318],[545,280],[503,326],[456,342],[300,388],[253,359],[360,335],[307,306]],
    40: [[184,282],[310,514],[767,458],[358,130],[560,104],[391,227],[586,205],[320,132],[535,382],[394,260],[581,237],[321,164],[412,308],[548,291],[477,330],[428,338],[270,350],[251,321],[350,306],[321,281]],
    57: [[222,263],[230,485],[711,491],[371,116],[579,120],[370,223],[581,226],[357,117],[474,387],[378,250],[573,253],[355,151],[400,309],[535,311],[457,332],[411,332],[269,330],[269,296],[348,297],[345,264]],
    79: [[349,221],[130,417],[547,538],[408,98],[589,156],[357,198],[528,252],[462,99],[346,380],[361,226],[524,281],[None,None],[377,292],[500,328],[411,330],[382,319],[298,293],[None,None],[None,None],[338,254]],
    80: [[123,360],[481,542],[809,376],[361,158],[510,85],[429,250],[579,181],[279,171],[631,356],[436,279],[575,210],[287,207],[448,322],[548,280],[514,326],[468,344],[310,397],[255,376],[361,341],[308,317]],
    159:[[78,364],[489,567],[867,376],[348,123],[524,42],[430,223],[601,150],[254,145],[661,351],[436,264],[598,188],[263,181],[452,317],[566,271],[526,321],[473,342],[290,406],[228,379],[354,344],[286,307]],
}
names = ['backLeft','nearLeft','nearRight','ridgeL','ridgeR','eaveL','eaveR','backEaveL','bow','lampL','lampR','backLamp','counterL','counterR','stool','cup','dockFront','dockBack','dockFrontIn','dockBackIn']
names_ix = {s:i for i,s in enumerate(names)}
# First three corners establish scale and ground plane.
ground = np.array([[-2.4,0,-2.4],[-2.4,0,2.4],[2.4,0,2.4]])
def project(world,cam):
    az,el,sc,u,v = cam
    x,y,z = world.T
    a,b=np.cos(az),np.sin(az)
    c,d=np.cos(el),np.sin(el)
    return np.stack((u+sc*(a*x+b*z),v+sc*(d*(-b*x+a*z)-c*y)),axis=1)
def jsonable(a):return np.round(a,5).tolist()
def solve(folder):
    keys=list(marks)
    raw=np.array([marks[k] for k in keys],float)
    cams=np.array([[.74,.52,100,466,363],[.26,.52,100,466,380],[0,.52,100,466,374],[-.5,.50,100,445,371],[.81,.5,103,466,375],[.81,.5,118,470,375]])
    points=np.array([[0.,1.,0.] for _ in names])
    def params(x):
        return np.vstack([ground,x[:(len(names)-3)*3].reshape(-1,3)]), x[(len(names)-3)*3:].reshape(-1,5)
    def cost(x):
        w,c=params(x)
        obs=np.array([project(w,cam) for cam in c])-raw
        # Corner shape departs from exact square after the mid-shot.
        obs[2,:3]*=.45
        obs[3,:3]*=.20
        constraints=[]
        for a,b,axis in [('ridgeL','ridgeR',[1,2]),('eaveL','eaveR',[1,2]),('counterL','counterR',[1,2]),('lampL','lampR',[1,2]),('dockFront','dockBack',[0,1]),('dockFrontIn','dockBackIn',[0,1])]:
            constraints.extend(90*(w[names_ix[a],axis]-w[names_ix[b],axis]))
        return np.r_[obs[np.isfinite(obs)],constraints]
    x=least_squares(cost,np.r_[points[3:].ravel(),cams.ravel()],loss='soft_l1',f_scale=3,max_nfev=300)
    world,cams=params(x.x)
    # Independently propagate each keyed annotation within its shot. Anchored tracks
    # retain true local irregularities in the push and the initial stationary hold.
    allowed=set(json.loads((folder/'indices.json').read_text()))
    def gray(f):
        return cv2.imread(str(folder/f'{f:04}.png'),cv2.IMREAD_GRAYSCALE)
    all_cams={}
    for shot in range(2):
        frames=sorted(f for f in allowed if shot*80<=f<(shot+1)*80 and f>=4)
        tracked={f:[] for f in frames}
        for idx,ref in enumerate(keys):
            if ref//80!=shot:continue
            for direction in [-1,1]:
                last=gray(ref)
                good=np.all(np.isfinite(raw[idx]),axis=1)
                pix=np.float32(raw[idx].copy())
                pix[~good]=0
                for f in sorted([f for f in frames if direction*(f-ref)>=0],reverse=direction==-1):
                    img=gray(f)
                    if f!=ref:
                        p,ok,_=cv2.calcOpticalFlowPyrLK(last,img,pix,None,winSize=(27,27),maxLevel=4)
                        back,ok2,_=cv2.calcOpticalFlowPyrLK(img,last,p,None,winSize=(27,27),maxLevel=4)
                        good &= ok.ravel().astype(bool)&ok2.ravel().astype(bool)&(np.linalg.norm(back-pix,axis=1)<1.7)
                        pix=p;last=img
                    tracked[f].append((np.exp(-abs(f-ref)/7),pix.copy(),good.copy()))
        for f,tracks in tracked.items():
            near=keys.index(min((k for k in keys if k//80==shot),key=lambda k:abs(k-f)))
            def cost_f(cam):
                diff=project(world,cam)
                return np.concatenate([np.sqrt(w)*(diff[g]-p[g]).ravel() for w,p,g in tracks]+[.5*(cam-cams[near])])
            all_cams[f]=least_squares(cost_f,cams[near],loss='soft_l1',f_scale=3).x
    full=[]
    for f in range(160):
        candidates=[k for k in all_cams if k//80==f//80]
        full.append([np.interp(f,candidates,[all_cams[k][j] for k in candidates]) for j in range(5)])
    return {'landmarks':{k:jsonable(v) for k,v in zip(names,world)},'camera':jsonable(np.array(full))}
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('calibration',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    args.out.write_text(json.dumps(solve(args.calibration),separators=(',',':'))+'\n')
