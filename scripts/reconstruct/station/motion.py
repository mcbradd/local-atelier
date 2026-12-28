"""Fit world camera/helmet motion, the figure's joint tracks, and sky turbidity."""
from pathlib import Path
import sys,json
import cv2
import numpy as np
from scipy.spatial.transform import Rotation
from surface import *
from paths import observations
from isolate import helmet_mask
from tracking import solve_camera,unproject
def features(img,mask):
    g=cv2.cvtColor(img,cv2.COLOR_RGB2GRAY)
    return cv2.goodFeaturesToTrack(g,2600,.002,4,mask=mask.astype('u1')).reshape(-1,2)
def fit(folder,out):
    files=observations('salt-circuit')
    for key,name,F,cy,eye,span in [(16,'flats',1030,493,2,range(66)),(84,'pilot',1080,360,1.57,range(66,138))]:
        im=np.array(Image.open(files[key]).convert('RGB'));g=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY);z=np.load(folder/f'depth-{key}.npy')
        yy,xx=np.indices(z.shape)
        skyrows=[0,80,190,300,400,505,515,525,535,552,580,605,640,681,719] if key==84 else [0,150,300,420,465]
        skypal=[np.median(im[max(0,y-1):y+2,20:400],axis=(0,1)).round().astype(int).tolist() for y in skyrows]
        sky=list(zip(skyrows,skypal))
        K=np.array([[float(F),0,640],[0,F,cy],[0,0,1]])
        static=z<1e4
        if key==16:static&=(yy<495)&~((xx>396)&(xx<466)&(yy>370))&~((xx>802)&(yy>375)) # dust/actor
        else:static&=helmet_mask(im)
        xy=features(im,static);coords=xy.astype(int);world=unproject(xy,z[coords[:,1],coords[:,0]],K);rows=[];walk=[];body=[]
        if key==84:
            mask=(yy>565)&(z<4)&~static
            cloth=features(im,mask);idx=cloth.astype(int);clothWorld=unproject(cloth,z[idx[:,1],idx[:,0]],K)
        for n in sorted(set(span).intersection(files)):
            if key==16 and n<4:continue
            rgb=np.array(Image.open(files[n]).convert('RGB'));gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
            # LK rejects occluded tracks by testing their reverse motion.
            nxt,valid,_=cv2.calcOpticalFlowPyrLK(g,gray,xy[:,None,:],None,winSize=(23,23),maxLevel=4)
            rev,flag,_=cv2.calcOpticalFlowPyrLK(gray,g,nxt,None,winSize=(23,23),maxLevel=4)
            good=(valid.ravel()>0)&(np.linalg.norm(rev[:,0]-xy,axis=1)<1.8)
            R,T,_=solve_camera(world,nxt[:,0],good,K);basis=np.diag([1,-1,-1]);cw=basis@R.T@basis
            origin=-basis@R.T@T+[0,eye,0];q=Rotation.from_matrix(cw).as_quat()
            rows.append([n,*np.round(origin,6),*np.round(q,7)])
            if key==84:
                flow,ok,_=cv2.calcOpticalFlowPyrLK(g,gray,cloth[:,None,:],None,winSize=(23,23),maxLevel=4)
                back,_,_=cv2.calcOpticalFlowPyrLK(gray,g,flow,None,winSize=(23,23),maxLevel=4)
                valid=(ok.ravel()>0)&(np.linalg.norm(back[:,0]-cloth,axis=1)<1.6)
                clothR,clothT,_=solve_camera(clothWorld,flow[:,0],valid,K)
                rotation=cw@basis@clothR@basis
                disp=origin+cw@basis@clothT-rotation@np.array([0,eye,0])
                body.append([n,*np.round(disp,6),*np.round(Rotation.from_matrix(rotation).as_quat(),7)])
            if key==16:
                # Red suit with paired dark boots. Widen the search for head/hands
                # within the body bounds; reflected pixels start beneath the waterline.
                rr,gg,bb=rgb.astype(int).transpose(2,0,1)
                red=(rr>1.53*gg)&(rr>1.75*bb)&(gg<142)&(xx>395)&(xx<477)&(yy>522)&(yy<584)
                pts=np.argwhere(red)
                if len(pts)>8:
                    top=np.quantile(pts[:,0],.01);bottom=np.quantile(pts[:,0],.99)
                    band=lambda low,high:pts[(pts[:,0]>top+(bottom-top)*low)&(pts[:,0]<=top+(bottom-top)*high),1]
                    def limits(arr):
                        return np.quantile(arr,[.13,.87]).tolist() if len(arr) else [np.median(pts[:,1])]*2
                    left,right=limits(band(.78,1));arm=limits(band(.42,.62));cx=np.median(band(.10,.27))
                    walk.append([n,*np.round([cx,top-2,bottom,left,right,*arm],2)])
        (out/name/'motion.json').write_text(json.dumps(dict(cameras=rows,atmosphere=sky,walker=walk,garment=body),separators=(',',':')))
if __name__=='__main__':fit(Path(sys.argv[1]),Path(sys.argv[2]))
