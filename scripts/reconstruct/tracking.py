"""Calibrate camera and object-space deformation using the published split only."""
import cv2
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

cv2.setNumThreads(4)


def sample(field, xy):
    return cv2.remap(field, np.float32(xy[:,0:1]), np.float32(xy[:,1:2]),
                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(len(xy), -1)


def intrinsics(width, height, fov):
    focal = height / (2 * np.tan(np.radians(fov / 2)))
    return np.array([[focal,0,width/2],[0,focal,height/2],[0,0,1]], dtype=np.float64)


def unproject(xy, z, K):
    return np.column_stack([(xy - K[:2,2]) / np.diag(K)[:2] * z[:,None], z])


def estimate_depth(raw, low, high):
    # Monocular scale is indeterminate. Fix a common inverse-depth gauge per shot.
    return (1 / (.075 + np.clip((raw-low)/(high-low), -.04, 1.6)*.275)).astype(np.float32)


def flow_image(rgb):
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    return cv2.createCLAHE(clipLimit=1.6, tileGridSize=(8,8)).apply(gray)


def tracks(images, base, xy):
    gray = {k:flow_image(v) for k,v in images.items()}
    solver = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    sol = {base:(xy.copy(), np.ones(len(xy), bool))}
    for side in [sorted(k for k in images if k>base), sorted((k for k in images if k<base),reverse=True)]:
        a = base
        for b in side:
            # Forward-backward consistency rejects pixels that have been covered.
            old, valid = sol[a]
            forward = solver.calc(gray[a],gray[b],None)
            backward = solver.calc(gray[b],gray[a],None)
            nxt = old + sample(forward,old)
            closure = np.linalg.norm(nxt + sample(backward,nxt)-old,axis=1)
            h,w=gray[b].shape
            valid = valid & (closure<4) & (nxt[:,0]>=0) & (nxt[:,0]<w) & (nxt[:,1]>=0) & (nxt[:,1]<h)
            sol[b]=(nxt,valid)
            a=b
    return sol


def solve_camera(world, xy, known, K):
    ids = np.flatnonzero(known)[::2]
    if len(ids) < 12:
        raise ValueError("Too few static background tracks to recover camera")
    ok, rv,tv,inliers=cv2.solvePnPRansac(world[ids],xy[ids],K,None,iterationsCount=90,
                                        reprojectionError=2.0, flags=cv2.SOLVEPNP_EPNP)
    if not ok or len(inliers)<12:
        raise ValueError("Static camera fit failed")
    ix=ids[inliers.ravel()]
    rv,tv=cv2.solvePnPRefineLM(world[ix],xy[ix],K,None,rv,tv)
    return cv2.Rodrigues(rv)[0],tv.ravel(),ix


def solve_depth(source, target):
    # Calibrate each monocular estimate in inverse depth against static geometry.
    A=np.column_stack([source, np.ones(len(source))])
    ok=np.ones(len(source),bool)
    for _ in range(3):
        p=np.linalg.lstsq(A[ok],target[ok],rcond=None)[0]
        errors=np.abs(A@p-target)
        ok=errors<max(.002,np.percentile(errors,80))
    return p


def rigid(a,b):
    if len(a)<3:
        return np.eye(3), np.median(b-a,axis=0) if len(a) else np.zeros(3)
    ca,cb=np.median(a,axis=0),np.median(b,axis=0)
    u,_,vt=np.linalg.svd((a-ca).T@(b-cb))
    r=vt.T@u.T
    if np.linalg.det(r)<0:
        vt[-1]*=-1
        r=vt.T@u.T
    return r,np.median(b-a@r.T,axis=0)


def camera_and_tracks(images, depths, key, moving, K):
    h,w=moving.shape
    gy,gx=np.mgrid[2:h:5,2:w:5]
    xy=np.float32(np.stack([gx.ravel(),gy.ravel()],axis=-1))
    traced=tracks(images,key,xy)
    zref=sample(depths[key],xy)[:,0]
    world=unproject(xy,zref,K)
    static=moving[gy.ravel(),gx.ravel()]==0
    frames={}
    for k,(pixels,valid) in traced.items():
        if k==key:
            rot,trans,ids=np.eye(3),np.zeros(3),np.flatnonzero(static)
        else:
            rot,trans,ids=solve_camera(world,pixels,valid&static,K)
        expected=(world@rot.T+trans)[:,2]
        raw=sample(depths[k],pixels)[:,0]
        gain,bias=solve_depth(1/raw[ids],1/expected[ids])
        z=1/np.maximum(.04,gain/raw+bias)
        frames[k]={"rot":rot,"trans":trans,"pixels":pixels,"valid":valid,
                   "world":(unproject(pixels,z,K)-trans)@rot,"z":z}
    return xy,world,frames


def skeleton(vertices, xy, source, frames, mask, is_static, center_depth, k, labels=None, depth_reference=None):
    # A partition of metric rigid bones. Hidden surfaces receive the same skin weights.
    inside=sample(mask.astype(np.float32),xy)[:,0]>.8
    indices=np.flatnonzero(inside)
    if is_static or len(indices)<4:
        return None
    pts=source[indices].copy()
    # Suppress coarse monocular discontinuities at occluding contours.
    if labels is None:
        pts[:,2]=np.clip(pts[:,2],center_depth*.9,center_depth*1.1)
    category=labels[xy[indices,1].astype(int),xy[indices,0].astype(int)] if labels is not None else None
    nodes=[int(np.argmin(np.linalg.norm(pts-np.mean(pts,axis=0),axis=1)))]
    scale=np.quantile(np.linalg.norm(pts-pts[nodes[0]],axis=1),.9)
    if category is not None:
        for value in np.unique(category):
            group=np.flatnonzero(category==value)
            if len(group)<3:continue
            nodes.append(int(group[np.argmin(np.linalg.norm(pts[group]-pts[group].mean(0),axis=1))]))
    radius=max(.045,scale*.14) if labels is not None else max(.10,scale*.42)
    for _ in range(80 if labels is not None else 11):
        d=np.linalg.norm(pts[:,None]-pts[nodes],axis=2).min(axis=1)
        if d.max()<radius:
            break
        nodes.append(int(np.argmax(d)))
    node_categories=category[nodes] if category is not None else None
    nodes=pts[nodes]
    tree=cKDTree(nodes)
    _,near=tree.query(vertices,k=min(4,len(nodes)))
    near=near.reshape(len(vertices),-1)
    dist=np.linalg.norm(vertices[:,None]-nodes[near],axis=2)
    weights=1/np.maximum(.04,dist)**3
    weights/=weights.sum(axis=1,keepdims=True)
    keyframes=[]
    for t,f in sorted(frames.items()):
        visible=f["valid"][indices]
        observed=f["world"][indices].copy()
        # Depth tends to breathe frame-to-frame. Estimate a rigid depth offset rather than
        # independently driving visible vertices along their camera rays.
        depth_basis=source if depth_reference is None else depth_reference
        depth_motion=np.median((observed-depth_basis[indices])[visible,2]) if np.any(visible) else 0
        z=np.clip(depth_motion,-.18*center_depth,.18*center_depth)
        expected=source[indices]+[0,0,z]
        camera_z=(expected@f["rot"].T+f["trans"])[:,2]
        ray=(observed@f["rot"].T+f["trans"])/f["z"][indices,None]
        observed=((ray*camera_z[:,None])-f["trans"])@f["rot"]
        row=[]
        for n,node in enumerate(nodes):
            ds=np.linalg.norm(pts-node,axis=1)
            if category is not None:
                ds=ds+np.where(category==node_categories[n],0,.28)
            ids=np.flatnonzero(visible)
            ids=ids[np.argsort(ds[ids])[:max(12,min(80,len(ids)//3))]]
            r,tr=rigid(source[indices][ids],observed[ids])
            if category is not None and t!=k and len(ids)>=4:
                fixed=xy[indices][ids]
                target=f["pixels"][indices][ids]
                affine,_=cv2.estimateAffinePartial2D(fixed,target,method=cv2.RANSAC,ransacReprojThreshold=3.)
                theta=0. if affine is None else np.clip(np.arctan2(affine[1,0],affine[0,0]),-.7,.7)
                r=f["rot"].T@Rotation.from_euler("z",theta).as_matrix()
                tr=np.median(observed[ids]-source[indices][ids]@r.T,axis=0)
            if t==k:
                r,tr=np.eye(3),np.zeros(3)
            row.extend([*(r@node+tr-node),*Rotation.from_matrix(r).as_quat()])
        keyframes.append([t,*np.round(row,6)])
    return {"nodes":nodes,"near":near,"weights":weights,"keys":keyframes,"nodeLabels":node_categories}
