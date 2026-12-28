"""Preintegrate sky and lower-hemisphere occlusion around the real truck geometry."""
from pathlib import Path
import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter, maximum_filter
from fit import WORK,PUBLIC

LO=np.array([-1.68,-.12,-2.9]);HI=np.array([1.68,2.52,2.92]);N=np.array([79,60,137])
@njit
def voxelize(tris,lo,step,shape):
    occ=np.zeros((shape[2],shape[1],shape[0]),np.uint8)
    for tri in tris:
        i,j,k=tri
        sides=max(np.linalg.norm(i-j),np.linalg.norm(j-k),np.linalg.norm(i-k))
        n=max(1,int(sides/.022)+1)
        for u in range(n+1):
            for v in range(n+1-u):
                p=i+(j-i)*u/n+(k-i)*v/n
                a=((p-lo)/step).astype(np.int32)
                if np.all(a>=0) and np.all(a<shape):
                    occ[a[2],a[1],a[0]]=1
    return occ
@njit
def evaluate(occ,step,dirs):
    nz,ny,nx=occ.shape
    out=np.zeros((nz,ny,nx,2),np.uint8)
    for z in range(nz):
      for y in range(ny):
       for x in range(nx):
        for s in range(2):
          vis=0.
          for d in dirs:
            v=1.
            for k in range(1,31):
                t=.045*k+.001*k*k
                xx=round(x+d[0]*t/step[0]);yy=round(y+(1-2*s)*d[1]*t/step[1]);zz=round(z+d[2]*t/step[2])
                if xx<0 or yy<0 or zz<0 or xx>=nx or yy>=ny or zz>=nz:break
                if occ[zz,yy,xx]:
                    v=.10+.33*(1-np.exp(-t*1.3));break
            vis+=v
          out[z,y,x,s]=round(255*vis/len(dirs))
    return out
for name in ['rover','pursuit']:
    tris=np.fromfile(WORK/(name+'-mesh.f32'),np.float32).reshape(-1,3,3)
    occ=voxelize(tris,LO,(HI-LO)/N,N)
    phi=np.arange(13)*2.399963;dy=(np.arange(13)+.5)/13;dxz=(1-dy**2)**.5
    out=evaluate(occ,(HI-LO)/N,np.column_stack((dxz*np.cos(phi),dy,dxz*np.sin(phi))))
    out=gaussian_filter(out.astype(float),(.9,.9,.9,0)).astype('uint8')
    (PUBLIC/(name+'-visibility.bin')).write_bytes(out.tobytes())
