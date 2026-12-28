"""Fit salt-pan motion, mesa erosion profiles and storm optical depth from approved stills.

The two weather channels are unitless extinction and forward-scattering strength.
They have no RGB radiance. The runtime samples a world-space volume and computes sky,
sun and airlight again for each direction and light setting.
"""
import json
import cv2
import numpy as np
from PIL import Image
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
from fit import PUBLIC, SPARSE, imagepaths, project, camera, ray

def rotation(yaw):
    c,s=np.cos(yaw),np.sin(yaw)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])

def features(a,b,rects):
    mask=np.zeros_like(a)
    for x,y,xx,yy in rects:mask[y:yy,x:xx]=255
    old=cv2.goodFeaturesToTrack(a,160,.005,6,mask=mask)
    if old is None:return np.empty((0,2)),np.empty((0,2))
    new,ok,_=cv2.calcOpticalFlowPyrLK(a,b,old,None,winSize=(35,35),maxLevel=4)
    back,ok2,_=cv2.calcOpticalFlowPyrLK(b,a,new,None,winSize=(35,35),maxLevel=4)
    accept=(ok.ravel()>0)&(ok2.ravel()>0)&(np.linalg.norm(back-old,axis=2).ravel()<.9)
    return old[accept,0],new[accept,0]

def rovermoves(record):
    poses={a[0]:a[1:] for a in record['poses']}
    files=imagepaths(253,338);previous=None
    state=np.zeros(3);out={}
    for n,f in files.items():
        img=cv2.imread(str(f),0)
        if previous is not None:
            a,b=features(prev,img,[(0,242,229,289),(1100,242,1280,290)])
            g,h=features(prev,img,[(0,627,575,718),(750,666,1279,719)])
            params=poses[previous]
            c,B,fl=camera(params)
            def positions(pix,far):
                d=np.c_[(pix[:,0]-640)/fl,(360-pix[:,1])/fl,np.ones(len(pix))]@B
                t=500 if far else -c[1]/d[:,1:2]
                return c+d*t
            P=np.r_[positions(a,True),positions(g,False)]@rotation(state[2]).T + [state[0],0,state[1]]
            obs=np.r_[b,h]
            dt=(n-previous)/24
            def err(v):
                slide,yaw=v
                center=[state[0]+slide*np.sin(state[2]),0,state[1]+slide*np.cos(state[2])]
                camP=(P-center)@rotation(state[2]+yaw)
                e=(project(poses[n],camP)-obs)
                return np.r_[e.ravel(),(slide-1.55*dt)*14,yaw*150]
            slide,yaw=least_squares(err,[1.55*dt,0],loss='soft_l1',f_scale=1.4).x
            state+=[slide*np.sin(state[2]),slide*np.cos(state[2]),yaw]
        out[n]=state.copy()
        previous=n;prev=img
    base=out[296]
    # Model pose coordinates coincide with local axes on frame 296.
    posesOut=[]
    for n,v in out.items():
        vec=rotation(-base[2]) @ [v[0]-base[0],0,v[1]-base[1]]
        posesOut.append([n,*np.round([vec[0],vec[2],v[2]-base[2]],7)])
    print('distance, rotation:',posesOut[0],posesOut[-1])
    return posesOut

def pursuit():
    out=[]
    for n,f in imagepaths(339,446).items():
        if n>440:continue
        im=cv2.imread(str(f)).astype('f')/min(1,18.55-n/24)
        roi=im[369:478,540:755]
        mask=(roi.max(2)<106).astype('uint8')
        # Exclude the low ground shadow when measuring tire span.
        rows,xs=np.where(mask[:82])
        left,right=np.percentile(xs,[.2,99.8])+540
        top=369+np.percentile(rows,.15)
        # Estimate the vertical axle support from the lower shoulder of each tire.
        w=right-left
        out.append([n,(left+right)/2,top,w])
    a=np.array(out)
    for j in [1,2,3]:a[:,j]=gaussian_filter1d(a[:,j],1.4)
    return a.round(3).tolist()

def mesas(p):
    a=np.asarray(Image.open(SPARSE/'0296.png').convert('RGB')).astype(float)
    # Central skyline behind the cab is occluded. Constrain only exposed sections.
    anchors=[[0,222],[38,226],[100,239],[182,241],[206,259],[335,260],[420,264],[651,267],
             [887,268],[912,272],[936,259],[953,239],[970,239],[1041,236],[1104,231],[1190,221],[1232,213],[1279,212]]
    def smooth(arr):return gaussian_filter1d(arr,1.5)
    base=np.interp(np.arange(1280),*np.array(anchors).T)
    ridge=base.copy()
    for x in range(1280):
        if 375<x<903:continue
        y=int(base[x]);strip=a[max(0,y-12):y+15,x]
        loss=abs(np.diff(strip[:,0]-strip[:,2]))
        idx=int(np.argmax(loss))
        if loss[idx]>4:ridge[x]=y-12+idx
    ridge=smooth(ridge)
    return [[x,round(float(ridge[x]),2)] for x in range(0,1280,4)]

def atmosphere():
    rgb=np.asarray(Image.open(SPARSE/'0351.png').convert('RGB'),float)[:362]/255
    y,x=np.mgrid[:362,:1280];u=(x-700)/1000;v=(362-y)/1000
    d=np.sqrt(u*u+(v-.076)**2)
    sunset=np.exp(-np.abs(u)*2.8)*np.exp(-v*5.3)
    redRain=1/(1+np.exp(-(u+.18)*12))
    z=np.exp(-v*4.0)
    high=np.stack([.26+u*0,.47+u*0,.63+u*0],axis=-1)
    air=np.stack([.18+.58*redRain,.24+.30*redRain,.34+.10*redRain],axis=-1)
    clear=high*(1-z[:,:,None])+air*z[:,:,None]
    sun=np.exp(-d*8)
    clear+=np.stack([sun*.49,sun*.32,sun*.12],axis=-1)
    clear+=np.exp(-d[:,:,None]*35)*[.48,.39,.31]
    shade=np.stack([.046+sun*.47,.142+sun*.19,.229+sun*.09],axis=-1)
    # Fixed solar/spectral basis; fit cloud depth and thin lit rims only.
    rim=np.array([1.0,.77,.55])
    b=rgb-clear;a=shade-clear;c=rim-clear
    aa=(a*a).sum(2)+1e-7;cc=(c*c).sum(2)+.002;ac=(a*c).sum(2)
    ab=(a*b).sum(2);bc=(b*c).sum(2)
    tau=np.clip((ab*cc-bc*ac)/(aa*cc-ac*ac),0,.996)
    glow=np.clip((bc-tau*ac)/cc,0,1-tau)
    for j in range(4):
        tau=np.clip((ab-glow*ac)/aa,0,.996);glow=np.clip((bc-tau*ac)/cc,0,1-tau)
    # Optical thickness sets the cloud bank's 3D depth. A second scalar constrains sun-facing shelves.
    data=np.dstack([tau,glow])
    data=cv2.resize(data,(512,145),interpolation=cv2.INTER_AREA)
    raw=np.uint8(np.clip(data,0,1)*255+.5)
    (PUBLIC/'storm.bin').write_bytes(raw.tobytes())

if __name__=='__main__':
    rec=json.loads((PUBLIC/'camera.json').read_text())
    rec['road']=rovermoves(rec)
    rec['pursuit']=pursuit()
    rec['mesa']=mesas(rec['base'])
    (PUBLIC/'camera.json').write_text(json.dumps(rec,separators=(',',':')))
    atmosphere()
