"""Static material extraction for articulated upper and lower pressure-visor eyelids."""
import json
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
from scipy.spatial.transform import Rotation
from surface import norm,project,lin,srgb
from paths import observations
def run(folder):
    files=observations('salt-circuit')
    optics=json.loads((folder/'optics.json').read_text());motion=json.loads((folder/'motion.json').read_text())
    K=np.array([[1080.,0,640],[0,1080.,360],[0,0,1]])
    for eye in optics['eyes']:
        l,r,u,d=(np.array(eye[k]) for k in ('left','right','top','lower'))
        x=norm(r-l);y=norm(u-d);z=norm(np.cross(x,y))
        if z[2]<0:z=-z
        y=norm(np.cross(z,x));width=np.linalg.norm(r-l)*.5;height=np.linalg.norm(u-d)*.5;ctr=(u+d)/2-z*width*.925
        for upper in [True,False]:
            frame=123 if upper else 84
            im=np.array(Image.open(files[frame]).convert('RGB'));pose=next(row for row in motion['cameras'] if row[0]==frame)
            R=Rotation.from_quat(pose[4:]).as_matrix();tpose=np.array(pose[1:4]);basis=np.diag([1,-1,-1])
            uu,vv=np.meshgrid(np.linspace(0,1,240),np.linspace(0,1,96));t=uu*2-1;arc=np.sqrt(np.maximum(0,1-t*t))
            px=t*width*.971;close=.95 if upper else 0
            margin=(height*(.72-1.64*close) if upper else -height*.82)*arc
            py=margin*(1-vv)+(1 if upper else -1)*width*.91*arc*vv
            pz=np.sqrt(np.maximum(.0000006,width*width-px*px-py*py))+.00042
            world=ctr+px[:,:,None]*x+py[:,:,None]*y+pz[:,:,None]*z
            p=(world.reshape(-1,3)-tpose)@R@basis
            coords=project(p,K).reshape((*uu.shape,2)).astype('f4')
            raw=cv2.remap(im,coords[:,:,0],coords[:,:,1],cv2.INTER_LINEAR)
            N=norm(px[:,:,None]*x+py[:,:,None]*y+pz[:,:,None]*z)
            ir=.79+.46*np.maximum(0,N@norm(np.array([-.64,.72,.32])))
            albedo=srgb(lin(raw)/ir[:,:,None])
            Image.fromarray(albedo).save(folder/(eye['name']+('-upper-lid.webp' if upper else '-lower-lid.webp')),quality=96)
if __name__=='__main__':
    import sys
    run(Path(sys.argv[1]))
