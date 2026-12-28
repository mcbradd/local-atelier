"""Recover the rigid camera path from approved features on the rocker, sills and hubs."""
import json
from pathlib import Path
import numpy as np
import cv2
from scipy.optimize import least_squares

PUBLIC=Path('portfolio/realtime/data/salt-circuit/rally')
SPARSE=Path('.local/realtime/calibration/salt-circuit')
TRACK=Path('G:/Atelier/runs/realtime-films/tracking/salt-circuit')
ASSEMBLY=Path('src/realtime/scenes/salt/rally')
WORK=Path('G:/Atelier/runs/realtime-films/rally')
cv2.setNumThreads(3)

def camera(p):
    theta,D,side,H,tilt,f=p[:6]
    right=np.array([np.cos(theta),0,np.sin(theta)])
    along=np.array([np.sin(theta),0,-np.cos(theta)])
    up=np.array([0,1.,0])
    center=-along*D+right*side+up*H
    basis=np.stack([right,up*np.cos(tilt)+along*np.sin(tilt),along*np.cos(tilt)-up*np.sin(tilt)])
    return center,basis,f

def project(p,P):
    c,B,f=camera(p)
    V=(np.asarray(P)-c)@B.T
    return V[...,:2]/V[...,2:3]*[f,-f]+[640,360]

def ray(p,px):
    c,B,f=camera(p)
    d=np.array([(px[0]-640)/f,(360-px[1])/f,1])@B
    return c,d

def on_x(p,px,x):
    c,d=ray(p,px)
    return c+d*((x-c[0])/d[0])

def anchors(p):
    L,width=p[6:8]
    return [[-width,.65,-L],[-width,.65,L],[width-.40,.65,L]]

def key_error(p):
    w=anchors(p)
    e=list((project(p,w)-[[382,472],[741,509],[1022,492]]).ravel())
    # Rim ellipse spans on the exposed outer faces. Torus radius 0.346 m.
    ang=np.linspace(0,np.pi*2,180)
    for hub,box in zip(w[:2],[[350,418,410,522],[691,444,780,569]]):
        ring=np.array(hub)+np.column_stack([ang*0,.346*np.cos(ang),.346*np.sin(ang)])
        xy=project(p,ring)
        e.extend((np.r_[xy.min(0),xy.max(0)]-box)*.7)
    # Bilateral apertures and fascia indicate vanishing lines across the body.
    for a,b in [([690,241],[827,246]),([731,306],[893,297]),([947,352],[1030,345])]:
        c,d=ray(p,a);_,e2=ray(p,b)
        # vanishing line direction for a metric x translation, independent of the plane width.
        v=project(p,[[1e6,0,0]])[0]-a
        delta=np.array(b)-a
        e.append((v[0]*delta[1]-v[1]*delta[0])/np.linalg.norm(v))
    e.extend([(360-p[5]*np.tan(p[4])-302)*.4,(p[7]-1.25)*22,(p[6]-1.4)*15])
    return e

def registration():
    p=least_squares(key_error,[.85,9,0,1.6,.05,1350,1.45,1.25],
                    bounds=([.35,4,-3,1,.01,550,.9,.92],[1.4,30,3,3,.15,3500,2,1.8])).x
    print('base',p,'residual',np.round(key_error(p),1))
    return p

def imagepaths(lo,hi):
    files={}
    for root in [TRACK,SPARSE]:
        for i in json.loads((root/'indices.json').read_text()):
            if lo<=i<=hi:files[i]=root/f'{i:04}.png'
    return dict(sorted(files.items()))

def track_rigid(p):
    # A tracked feature belongs to one specific side plane or nose facet.
    landmarks=[(582,248,-.80),(658,249,-.78),(556,325,-.85),(567,338,-.87),
        (543,405,-.85),(567,422,-.88),(549,450,-.69),(664,458,-.73),
        (708,320,-.81),(707,342,-.85),(721,325,-.83),(690,308,-.70),
        (533,268,-.70),(521,291,-.73),(487,302,-.70),(419,264,-.66),
        (591,228,-.57),(663,207,-.37),(760,225,.33),(828,245,.71),
        (914,362,-.55),(947,397,-.34),(1025,393,.49),(958,417,-.29)]
    world=np.array([on_x(p,q[:2],q[2]) for q in landmarks])
    ref=np.float32([q[:2] for q in landmarks]).reshape(-1,1,2)
    paths=imagepaths(253,338)
    key=cv2.imread(str(paths[296]),0)
    poses={}
    for direction in [-1,1]:
        old=key;xy=ref.copy();prior=p[:6].copy()
        for n in sorted([i for i in paths if (i-296)*direction>=0],reverse=direction<0):
            cur=cv2.imread(str(paths[n]),0)
            xy,status,_=cv2.calcOpticalFlowPyrLK(old,cur,xy,None,winSize=(33,33),maxLevel=3)
            pixels=xy[:,0]
            def err(v):
                q=np.r_[v,p[4:]]
                return np.r_[(project(q,world)-pixels).ravel(),(v[:2]-prior[:2])*[5,2]]
            fit=least_squares(err,prior[:4],loss='soft_l1',f_scale=1).x
            prior[:4]=fit
            poses[n]=np.round(prior,7).tolist()
            old=cur
    return poses

if __name__=='__main__':
    p=registration()
    poses=track_rigid(p)
    rec={'base':np.round(p,8).tolist(),'poses':[[k,*poses[k]] for k in sorted(poses)]}
    (PUBLIC/'camera.json').write_text(json.dumps(rec,separators=(',',':')))
