"""Measure gaze from contrast of an iris against the sclera in released observations."""
import cv2
import numpy as np
from tracking import unproject


def inspect_eyes(config, imgs, frames, xy, raw_z, K, S, masks):
    result=[]
    for name,definition in config.items():
        cx,cy,rx,ry,pr=definition
        center=np.array([cx,cy],float)
        roi=masks[name][xy[:,1].astype(int),xy[:,0].astype(int)]
        base_depth=raw_z[int(cy),int(cx)]
        if base_depth>50:base_depth=float(np.median(raw_z[masks[name] & (raw_z<50)]))
        reference=imgs[next(k for k in imgs if k in frames and np.linalg.norm(frames[k]['trans'])==0)]
        y,x=np.mgrid[:reference.shape[0],:reference.shape[1]]
        inner=((x-cx)/rx)**2+((y-cy)/ry)**2<.82
        rgb=reference[inner];luminance=rgb@np.array([.25,.61,.14])
        white=np.median(rgb[luminance>np.percentile(luminance,65)],axis=0).astype(int).tolist()
        # Sample a dark disk and a light annulus. Limit the search to the measured eye socket.
        side=int(np.ceil(pr*2.1));gy,gx=np.mgrid[-side:side+1,-side:side+1];rr=np.sqrt(gy*gy+gx*gx)
        dark=rr<pr*.82;bright=(rr>pr*1.12)&(rr<pr*1.78)
        kernel=bright.astype('f')/bright.sum()-dark.astype('f')/dark.sum()
        keys=[]
        for t,f in sorted(frames.items()):
            tracked=roi&f["valid"]
            delta=np.median(f["pixels"][tracked]-xy[tracked],axis=0) if tracked.any() else np.zeros(2)
            eye=center+delta
            lum=imgs[t]@np.array([.28,.57,.15])
            response=cv2.filter2D(lum.astype('f'),-1,kernel)
            xx=round(eye[0]);yy=round(eye[1]);a=int(rx);b=int(ry)
            crop=response[yy-b:yy+b+1,xx-a:xx+a+1].copy()
            gy2,gx2=np.mgrid[-b:b+1,-a:a+1]
            crop[(gx2/rx)**2+(gy2/ry)**2>.74]=-1e6
            yx=np.unravel_index(crop.argmax(),crop.shape)
            dx=(yx[1]-a)/rx;dy=(yx[0]-b)/ry
            sz=base_depth+.76*rx*base_depth/K[0,0]-.025
            aim=np.array([dx,dy,-np.sqrt(max(.05,1-dx*dx-dy*dy))])
            pos=(unproject(eye[None,:],np.array([sz]),K)-f['trans'])@f['rot']@S
            direction=aim@f['rot']@S
            keys.append([t,*np.round(pos[0],6),*np.round(direction,6)])
        result.append(dict(name=name,white=white,radius=[rx*base_depth/K[0,0],ry*base_depth/K[1,1],rx*base_depth/K[0,0]*.86],
                           pupil=pr*base_depth/K[0,0],keys=keys))
    return result
