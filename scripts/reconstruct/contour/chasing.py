"""Infer a persistent engraved height/roughness chart from exposed gold only."""
from fit import WORK,DEST,rgb,readmask,K,np,cv2,save
from scipy.ndimage import distance_transform_edt
from PIL import Image
def build():
    W,H=512,192
    v,u=np.mgrid[0:H,0:W];t=u/W*np.pi*2;v=v/(H-1)
    phi=np.deg2rad(30.1);roll=np.deg2rad(17)
    radius=1.49;front=.5+.5*np.cos(t);half=.15+front**2.5*.71
    rr=radius+.055*np.cos(np.pi*(v-.5))-.055
    xx=np.sin(t)*rr*1.01;yy=(v*2-1)*half;zz=np.cos(t)*rr-radius-.29
    x1=np.cos(phi)*xx+np.sin(phi)*zz;y1=yy;z1=-np.sin(phi)*xx+np.cos(phi)*zz
    x2=np.cos(roll)*x1-np.sin(roll)*y1;y2=np.sin(roll)*x1+np.cos(roll)*y1
    sx=(513.76+114.2*x2/(1-.078*z1)).astype('f');sy=(300.84-114.2*y2/(1-.078*z1)).astype('f')
    a=rgb(20);m=readmask(20);buf=cv2.remap(a,sx,sy,cv2.INTER_LINEAR)
    sample=cv2.remap(m['signet'].astype('u1'),sx,sy,cv2.INTER_NEAREST)>0
    gold=sample&(buf[:,:,0]>buf[:,:,1]*1.035)&(buf[:,:,1]>buf[:,:,2]*1.09)&(sx<422)&(np.cos(t+phi)>.08)
    # Mirror the visible scrolled shoulder design on the other side of the shank.
    xs=np.arange(W);mirror=(-xs)%W
    both=np.where(gold[...,None],buf,buf[:,mirror]);valid=gold|gold[:,mirror]
    _,near=distance_transform_edt(~valid,return_indices=True);full=both[near[0],near[1]]
    gray=cv2.cvtColor(full,cv2.COLOR_RGB2GRAY).astype(float)
    broad=cv2.GaussianBlur(gray,(0,0),15)
    relief=np.clip(.50+(gray-broad)/137,0,1)
    # Reserve real brushing for the raised contours and smooth the cut trough.
    edge=distance_transform_edt(valid);fade=np.clip(edge/8,0,1)
    relief=.5+(relief-.5)*fade
    abr=np.clip(.55+(cv2.GaussianBlur(gray,(0,0),2)-broad)/195,.12,.95)
    height=np.uint8(np.dstack([relief,.5+(abr-.5)*fade,fade*.95])*255)
    Image.fromarray(height).save(DEST/'gold-relief.png',optimize=True)
if __name__=='__main__':build()
