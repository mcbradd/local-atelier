"""World geometry, object-space material baking and compact Three.js surface data."""
import json, sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from register import raster, project
from materials import finish

def norm(a):
    return a/np.maximum(1e-8,np.linalg.norm(a,axis=-1,keepdims=True))
def lin(c):
    c=np.clip(c,0,255)/255.
    return np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
def srgb(c):
    c=np.maximum(c,0.)
    return np.uint8(255*np.clip(np.where(c<.0031308,c*12.92,1.055*c**(1/2.4)-.055),0,1))
SUN=norm(np.array([-.64,-.72,-.32]))
AMBIENT=.79
DIRECT=.46
def face_grid(h,w):
    a=(np.arange(h-1)[:,None]*w+np.arange(w-1)).ravel()
    return np.concatenate([np.stack([a,a+w,a+1],1),np.stack([a+1,a+w,a+w+1],1)])
def normals(v,f):
    n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    total=np.zeros_like(v)
    for i in range(3):np.add.at(total,f[:,i],n)
    return norm(total)
def grid(p,reverse=False):
    h,w=p.shape[:2]; y,x=np.mgrid[:h,:w];f=face_grid(h,w)
    return p.reshape(-1,3),f[:,::-1] if reverse else f,np.stack([x/(w-1),y/(h-1)],2).reshape(-1,2)
def ellipsoid(center,radii,rot=None,nu=64,nv=37):
    a,b=np.meshgrid(np.linspace(-np.pi,np.pi,nu),np.linspace(.0001,np.pi-.0001,nv))
    p=np.stack([np.sin(b)*np.sin(a),-np.cos(b),-np.sin(b)*np.cos(a)],2)*radii
    if rot is not None:p=p@rot.T
    return grid(p+center,True)
def join(parts):
    v=[];f=[];uv=[];offset=0
    cols=int(np.ceil(np.sqrt(len(parts))));rows=int(np.ceil(len(parts)/cols))
    for i,(verts,faces,coords) in enumerate(parts):
        v.extend(verts);f.extend(faces+offset);offset+=len(verts)
        uv.extend((coords*.97+.015+[i%cols,i//cols])/[cols,rows])
    return np.array(v),np.array(f),np.array(uv)

class Stage:
    def __init__(self,key,F,cy,eye,folder,out,frame):
        self.key=key;self.F=F;self.cy=cy;self.eye=eye;self.folder=folder;self.out=out
        self.img=np.array(Image.open(frame).convert('RGB'))
        self.K=np.array([[F,0,640],[0,F,cy],[0,0,1]],float)
        self.parts=[]; out.mkdir(exist_ok=True,parents=True)
    def ray(self,x,y,z):
        x,y,z=np.broadcast_arrays(x,y,z)
        return np.stack([(x-640)*z/self.F,(y-self.cy)*z/self.F,z],-1)
    def part(self,name,mesh,color,size=384,guard=None,paint=None,bake=True,**kwargs):
        v,f,uv=mesh
        self.parts.append(dict(name=name,v=np.asarray(v,dtype=float),f=np.asarray(f,np.int32),uv=uv,size=size,
                               color=color,guard=guard,paint=paint,bake=bake,props=kwargs))
    def finish(self):
        h,w=self.img.shape[:2];zs=np.full((h,w),1e7,np.float32)
        for p in self.parts:
            v=p['v'];f=p['f'];d,_,_=raster(project(v,self.K),v[:,2],f,h,w)
            zs=np.minimum(zs,d)
        self.folder.mkdir(exist_ok=True,parents=True);np.save(self.folder/f'depth-{self.key}.npy',zs)
        manifest=[];binary=bytearray()
        def store(buf,dtype):
            b=np.ascontiguousarray(buf,dtype=dtype)
            while len(binary)%4:binary.append(0)
            offset=len(binary);binary.extend(b.tobytes());return [offset,b.size]
        for i,p in enumerate(self.parts):
            v,f,uv,size=p['v'],p['f'],p['uv'],p['size']
            n=normals(v,f);paint=p['paint']; props=p['props'].copy()
            color=p['color']
            if p['bake']:
                atlas=cv2.resize(paint,(size,size)) if paint is not None else np.full((size,size,3),color,'u1')
                _,ids,b=raster(uv*(size-1),np.ones(len(v)),f,size,size)
                y,x=np.where(ids>=0);tris=f[ids[y,x]];weights=b[y,x,:,None]
                pt=(v[tris]*weights).sum(1);N=norm((n[tris]*weights).sum(1));xy=project(pt,self.K)
                ix=np.rint(xy[:,0]).astype(int).clip(0,w-1);iy=np.rint(xy[:,1]).astype(int).clip(0,h-1)
                valid=(xy[:,0]>=0)&(xy[:,0]<w)&(xy[:,1]>=0)&(xy[:,1]<h)
                valid &= (pt[:,2] <= zs[iy,ix]+np.maximum(.012,.002*pt[:,2]))
                if p['guard'] is not None:valid &= p['guard'][iy,ix]
                # An image contributes only to the first visible matching physical surface.
                flip=np.sum(N*pt,1)>0;N[flip]*=-1
                light=AMBIENT+DIRECT*np.maximum(0,N@SUN)
                raw=self.img[iy,ix]
                albedo=srgb(lin(raw)/light[:,None])
                generated=finish(p['name'],pt,np.array(color,float))
                if generated is not None:
                    atlas[y,x]=np.uint8(generated)
                    visible=np.zeros((size,size),'u1');visible[y[valid],x[valid]]=1
                    margin=cv2.distanceTransform(visible,cv2.DIST_L2,3)[y,x]
                    blend=np.minimum(1,margin/(54 if p['name']=='enamel-pressure-shell' else 3.5))
                    atlas[y[valid],x[valid]]=np.uint8(albedo[valid]*blend[valid,None]+generated[valid]*(1-blend[valid,None]))
                else:atlas[y[valid],x[valid]]=albedo[valid]
                covered=np.zeros((size,size),bool);covered[y[valid],x[valid]]=True
                if props.pop('symmetric',False) and covered.any():
                    mirror=covered[:,::-1]&~covered
                    atlas[mirror]=atlas[:,::-1][mirror];covered|=mirror
                if paint is None and generated is None and covered.any():
                    dt,near=distance_transform_edt(~covered,return_indices=True)
                    gaps=(dt<=max(3,size*.013))&~covered
                    atlas[gaps]=atlas[near[0,gaps],near[1,gaps]]
                occupied=ids>=0
                if occupied.any() and not occupied.all():
                    _,near=distance_transform_edt(~occupied,return_indices=True)
                    atlas=atlas[near[0],near[1]]
                filename=p['name']+'.webp'
                Image.fromarray(atlas).save(self.out/filename,quality=94,method=4)
                props['map']=filename
            world=v*[1,-1,-1]+[0,self.eye,0]
            manifest.append(dict(name=p['name'],pos=store(world,'<f4'),uv=store(np.rint(np.clip(uv,0,1)*65535),'<u2'),
                                 index=store(f,'<u4'),color=list(color),**props))
        (self.out/'surface.bin').write_bytes(binary)
        (self.out/'surface.json').write_text(json.dumps(dict(objects=manifest,eye=self.eye,cy=self.cy,focal=self.F),separators=(',',':')))

