"""Segment a registered actor in its rest volume and keep detached inventory rigid."""
import cv2
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial.transform import Rotation
from tracking import unproject
from register import project


def identify(geometry,base_xy,source,labels,inside):
    vertices=geometry["vertices"]
    eligible=inside[base_xy[:,1].astype(int),base_xy[:,0].astype(int)]
    ref_label=labels[base_xy[:,1].astype(int),base_xy[:,0].astype(int)]
    eligible &= ref_label>0
    _,closest=cKDTree(source[eligible]).query(vertices)
    guess=ref_label[eligible][closest]
    # Preserve a hand in front of red fruit, and the red material on the invisible
    # return. Fit chromatic classes from the actual labelled, visible surface.
    paint=geometry["paint"];h,w=paint.shape[:2]
    uv=geometry["uvs"]
    col=paint[np.rint(uv[:,1]*(h-1)).astype(int).clip(0,h-1),np.rint(uv[:,0]*(w-1)).astype(int).clip(0,w-1)].astype(float)/255
    _,nearvert=cKDTree(vertices).query(source[eligible])
    subject=source[eligible]
    exemplar=np.column_stack([subject,col[nearvert]*.67])
    _,near=cKDTree(exemplar).query(np.column_stack([vertices,col*.67]),k=3)
    lab=ref_label[eligible][near]
    return np.where(lab[:,0]==lab[:,1],lab[:,0],np.where(lab[:,1]==lab[:,2],lab[:,1],lab[:,0]))


def fruit_faces(geometry, original, mask, K):
    verts=geometry["vertices"];uv=geometry["uvs"];faces=geometry["faces"]
    h,w=original.shape[:2]
    col=original[np.rint(uv[:,1]*(h-1)).astype(int).clip(0,h-1),np.rint(uv[:,0]*(w-1)).astype(int).clip(0,w-1)].astype(float)
    c=col[faces].mean(axis=1)
    points=verts[faces].mean(axis=1);screen=project(points,K)
    y,x=np.where(mask)
    box=(screen[:,0]>x.min()-15)&(screen[:,0]<x.max()+15)&(screen[:,1]>y.min()-15)&(screen[:,1]<y.max()+15)
    # The donor's neutral color remains independent of the warm mouth illumination.
    red=box&(c[:,0]>1.57*c[:,1]+3)&(c[:,0]>1.55*c[:,2]+3)
    if red.sum()<20: return red
    distance,_=cKDTree(points[red]).query(points)
    center=np.median(points[red],axis=0)
    scale=np.maximum(.05,np.percentile(np.abs(points[red]-center),94,axis=0))
    radial=np.linalg.norm((points-center)/scale,axis=1)
    body=box & ((red | ((distance<.091)&(radial<1.55)&(c[:,0]>c[:,1]*.94))) |
                ((distance<.052)&(radial<1.45)))
    # A fruit may touch a finger in the reconstructed donor. Discard detached
    # islands that a chromatic classifier alone could mistake for red berry skin.
    _,weld=np.unique(np.round(verts,6),axis=0,return_inverse=True)
    vf=weld[faces];edge=np.concatenate([vf[:,[0,1]],vf[:,[1,2]],vf[:,[2,0]]])
    edge.sort(axis=1);src=np.tile(np.arange(len(faces)),3)
    order=np.lexsort((edge[:,1],edge[:,0]));edge=edge[order];src=src[order]
    conn=(edge[1:]==edge[:-1]).all(axis=1)
    a=src[:-1][conn];b=src[1:][conn]
    ab=body[a]&body[b];g=coo_matrix((np.ones(ab.sum()),(a[ab],b[ab])),shape=(len(faces),len(faces))).tocsr()
    _,groups=connected_components(g,directed=False)
    winner=np.bincount(groups[red]).argmax()
    return body & (groups==winner)


def rigid_section(skin,group,other,verts,face,uv,xy,rest,frames,K,mask,key):
    if not group.any():return verts,face,uv,0
    node=verts[np.unique(face[group])].mean(0)
    node_index=len(skin['nodes'])
    skin['nodes']=np.vstack([skin['nodes'],node])
    select=mask[xy[:,1].astype(int),xy[:,0].astype(int)]
    for row,(t,f) in zip(skin['keys'],sorted(frames.items())):
        use=select&f['valid']
        tr=np.zeros(3);r=np.eye(3)
        if t!=key and use.sum()>=4:
            A,_=cv2.estimateAffinePartial2D(xy[use],f['pixels'][use],method=cv2.RANSAC,ransacReprojThreshold=3.0)
            if A is not None:
                scale=np.clip(np.linalg.norm(A[:,:2],axis=0).mean(),.83,1.18)
                theta=np.arctan2(A[1,0],A[0,0])
                screen=project(node[None,:],K)@A[:,:2].T+A[:,2]
                target=(unproject(screen,np.array([node[2]/scale]),K)-f['trans'])@f['rot']
                tr=target[0]-node
                r=f['rot'].T@Rotation.from_euler('z',theta).as_matrix()
        row.extend([*tr,*Rotation.from_matrix(r).as_quat()])
    # Separate the weld at the contact seam. Every triangle on the rigid side has
    # identical transforms, regardless of how close a deforming finger comes.
    freed,remap=np.unique(face[group],return_inverse=True)
    face=face.copy();face[group]=len(verts)+remap.reshape(-1,3)
    near=np.zeros((len(freed),skin['near'].shape[1]),dtype=np.int64)
    weights=np.zeros_like(near,dtype=float);near[:,0]=node_index;weights[:,0]=1
    skin['near']=np.vstack([skin['near'],near])
    skin['weights']=np.vstack([skin['weights'],weights])
    return np.vstack([verts,verts[freed]]),face,np.vstack([uv,uv[freed]]),len(freed)
