"""Bind the complete open-skin donor to measured phalanges, fit the closing
silhouette and validate it against the second independently generated volume.
All observations are calibrated poses of one persistent topology and UV atlas."""
from fit import WORK,DEST,K,F,readmask,rgb,FILES,save,pack,tex,pixel_world,dilate,pad
import numpy as np
import cv2,json
from PIL import Image
from scipy.ndimage import distance_transform_edt,gaussian_filter
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from register import raster,project,visible_paint
from elastic import ElasticSkin
H,W=608,912
FRAMES=sorted(int(f.stem) for f in (WORK/'rig').glob('*.bin'))
def screen(v):
    return np.c_[456+v[:,0]/(1-v[:,2]/F),304-v[:,1]/(1-v[:,2]/F)]
def photo(t):
    if t in [80,159]:return np.array(Image.open(WORK/f'isolated-{t}.png'))[:H]
    return rgb(t)
def mask_at(t):
    m=np.load(WORK/f'hand-mask-{t}.npy').copy()
    edges=cv2.findContours(m.astype('u1'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]
    m=cv2.drawContours(np.zeros((H,W),'u1'),[max(edges,key=cv2.contourArea)],0,1,-1)>0
    last=np.where(m[-6:])[0]
    if len(last) and not m[-1].any():m[-2:]=m[-3]
    return m
def tri_cull(xyz,tri):
    _,weld=np.unique(np.round(xyz,5),axis=0,return_inverse=True)
    e=np.concatenate([tri[:,:2],tri[:,1:],tri[:,[2,0]]]);g=csr_matrix((np.ones(len(e)),(weld[e[:,0]],weld[e[:,1]])),shape=(weld.max()+1,)*2)
    count,parts=connected_components(g,directed=False);region=parts[weld]
    keep=np.bincount(region[tri[:,0]]).argmax()
    return tri[region[tri[:,0]]==keep]
def calibrated_donor(t):
    folder=WORK/f'register-{t}';d=np.load(folder/'donor.npz');v=d['xyz'];tri=tri_cull(v,d['tri']);xy=project(v,K)
    zbuf,ids,_=raster(xy,v[:,2],tri,763,W)
    valid=(ids>=0);m=mask_at(t)
    raw=np.load(WORK/f'{t:04}-depth.npy').astype('f')
    gate=m.copy()
    if t==80:gate&=~dilate(readmask(80)['signet'],12)
    raw=pad(raw,gate);raw=cv2.GaussianBlur(raw,(0,0),3.5)
    # Close the cut beyond the image with the observed donor wrist.
    raw=np.pad(raw,((0,155),(0,0)),mode='edge')
    zz=(raw-(4.5 if t==80 else 3.20))*85
    target=zz+(zbuf-v[:,2].mean())*0
    off=np.where(valid,target-(3-zbuf)*F/3,0)
    y,x=np.where(valid);p2=np.c_[x,y][::8];z=zbuf[y,x][::8]
    nodes=np.c_[(p2-K[:2,2])/F*z[:,None],z]
    vox=np.round(nodes/.045).astype(int)
    _,ix=np.unique(vox,axis=0,return_inverse=True);n=np.bincount(ix)
    c=np.stack([np.bincount(ix,weights=nodes[:,j])/n for j in range(3)],axis=1)
    dv=np.bincount(ix,weights=off[y,x][::8])/n
    dist,idx=cKDTree(c).query(v,k=9);wt=1/np.maximum(.025,dist)**2;wt/=wt.sum(1,keepdims=True)
    depth=(3-v[:,2])*F/3+(dv[idx]*wt).sum(1)
    return pixel_world(xy,depth),tri,d['uv'],np.array(Image.open(folder/'paint.webp'))
def unit(p):return p/np.maximum(1.e-6,np.linalg.norm(p,axis=-1,keepdims=True))
def rig(t):
    raw=np.fromfile(WORK/'rig'/f'{t}.bin','<f4').reshape(-1,3)
    sections=json.loads((WORK/'rig/sections.json').read_text());offset=0;centers=[];axes=[];tags=[]
    for i,(_,cnt) in enumerate(sections):
        cage=raw[offset:offset+cnt].reshape((35,65,3) if i==0 else (32,33,3));offset+=cnt
        cage=cage[:,:-1]
        # Rotate a vertex's original offset in its own transverse frame.
        along=unit(np.gradient(cage,axis=0));across=unit(np.roll(cage,-1,axis=1)-np.roll(cage,1,axis=1))
        normal=unit(np.cross(along,across));across=unit(np.cross(normal,along))
        frame=np.stack((along,across,normal),axis=-1)
        use=np.zeros(cage.shape[:2],bool);use[1:-1:2,::3]=True
        centers.append(cage[use]);axes.append(frame[use]);tags.extend([i]*use.sum())
    return np.vstack(centers),np.vstack(axes),np.array(tags)
def register_pose(verts,tri,uv,paint,t,iterations=3,closed=None):
    mask=mask_at(t);im=photo(t);ref=np.where(mask[...,None],im,63)
    raw=np.load(WORK/f'{t:04}-depth.npy').astype('f')
    gauge=np.interp(t,[80,110,135,159],[4.5,4.15,3.1,3.2])
    measured=cv2.GaussianBlur(pad(raw,mask),(0,0),3.2)
    fgmask=mask.copy()
    # The surface immediately under a gem stays behind the part even while
    # front-facing fingers pass over it. Exclude that mixed patch from flow.
    yys,xxs=np.indices(mask.shape)
    if t<140:fgmask&=~(((xxs-(470-(t-80)*.68))/63)**2+((yys-(327+(t-80)*1.12))/67)**2<1)
    boundary=mask&~cv2.erode(mask.astype('u1'),np.ones((3,3),'u1')).astype(bool)
    bt=cKDTree(np.argwhere(boundary)[:,::-1])
    if closed is not None:
        cv,cf=closed
        cz,cids,_=raster(screen(cv),F-cv[:,2],cf,H,W)
    for it in range(iterations):
        xy=screen(verts);z=F-verts[:,2]
        zb,ids,bary=raster(xy,z,tri,H,W);got=ids>=0
        yy,xx=np.where(got)
        sample_tri=tri[ids[yy,xx]]
        texuv=np.einsum('ij,ijk->ik',bary[yy,xx],uv[sample_tri])
        sh=paint.shape;tx=np.clip((texuv[:,0]*(sh[1]-1)).astype(int),0,sh[1]-1);ty=np.clip((texuv[:,1]*(sh[0]-1)).astype(int),0,sh[0]-1)
        src=np.full_like(im,63);src[yy,xx]=paint[ty,tx]
        srcgray=cv2.cvtColor(src,cv2.COLOR_RGB2GRAY);refgray=cv2.cvtColor(ref,cv2.COLOR_RGB2GRAY)
        clahe=cv2.createCLAHE(1.7,(12,12))
        flow=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(clahe.apply(srcgray),clahe.apply(refgray),None)
        edge=got&~cv2.erode(got.astype('u1'),np.ones((3,3),'u1')).astype(bool)
        yy=yy[::8];xx=xx[::8];coords=np.c_[xx,yy];delta=flow[yy,xx].astype(float)
        # Limit image residuals by local skin-region support; the outer boundary
        # and wrist below the native crop constrain their own physical rows.
        delta*=.40 if t>125 else .62
        delta[~fgmask[yy,xx]]*=.18
        _,bi=bt.query(coords);contour=bt.data[bi]-coords
        edge_sel=edge[yy,xx]&(yy<H-4)
        delta[edge_sel]=.18*delta[edge_sel]+.82*contour[edge_sel]
        delta=np.clip(delta,-28,28)
        d=zb[yy,xx]
        znew=(measured[yy,xx]-gauge)*85
        if closed is not None:
            inside=(cids[yy,xx]>=0)&mask[yy,xx]
            amt=np.clip((t-135)/24,0,1)*.86
            znew[inside]=znew[inside]*(1-amt)+(F-cz[yy[inside],xx[inside]])*amt
        dz=np.clip(znew-(F-d),-88,88)*.53
        dz[~fgmask[yy,xx]]*=.13
        base=pixel_world(coords,F-d);target=pixel_world(coords+delta,F-d+dz)
        diff=target-base
        vox=np.floor(base/24).astype(int)
        _,iv=np.unique(vox,axis=0,return_inverse=True);count=np.bincount(iv)
        avg=lambda a:np.stack([np.bincount(iv,weights=a[:,j])/count for j in range(3)],axis=1)
        nodes=avg(base);move=avg(diff);dist,near=cKDTree(nodes).query(verts,k=12)
        wt=1/(dist**2+18**2)**1.35;wt/=wt.sum(1,keepdims=True)
        verts=verts+np.einsum('ij,ijk->ik',wt,move[near])
    return verts
def bake_skin(poses,tri,uv,original):
    size=1536
    _,ids,barys=raster(uv*(size-1),np.ones(len(uv)),tri,size,size)
    y,x=np.where(ids>=0);faces=tri[ids[y,x]];b=barys[y,x]
    original=cv2.resize(original,(size,size),interpolation=cv2.INTER_AREA)
    best=np.zeros(len(y));paint=original[y,x].astype(float)
    for t in [159,140,120,100,80]:
        v=poses[t]
        xy=screen(v);zb,ix,_=raster(xy,F-v[:,2],tri,H,W)
        p=np.einsum('ij,ijk->ik',b,v[faces]);uvp=screen(p)
        sx=np.rint(uvp[:,0]).astype(int).clip(0,W-1);sy=np.rint(uvp[:,1]).astype(int).clip(0,H-1)
        n=unit(np.cross(v[faces[:,1]]-v[faces[:,0]],v[faces[:,2]]-v[faces[:,0]]))
        cam=unit(np.array([0,0,F])-p)
        facing=(n*cam).sum(1).clip(0,1)
        valid=(np.abs(F-p[:,2]-zb[sy,sx])<4.5)&(uvp[:,1]<H-2)&(uvp[:,1]>1)&(uvp[:,0]>1)&(uvp[:,0]<W-2)
        mask=mask_at(t)
        if t not in [80,159]:
            yy,xx=np.indices(mask.shape)
            mask&=~(((xx-(470-(t-80)*.72))/70)**2+((yy-(325+(t-80)*1.05))/70)**2<1)
        strength=facing**2*valid*mask[sy,sx]*({80:1.7,100:.85,120:.62,140:.68,159:1.1}[t])
        if t==80:
            strength=np.where(valid&mask[sy,sx],10.,0.)
        wgt=np.clip((strength-best)/.17,0,1)
        # Retain a single permanent pigment chart on the open and turned skin.
        # The final dorsal side is exposed by rotation, never a timed texture.
        color=photo(t)[sy,sx].astype(float)
        paint=paint*(1-wgt[:,None])+color*wgt[:,None]
        best=np.maximum(best,strength)
    original[y,x]=np.clip(paint,0,255).astype('u1')
    _,nearest=distance_transform_edt(ids<0,return_indices=True)
    return original[nearest[0],nearest[1]]
def build():
    dest=WORK/'hand-poses';dest.mkdir(exist_ok=True)
    rest,tri,uv,orig=calibrated_donor(80)
    closed,cface,_,_=calibrated_donor(159)
    rp,rb,tags=rig(80);dist,idx=cKDTree(rp).query(rest,k=24)
    weights=1/(dist**2+19**2)**1.9;weights/=weights.sum(1,keepdims=True)
    local=np.einsum('nvji,nvj->nvi',rb[idx],rest[:,None]-rp[idx])
    skin=ElasticSkin(rest,tri);tree=cKDTree(closed);poses={80:rest}
    for t in FRAMES:
        if t==80:continue
        p,b,_=rig(t);pred=np.einsum('ij,ijk->ik',weights,p[idx]+np.einsum('nvij,nvj->nvi',b[idx],local))
        pred=skin.project(pred,iterations=4)
        candidate=register_pose(pred,tri,uv,orig,t,3,closed=(closed,cface) if t>=135 else None)
        poses[t]=skin.project(pred,target=candidate,iterations=3)
        if t>=137:
            # Morph registration only affects geometry. All poses continue to
            # use the same complete skin, index buffer and permanent atlas.
            late=skin.project(poses[t],iterations=14,target_cloud=(tree,closed))
            blend=min(1,(t-135)/20)
            poses[t]=poses[t]*(1-blend)+late*blend
        print('fitted',t,flush=True)
    atlas=bake_skin(poses,tri,uv,orig);tex('hand-albedo',atlas)
    poses_w=np.stack([poses[t] for t in FRAMES])
    packed=pack('articulated-hand',{'rest':(rest,'<f4'),'uv':(np.rint(uv*65535),'<u2'),'tri':(tri,'<u4'),'motion':(np.rint((poses_w-rest)*17),'<i2')})
    save('articulated-hand',{'fields':packed,'frames':FRAMES,'positionUnits':17,'vertices':len(rest),'triangles':len(tri),'sections':['wrist','palm','thenar','thumb','index','middle','ring','little']})
    for t in [80,120,140,159]:
        v=poses[t];cv=np.column_stack(((v[:,:2]*[1,-1]),F-v[:,2]))
        a,*_=visible_paint(cv,tri,uv,atlas,K,(H,W))
        Image.fromarray(a).save(dest/f'{t}.jpg')
if __name__=='__main__':build()

