"""Regularize anatomical skin deformation and fit the exterior closed-fist donor."""
import numpy as np
from scipy.sparse import coo_matrix,diags,eye
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
class ElasticSkin:
    def __init__(self,rest,faces):
        _,u,inv=np.unique(np.round(rest,4),axis=0,return_index=True,return_inverse=True)
        self.u=u;self.inv=inv;self.rest=rest[u]
        tri=inv[faces]
        pairs=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[0,2]]]);pairs=np.unique(np.sort(pairs,axis=1),axis=0)
        pairs=pairs[pairs[:,0]!=pairs[:,1]];self.edges=pairs;a,b=pairs.T
        count=len(u);self.n=count
        dist=np.linalg.norm(self.rest[a]-self.rest[b],axis=1)
        w=np.clip(8/np.maximum(dist,.6),.2,7)
        self.w=w;deg=np.bincount(a,weights=w,minlength=count)+np.bincount(b,weights=w,minlength=count)
        self.anchor=np.maximum(2,deg)*.055
        self.solver=splu((diags(deg+self.anchor)-coo_matrix((np.r_[w,w],(np.r_[a,b],np.r_[b,a])),shape=(count,count))).tocsc())
    def project(self,start,target=None,iterations=5,target_cloud=None):
        source=self.rest;a,b=self.edges.T;w=self.w
        pe=source[a]-source[b];goal=start[self.u].copy();x=goal.copy()
        if target is not None:goal=target[self.u].copy()
        for i in range(iterations):
            qe=x[a]-x[b];cov=np.empty((len(x),3,3))
            for r in range(3):
                for c in range(3):
                    v=w*qe[:,r]*pe[:,c]
                    cov[:,r,c]=np.bincount(a,weights=v,minlength=self.n)+np.bincount(b,weights=v,minlength=self.n)
            U,_,V=np.linalg.svd(cov)
            R=U@V;bad=np.linalg.det(R)<0;U[bad,:,-1]*=-1;R=U@V
            e=np.einsum('nij,nj->ni',(R[a]+R[b])*.5,pe)*w[:,None]
            rhs=np.stack([np.bincount(a,weights=e[:,c],minlength=self.n)-np.bincount(b,weights=e[:,c],minlength=self.n) for c in range(3)],axis=1)
            pull=goal
            if target_cloud is not None:
                tree,points=target_cloud
                distance,ix=tree.query(x,k=6)
                weight=1/(distance**2+8**2);weight/=weight.sum(1,keepdims=True)
                closest=np.einsum('ij,ijk->ik',weight,points[ix])
                # Encourage donor coverage in both directions. A one-sided
                # projection can bunch all template vertices onto a single pad.
                backd,back=cKDTree(x).query(points)
                counts=np.bincount(back,minlength=self.n);valid=counts>0
                cover=closest.copy()
                for c in range(3):cover[valid,c]=np.bincount(back,weights=points[:,c],minlength=self.n)[valid]/counts[valid]
                pull=.16*goal+.49*closest+.35*cover
            x=self.solver.solve(rhs+self.anchor[:,None]*pull)
        return x[self.inv]
