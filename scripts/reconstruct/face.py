"""Editable face controls, including a volumetric upper lid and fitted lower lip seam."""
import cv2
import numpy as np
from tracking import unproject
from scipy.ndimage import distance_transform_edt


def eyelid(mask,rgb,depth,K,offset):
    ys,xs=np.nonzero(mask)
    lo=np.array([xs.min(),ys.min()]);hi=np.array([xs.max(),ys.max()])
    ctr=(lo+hi)/2;rad=(hi-lo)/2
    ref=float(np.median(depth[mask]));zc=ref+rad[0]*ref/K[0,0]*.60+offset
    rows,columns=16,65
    v,u=np.mgrid[0:1:complex(rows),0:1:complex(columns)]
    longitude=(u-.5)*2*np.pi
    def cap(closed):
        # The rear rim follows the eye socket, while the front edge sweeps down the globe.
        limit=np.radians(45+closed*86+np.maximum(-np.cos(longitude),0)*(70-closed*55))
        polar=v*limit
        x=ctr[0]+np.sin(longitude)*np.sin(polar)*rad[0]*1.015
        y=ctr[1]-np.cos(polar)*rad[1]*1.015
        z=zc-np.cos(longitude)*np.sin(polar)*rad[0]*ref/K[0,0]*.92-.014
        return unproject(np.stack([x,y],axis=-1).reshape(-1,2),z.ravel(),K)
    base=cap(0);closed=cap(1)
    j,i=np.mgrid[:rows-1,:columns-1];a=(j*columns+i).ravel();b=a+columns
    faces=np.vstack([np.stack([a,b,a+1],axis=1),np.stack([a+1,b,b+1],axis=1)])
    green=mask&(rgb[:,:,1]>rgb[:,:,0])&(rgb[:,:,1].astype(float)>rgb[:,:,2]*.87)
    if not green.any():green=mask
    pixels=rgb[green]
    med=np.median(pixels,axis=0)
    rng=np.random.default_rng(524)
    paint=np.uint8(np.clip(med+rng.normal(0,2.2,(48,96,1)),0,255))
    return dict(vertices=base,closed=closed,uvs=np.stack((u,v),axis=-1).reshape(-1,2),faces=faces,paint=paint,centre=ref)


def split_jaw(head,curve):
    h,w=head.shape
    xx=np.arange(w)
    line=np.interp(xx,*np.array(curve).T)
    yy=np.arange(h)[:,None]
    low=head&(yy>=line)
    upper=head&~low
    return upper,low


def cavity(mask,rgb,depth,K):
    ys,xs=np.nonzero(mask)
    lo=np.array([xs.min(),ys.min()]);hi=np.array([xs.max(),ys.max()])
    centre=(lo+hi)*.5;rad=(hi-lo)*.5
    centre[1]=lo[1]+rad[1]*.19
    v,u=np.mgrid[0:np.pi:18j,0:np.pi*2:48j]
    x=centre[0]+rad[0]*.95*np.sin(v)*np.sin(u)
    y=centre[1]+rad[1]*.58*np.cos(v)
    d=float(np.median(depth[mask]))+.10-.12*np.cos(u)*np.sin(v)
    verts=unproject(np.stack([x,y],axis=-1).reshape(-1,2),d.ravel(),K)
    j,i=np.mgrid[:17,:47];a=(j*48+i).ravel();b=a+48
    faces=np.vstack([np.stack([a,a+1,b],axis=1),np.stack([a+1,b+1,b],axis=1)])
    return dict(vertices=verts,uvs=np.stack([u/(2*np.pi),v/np.pi],axis=-1).reshape(-1,2),
                faces=faces,paint=np.full((8,8,3),[25,11,8],dtype='u1'),centre=float(np.median(depth[mask])))


def jaw_motion(vertices,K,curve,mask,amplitude):
    from register import project
    p=project(vertices,K)
    xx,yy=p.T
    xp,yp=np.array(curve).T
    seam=np.interp(xx,xp,yp)
    h,w=mask.shape
    x=np.rint(xx).astype(int).clip(0,w-1);y=np.rint(yy).astype(int).clip(0,h-1)
    expanded=cv2.dilate(mask.astype('u1'),np.ones((17,17),'u1')).astype(bool)
    # Preserve a fixed posterior hinge and the measured chin. Displacement has a
    # smooth falloff on both sides of the actual lip crease.
    distal=np.clip((xx-xp[1])/(xp[-1]-xp[1]),0,1)
    hweight=np.sin(np.pi*np.clip((xx-xp[1])/(xp[-1]-xp[1]),0,1))**.62
    lip=yy-seam
    side=np.tanh(lip/1.8)
    fall=np.exp(-np.maximum(0,abs(lip)-2)/17)
    delta=amplitude*(.26+.74*distal)*hweight*side*fall*expanded[y,x]
    moved=vertices.copy()
    moved[:,1]+=delta*vertices[:,2]/K[1,1]
    return moved


def mouth_lining(depth,K,curve,amplitude,mask):
    xp,yp=np.array(curve).T
    # An inset oral vault with a raised lower rim and a rounded rear wall.
    v,u=np.mgrid[-1:1:11j,0:1:49j]
    x=xp[1]+u*(xp[-1]-xp[1])
    y=np.interp(x,xp,yp)
    rim=np.sin(np.pi*u)**.68
    xi=np.rint(x).astype(int);yi=np.rint(y).astype(int)
    z=depth[yi,xi].copy()
    finite=np.isfinite(z)&(z<100)
    if not finite.all():
        _,nearest=distance_transform_edt(~finite,return_indices=True)
        z=z[nearest[0],nearest[1]]
    z=z-.018+.006*(1-v*v)
    verts=unproject(np.stack([x,y+v*.12*rim],axis=-1).reshape(-1,2),z.ravel(),K)
    opened=unproject(np.stack([x,y+v*amplitude*(.25+.75*u)*rim*.77],axis=-1).reshape(-1,2),z.ravel(),K)
    throat=verts.copy();throat[:,2]+=.032
    back=opened.copy();back[:,2]+=.032
    nv,nu=v.shape;j,i=np.mgrid[:nv-1,:nu-1];a=(j*nu+i).ravel();b=a+nu
    front=np.vstack([np.stack([a,b,a+1],axis=1),np.stack([a+1,b,b+1],axis=1)])
    n=len(verts);ids=np.arange(n).reshape(v.shape)
    loop=np.concatenate([ids[0],ids[1:,-1],ids[-1,-2::-1],ids[-2:0:-1,0]])
    end=np.roll(loop,-1)
    tri=np.vstack([front,front[:,::-1]+n,np.stack([loop,end,end+n],axis=1),np.stack([loop,end+n,loop+n],axis=1)])
    uv=np.stack([u,(v+1)/2],axis=-1).reshape(-1,2)
    ytex=np.linspace(-1,1,32)[:,None];xtex=np.linspace(0,1,96)[None,:]
    tongue=np.exp(-((xtex-.68)/.22)**2-((ytex-.68)/.35)**2)
    paint=np.uint8(np.array([19,7,6])[None,None,:]+tongue[:,:,None]*[110,33,19])
    return dict(vertices=np.vstack([verts,throat]),closed=np.vstack([opened,back]),faces=tri,uvs=np.vstack([uv,uv]),paint=paint,centre=float(np.median(z)))
