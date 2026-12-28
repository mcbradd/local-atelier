"""Calibrate constant material pigment and low-frequency part wear in metric coordinates.

Each accepted sample must belong to the intended source pigment class. Bilateral
regularization gives the unseen side the same finish. This stores BRDF coefficient
corrections rather than colors or time-varying imagery.
"""
import json
from pathlib import Path
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter
from fit import PUBLIC,SPARSE,WORK

def load(p):return cv2.cvtColor(cv2.imread(str(p)),cv2.COLOR_BGR2RGB)
def values(a):return (a.astype('float32')/255)**2.15
MATS=['none','enamel','fold','edge','underside','arch','rubber','tread','sidewall','bead','rim','steel','hub','frame','vent','cabin','glass','windshield','lamp','chrome','spring','seat']
def main(folder):
    entries={}
    for far in [False,True]:
        groups=[]
        for n in ([339,366,393,420] if far else [253,274,296,313,338]):
            R=load(SPARSE/f'{n:04}.png');C=load(folder/f'{n}-0-final.png')
            P=load(folder/f'{n}-0-space.png').astype('f')/255
            I=load(folder/f'{n}-0-parts.png')[:,:,0]
            N=load(folder/f'{n}-0-norm.png').astype('f')/255*2-1
            for k in range(1,len(MATS)):
                mask=cv2.erode(np.uint8(I==k),np.ones((3,3),'uint8')).astype(bool)
                src=R.astype('f');d=np.max(src,2)-np.min(src,2)
                if k in [1,2,3,10,20]:
                    mask&=(src[:,:,0]>1.25*src[:,:,1]+18)&(src[:,:,1]>1.1*src[:,:,2]+4)
                elif k in [6,7,8,12,13,14,15,16,17,21]:
                    mask&=(src.max(2)<158)&(d<46)
                elif k in [9,11,18,19]:
                    mask&=(d<47)
                if mask.sum()<5:continue
                y,x=np.where(mask);ix=np.linspace(0,len(x)-1,min(15000,len(x))).astype(int)
                y,x=y[ix],x[ix]
                target=values(R[y,x]);cand=values(C[y,x])
                coeff=np.log((target+.015)/(cand+.015))
                groups.append((k,P[y,x],N[y,x],coeff))
        shape=(30,17,21,3)
        lookup=np.ones((len(MATS)-1,*shape),np.float32)
        for k in range(1,len(MATS)):
            rows=[g for g in groups if g[0]==k]
            if not rows:continue
            xyz=np.concatenate([r[1] for r in rows])
            nrm=np.concatenate([r[2] for r in rows])
            coeff=np.concatenate([r[3] for r in rows])
            # Paint and mineral wear vary smoothly across formed panels. For the tires,
            # bin by orientation and sidewall height to preserve rotating tread texture.
            vals=np.clip(coeff,-2.1,1.8)
            base=np.median(vals,axis=0)
            xyz[:,0]=abs(xyz[:,0]-.5)*2
            inds=np.clip(np.round(xyz[:,[2,1,0]]*(np.array(shape[:3])-1)),0,np.array(shape[:3])-1).astype(int).T
            w=np.zeros(shape[:3]);np.add.at(w,tuple(inds),1.)
            total=np.zeros(shape)
            for j in range(3):np.add.at(total[:,:,:,j],tuple(inds),np.clip(vals[:,j],base[j]-1.,base[j]+1.))
            weight=gaussian_filter(w,1.20)
            influence=weight/(weight+3.)
            for j in range(3):
                full=gaussian_filter(total[:,:,:,j],1.20)/np.maximum(weight,.0001)
                lookup[k-1,:,:,:,j]=np.exp(np.clip((full*influence+base[j]*(1-influence[j*0:]))*.87,-1.5,1.55))
            print(far,MATS[k],np.round(np.exp(base),2))
        # Sixteen canonical surfaces plus mechanical fittings packed by material in
        # a 3D LUT. Z is grouped by material, each field 30 slices deep.
        byte=np.uint8(np.clip((np.log2(lookup)+2.5)/5,0,1)*255+.5)
        # Pack as an ordinary nearest-texel 2D array of 30 horizontal slices and vertical material rows.
        packed=byte.transpose(0,2,1,3,4).reshape((21*17,30*21,3))
        cv2.imwrite(str(PUBLIC/(('pursuit' if far else 'rover')+'-finish.png')),packed[:,:,::-1])
if __name__=='__main__':
    import sys
    main(WORK/(sys.argv[1] if len(sys.argv)>1 else 'third'))
