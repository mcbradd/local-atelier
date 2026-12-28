"""Fit the enclosed helmet donor to its static physical shell."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image
from surface import *
from isolate import helmet_mask
from register import read_glb,fit_pose,align,visible_paint
def fit(folder,frame):
    img=np.array(Image.open(frame).convert('RGB'));mask=helmet_mask(img)
    model,faces,uv,paint=read_glb(folder/'helmet.glb')
    K=np.array([[1080.,0,640],[0,1080.,360],[0,0,1]])
    reg=fit_pose(model,faces,uv,paint,img,mask,K,.97,folder)
    reg=align(reg,faces,uv,paint,img,mask,K)
    ref,_,_,_=visible_paint(reg,faces,uv,paint,K,img.shape[:2])
    Image.fromarray(ref).save(folder/'helmet-fit.jpg')
    np.savez_compressed(folder/'helmet-fit.npz',v=reg,f=faces,uv=uv,paint=paint)
    # Inspect the object's actual back, crown, side and carapace before integration.
    from scipy.spatial.transform import Rotation
    views=[];ctr=(reg.min(0)+reg.max(0))/2
    k=np.array([[560.,0,256],[0,560.,256],[0,0,1]])
    for yaw,pitch in [(0,0),(60,0),(150,0),(-65,20)]:
        v=(reg-ctr)@Rotation.from_euler('yx',[yaw,pitch],degrees=True).as_matrix().T+[0,0,.83]
        im,*_=visible_paint(v,faces,uv,paint,k,(512,512));views.append(im)
    Image.fromarray(np.vstack([np.hstack(views[:2]),np.hstack(views[2:])])).save(folder/'helmet-donor-views.jpg')
if __name__=='__main__':
    import sys
    fit(Path(sys.argv[1]),Path(sys.argv[2]))
