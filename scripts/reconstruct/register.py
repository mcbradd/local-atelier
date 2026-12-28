"""Register a complete generated hero mesh and bake one permanent UV atlas.

The subject model supplies unseen surfaces. Released front observations constrain
the camera fit, visible albedo and a smooth deformation graph embedded in 3D.
"""
import io
import json
import struct
from pathlib import Path

import cv2
import numpy as np
from numba import njit
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from surfaces import LIGHT, AMBIENT, SUN
from tracking import sample, unproject


def read_glb(path):
    with open(path,'rb') as f:
        f.seek(12); n,_=struct.unpack('<II',f.read(8)); spec=json.loads(f.read(n))
        n,_=struct.unpack('<II',f.read(8)); blob=f.read(n)
    def buf(i):
        v=spec['bufferViews'][i]
        return memoryview(blob)[v.get('byteOffset',0):][:v['byteLength']]
    def acc(i):
        a=spec['accessors'][i]
        dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        dims={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]
        return np.frombuffer(buf(a['bufferView']),dtype,offset=a.get('byteOffset',0),count=a['count']*dims).reshape(-1,dims)
    prim=spec['meshes'][0]['primitives'][0]
    verts=acc(prim['attributes']['POSITION'])
    uv=acc(prim['attributes']['TEXCOORD_0'])
    faces=acc(prim['indices']).reshape(-1,3).astype(np.int32)
    img=spec['images'][spec['textures'][spec['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
    color=np.asarray(Image.open(io.BytesIO(buf(img['bufferView']))).convert('RGB'))
    return verts.astype(float),faces,uv,color


@njit(cache=True)
def raster(xy,z,faces,h,w):
    depth=np.full((h,w),1e7,np.float32)
    ids=np.full((h,w),-1,np.int32); bary=np.zeros((h,w,3),np.float32)
    for j in range(len(faces)):
        i0,i1,i2=faces[j]; x0,y0=xy[i0];x1,y1=xy[i1];x2,y2=xy[i2]
        dx1=x1-x0;dx2=x2-x0;dy1=y1-y0;dy2=y2-y0
        den=dx1*dy2-dy1*dx2
        if abs(den)<1e-9:continue
        xmin=max(0,int(np.floor(min(x0,x1,x2))));xmax=min(w-1,int(np.ceil(max(x0,x1,x2))))
        ymin=max(0,int(np.floor(min(y0,y1,y2))));ymax=min(h-1,int(np.ceil(max(y0,y1,y2))))
        for y in range(ymin,ymax+1):
            for x in range(xmin,xmax+1):
                b=((x-x0)*dy2-(y-y0)*dx2)/den
                c=(dx1*(y-y0)-dy1*(x-x0))/den
                a=1-b-c
                if min(a,b,c)<-.0001:continue
                d=a*z[i0]+b*z[i1]+c*z[i2]
                if d<depth[y,x]:
                    depth[y,x]=d;ids[y,x]=j;bary[y,x,0]=a;bary[y,x,1]=b;bary[y,x,2]=c
    return depth,ids,bary


def project(verts,K):
    return verts[:,:2]/verts[:,2,None]*np.diag(K)[:2]+K[:2,2]


def translate_hero(model,K,depth,mask,parameters):
    pitch,yaw,roll,scale,x,y=parameters
    r=Rotation.from_euler('yxz',[yaw,pitch,roll],degrees=True).as_matrix()
    verts=(model@r.T)*[1,-1,-1]
    ys,xs=np.nonzero(mask);ctr=np.array([(xs.min()+xs.max())/2,(ys.min()+ys.max())/2])
    world_scale=(ys.max()-ys.min())*depth/(K[1,1]*np.ptp(verts[:,1]))*scale
    verts*=world_scale
    verts[:,2]+=depth
    p=project(verts,K)
    shift=ctr-((p.min(0)+p.max(0))/2)+[x,y]
    verts[:,:2]+=shift*depth/np.diag(K)[:2]
    return verts


def visible_paint(verts,faces,uv,paint,K,shape):
    h,w=shape
    p=project(verts,K)
    z,ids,b=raster(p,verts[:,2],faces,h,w)
    ok=ids>=0
    hits=faces[ids[ok]]
    coords=np.einsum('ij,ijk->ik',b[ok],uv[hits])
    fh,fw=paint.shape[:2]
    ix=np.clip(np.rint(coords[:,0]*(fw-1)).astype(int),0,fw-1)
    iy=np.clip(np.rint(coords[:,1]*(fh-1)).astype(int),0,fh-1)
    image=np.full((h,w,3),180,np.uint8);image[ok]=paint[iy,ix]
    return image,z,ids,b


def fit_pose(model,faces,uv,paint,img,mask,K,depth,folder):
    h,w=mask.shape;s=.32
    hh,ww=round(h*s),round(w*s)
    smallK=K.copy();smallK[:2]*=s
    refmask=cv2.resize(mask.astype('u1'),(ww,hh),interpolation=cv2.INTER_NEAREST)>0
    color=cv2.resize(img,(ww,hh),interpolation=cv2.INTER_AREA)
    def score(params):
        v=translate_hero(model,K,depth,mask,params)
        image,_,ids,_=visible_paint(v,faces,uv,paint,smallK,(hh,ww))
        got=ids>=0;joint=got&refmask
        if not joint.any():return 2
        # Inside color comparison is normalized per view to account for neutral material
        # and the film's directed lighting. The outer silhouette has independent weight.
        a=image[joint].astype(float);b=color[joint].astype(float)
        aa=(a-np.median(a,axis=0))/np.maximum(10,np.std(a,axis=0))
        bb=(b-np.median(b,axis=0))/np.maximum(10,np.std(b,axis=0))
        return 1-joint.sum()/(got|refmask).sum()+.12*np.mean(np.minimum(2,np.abs(aa-bb)))
    initial=[min(([p,y,0,1.,0,0] for p in [-18,0,18] for y in [-15,0,15]),key=score)]
    res=minimize(score,initial[0],method='Powell',options={'maxiter':8,'xtol':.06,'ftol':.0005},
                 bounds=[(-32,38),(-37,37),(-12,12),(.85,1.22),(-35,35),(-35,35)])
    print("model registration",np.round(res.x,2),res.fun,flush=True)
    verts=translate_hero(model,K,depth,mask,res.x)
    img0,z,ids,b=visible_paint(verts,faces,uv,paint,K,(h,w))
    Image.fromarray(img0).save(folder/'registration-before.jpg')
    return verts


def align(verts,faces,uv,paint,img,mask,K):
    h,w=mask.shape
    for step in range(3):
        synthetic,z,ids,b=visible_paint(verts,faces,uv,paint,K,(h,w))
        got=ids>=0; joint=got&mask
        before=synthetic.astype(float);ref=img.astype(float)
        match=np.clip((before-before[joint].mean(0))*ref[joint].std(0)/np.maximum(1,before[joint].std(0))+ref[joint].mean(0),0,255)
        ref[~mask]=125;match[~got]=125
        flow=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(
            cv2.cvtColor(match.astype('u1'),cv2.COLOR_RGB2GRAY),cv2.cvtColor(ref.astype('u1'),cv2.COLOR_RGB2GRAY),None)
        yy,xx=np.where(got);y=yy[::5];x=xx[::5]
        desired=flow[y,x].astype(float)
        # Explicit silhouette correspondences supplement interior optical evidence.
        boundary=got & ~cv2.erode(got.astype('u1'),np.ones((5,5),'u1')).astype(bool)
        edge=mask & ~cv2.erode(mask.astype('u1'),np.ones((3,3),'u1')).astype(bool)
        tree=cKDTree(np.argwhere(edge)[:,::-1]);v=np.stack([x,y],axis=1)
        _,idx=tree.query(v)
        edges=np.argwhere(edge)[:,::-1][idx]-v
        desired[boundary[y,x]]=.53*desired[boundary[y,x]]+.47*edges[boundary[y,x]]
        desired=np.clip(desired,-30,30)
        xyz=np.einsum('ij,ijk->ik',b[y,x],verts[faces[ids[y,x]]])
        # Smooth world-space constraints over the connected body's volume. Nearest
        # support carries an occluded surface, retaining its original thickness.
        targets=np.column_stack([desired*xyz[:,2,None]/np.diag(K)[:2],np.zeros(len(xyz))])
        vox=np.floor(xyz/.048).astype(int)
        _,ix=np.unique(vox,axis=0,return_inverse=True)
        counts=np.bincount(ix);avg=lambda a:np.column_stack([np.bincount(ix,weights=a[:,i])/counts for i in range(3)])
        nodes=avg(xyz);delta=avg(targets)
        d,near=cKDTree(nodes).query(verts,k=min(8,len(nodes)))
        wgt=1/np.maximum(.015,d)**2.2;wgt/=wgt.sum(axis=1,keepdims=True)
        verts+=np.einsum('ij,ijk->ik',wgt,delta[near])*.83
    return verts


def metric_fit(vertices,faces,mask,depth,K):
    """Fit local depth to the observed contact gauge while retaining the unseen thickness."""
    h,w=mask.shape
    dep,_,_=raster(project(vertices,K),vertices[:,2],faces,h,w)
    valid=mask & (dep<100) & (cv2.distanceTransform(mask.astype('u1'),cv2.DIST_L2,3)>4)
    y,x=np.where(valid);y=y[::6];x=x[::6]
    dz=np.clip(cv2.medianBlur(depth,5)[y,x]-dep[y,x],-1.4,1.4)
    pts=unproject(np.stack([x,y],axis=1),dep[y,x],K)
    vox=np.round(pts/.08).astype(int)
    _,group=np.unique(vox,axis=0,return_inverse=True)
    count=np.bincount(group)
    node=np.stack([np.bincount(group,weights=pts[:,i])/count for i in range(3)],axis=1)
    delta=np.bincount(group,weights=dz)/count
    dist,near=cKDTree(node).query(vertices,k=8)
    weight=1/np.maximum(.045,dist)**2;weight/=weight.sum(axis=1,keepdims=True)
    corrected=vertices.copy()
    corrected*=1+(np.sum(weight*delta[near],axis=1)*.90 /vertices[:,2])[:,None]
    return corrected


def bake(verts,faces,uv,base,img,mask,K,folder):
    h,w=mask.shape;size=1536
    p=project(verts,K);screen,_,_=raster(p,verts[:,2],faces,h,w)
    uv_px=uv*(size-1)
    _,ids,b=raster(uv_px,np.ones(len(uv)),faces,size,size)
    atlas=cv2.resize(base,(size,size),interpolation=cv2.INTER_AREA).copy()
    y,x=np.where(ids>=0);tris=faces[ids[y,x]]
    xyz=np.einsum('ij,ijk->ik',b[y,x],verts[tris]);coords=project(xyz,K)
    sx=np.clip(np.rint(coords[:,0]).astype(int),0,w-1);sy=np.clip(np.rint(coords[:,1]).astype(int),0,h-1)
    normal=np.cross(verts[tris[:,1]]-verts[tris[:,0]],verts[tris[:,2]]-verts[tris[:,0]])
    normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1,keepdims=True))
    donor=mask[sy,sx] & (abs(screen[sy,sx]-xyz[:,2])<.032) & (normal[:,2]<-.08)
    src=img[sy,sx]/255
    linear=np.where(src<=.04045,src/12.92,((src+.055)/1.055)**2.4)
    irradiance=AMBIENT+SUN*np.maximum(0,normal@LIGHT)
    lin=np.clip(linear/irradiance[:,None],0,1)
    tint=np.uint8(255*np.where(lin<=.0031308,lin*12.92,1.055*lin**(1/2.4)-.055))
    # Bring the inferred back material into the shot's light/color balance.
    fallback=atlas[y[donor],x[donor]].astype(float)+3.
    gain=np.clip(np.median((tint[donor].astype(float)+3)/fallback,axis=0),.12,1.55)
    atlas=np.uint8(np.clip(atlas*gain,0,255))
    atlas[y[donor],x[donor]]=tint[donor]
    uv_mask=ids>=0
    _,nearest=distance_transform_edt(~uv_mask,return_indices=True)
    atlas=atlas[nearest[0],nearest[1]]
    Image.fromarray(atlas).save(folder/'registered-material.webp',quality=94)
    return atlas


def registered(model_path,source,mask,depth,K,folder):
    folder.mkdir(parents=True,exist_ok=True)
    model,faces,uv,paint=read_glb(model_path)
    med=float(np.median(depth[mask]))
    fit=fit_pose(model,faces,uv,paint,source,mask,K,med,folder)
    verts=align(fit,faces,uv,paint,source,mask,K)
    atlas=bake(verts,faces,uv,paint,source,mask,K,folder)
    preview,*_=visible_paint(verts,faces,uv,atlas,K,mask.shape)
    Image.fromarray(preview).save(folder/'registration-after.jpg')
    return dict(vertices=verts,faces=faces,uvs=uv,paint=atlas,centre=med)
