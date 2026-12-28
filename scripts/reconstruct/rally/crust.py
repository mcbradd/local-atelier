"""Infer a stationary salt-crust material spectrum and place resolved surface clasts."""
import json
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
from fit import PUBLIC,SPARSE,camera
from survey import rotation

def texture(rec):
    c,B,f=camera(rec['base'])
    rgb=np.array(Image.open(SPARSE/'0296.png').convert('RGB')).astype(float)/255
    centers=[(145,640),(414,689),(1040,684),(1180,656),(104,577),(1190,482)]
    rng=np.random.default_rng(34711);n=256
    gy,gx=np.mgrid[:n,:n];patches=[]
    for uv in centers:
        v=np.array([(uv[0]-640)/f,(360-uv[1])/f,1])@B
        hit=c-c[1]/v[1]*v
        q=hit+np.dstack([(gx-n/2)/200,gx*0,(gy-n/2)/200])
        local=(q-c)@B.T
        xy=(local[:,:,:2]/local[:,:,2:]*[f,-f]+[640,360]).astype('float32')
        patch=cv2.remap(rgb,xy[:,:,0],xy[:,:,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        # Source pigment and luminance provide distribution and spectral power only.
        pigment=np.maximum(0.,patch[:,:,0]-patch[:,:,2])
        luma=patch@[.2126,.7152,.0722]
        patches.append(np.dstack([pigment,luma]))
    phase=np.fft.fft2(rng.normal(size=(n,n)));phase/=np.abs(phase)
    results=[]
    for j in [0,1]:
        values=np.concatenate([p[:,:,j].ravel() for p in patches]);win=np.outer(np.hanning(n),np.hanning(n))
        spectra=np.mean([np.abs(np.fft.fft2((p[:,:,j]-p[:,:,j].mean())*win))**2 for p in patches],axis=0)
        synth=np.fft.ifft2(phase*np.sqrt(spectra)).real
        rank=np.argsort(np.argsort(synth.ravel())).reshape(n,n)
        values=np.quantile(values,np.linspace(0,1,n*n))[rank]
        results.append(values)
    pigment,luma=results
    micro=luma-gaussian_filter(luma,3)
    packed=np.uint8(np.clip(np.stack([pigment*2.0,luma, .5+micro*2.9],axis=2),0,1)*255)
    Image.fromarray(packed).save(PUBLIC/'crust.png')

def rocks(rec):
    poses={r[0]:r[1:] for r in rec['poses']};road={r[0]:r[1:] for r in rec['road']}
    sets=[]
    for n in [253,296,338,339]:
        far=n>=339;im=np.array(Image.open(SPARSE/f'{n:04}.png').convert('RGB'))
        imf=im.astype(float);lum=imf@[.213,.715,.072]
        bg=cv2.GaussianBlur(lum,(0,0),8);dark=(bg-lum>18)&(lum<(155 if far else 175))
        yy,xx=np.indices(dark.shape)
        if far:
            dark&=(yy>395)&((xx<600-(yy-360)*.68)|(xx>675+(yy-360)*1.48))
            v=np.array(rec['pursuit']);x,top,width=v[np.argmin(abs(v[:,0]-n)),1:]
            D=1000*2.73/width+1.32;c=np.array([-(x-601)*D/1000,1.96+(top-362)*D/1000,-(n-339)/24*4.8+D])
            F=np.array([.039,.002,-1]);F/=np.linalg.norm(F);R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);B=np.stack([R,np.cross(R,F),F]);f=1000
        else:
            dark&=(yy>631+xx*.035)|(xx>1197)&(yy>372)
            c,B,f=camera(poses[n]);rx,rz,ya=road[n];rot=rotation(ya);c=c@rot.T+[rx,0,rz];B=B@rot.T
        def floor(u,v):
            d=np.array([(u-640)/f,(360-v)/f,1])@B
            return c-d*c[1]/d[1]
        cc,labels,stats,_=cv2.connectedComponentsWithStats(dark.astype('uint8'))
        for k in np.argsort(-stats[1:,cv2.CC_STAT_AREA])[:90]+1:
            x,y,w,h,area=stats[k]
            if w<4 or h<3 or w>115 or h>70 or area<11 or y+h>=720:continue
            u=x+w*.5;v=y+h*.91;pos=floor(u,v)
            radius=np.linalg.norm(floor(u+w*.5,v)-pos)
            if not .014<radius<(.185 if far else .46):continue
            if any(far==q[0] and np.hypot(pos[0]-q[1],pos[2]-q[2])<radius*.8 for q in sets):continue
            rgb=np.percentile(im[y:y+h,x:x+w][labels[y:y+h,x:x+w]==k],55,axis=0)/255
            sets.append([far,*np.round([pos[0],pos[2],radius,(h/w)*radius],4),*[float(round(v,3)) for v in rgb]])
    return sets
if __name__=='__main__':
    data=json.loads((PUBLIC/'camera.json').read_text());texture(data)
    out=rocks(data)
    (PUBLIC/'clasts.json').write_text(json.dumps(out,separators=(',',':')))
    print('Recovered clasts:',len(out))
