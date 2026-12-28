"""Closed surfaces of revolution fitted to stable component sections."""
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt,gaussian_filter1d
from tracking import unproject
from surfaces import LIGHT, AMBIENT, SUN


def lathe(mask,rgb,depth,K,style):
    ys,xs=np.nonzero(mask)
    if len(xs)<15:return None
    y0,y1=int(ys.min()),int(ys.max())
    very_tall=style in ("trunk","log")
    if very_tall and y0<=5:y0-=int(mask.shape[0]*.5)
    if style=="log" and y1>=mask.shape[0]-6:y1+=int(mask.shape[0]*.5)
    yy=np.arange(y0,y1+1)
    left=[];right=[];rows=[]
    for y in np.unique(ys):
        x=np.flatnonzero(mask[y])
        if len(x)<3:continue
        rows.append(y);left.append(x[0]);right.append(x[-1])
    if len(rows)<3:return None
    lo=gaussian_filter1d(np.interp(yy,rows,left),2)
    hi=gaussian_filter1d(np.interp(yy,rows,right),2)
    cx=(lo+hi)/2;radius=np.maximum(.8,(hi-lo)/2)
    if very_tall:
        # A trunk is continuous behind nearby foliage; bridge occluded cross sections.
        span=max(3,len(yy)//12*2+1)
        radius=cv2.morphologyEx(radius.astype('f')[:,None],cv2.MORPH_CLOSE,np.ones((span,1),'u1')).ravel()
        radius=gaussian_filter1d(radius,7)
        cx=gaussian_filter1d(cx,10)
    elif style in ("berry","eye","head","shell","cap"):
        # Smooth localized contact cutouts along the section without baking fingers into fruit.
        span=max(3,len(yy)//9*2+1)
        radius=cv2.morphologyEx(radius.astype('f')[:,None],cv2.MORPH_CLOSE,np.ones((span,1),'u1')).ravel()
        cx=gaussian_filter1d(cx,2)
    if not very_tall:
        original=radius.copy()
        a=max(2,min(12,len(yy)//12))
        taper=np.sqrt(np.maximum(0,1-np.linspace(1,0,a)**2))
        radius[:a]*=taper;radius[-a:]*=taper[::-1]
        radius=np.maximum(.1,radius)
    med=np.median(depth[mask])
    rz_scale={"berry":.90,"eye":.86,"head":.80,"trunk":.94,"shell":.65,"cap":.8}.get(style,.8)
    depth_center=med+np.percentile(radius,70)*med/K[0,0]*rz_scale*.72
    if style=="log":depth_center=med*1.225;rz_scale=2.65
    def points(u,v):
        y=y0+v*(y1-y0)
        j=np.clip(np.rint(y-y0).astype(int),0,len(yy)-1)
        ang=u*2*np.pi-np.pi
        x=cx[j]+radius[j]*np.sin(ang)
        z=depth_center-radius[j]*med/K[0,0]*rz_scale*np.cos(ang)
        xy=np.stack([x,y],axis=-1)
        return unproject(xy.reshape(-1,2),z.ravel(),K).reshape((*u.shape,3)),xy,ang
    rows=max(18,min(100,round((y1-y0)/3)))
    nv,nu=rows,72
    v,u=np.mgrid[0:1:complex(nv),0:1:complex(nu)]
    surf,_,_=points(u,v)
    jj,ii=np.mgrid[:nv-1,:nu-1];a=(jj*nu+ii).ravel();b=a+nu
    tri=np.vstack([np.stack([a,b,a+1],axis=1),np.stack([a+1,b,b+1],axis=1)])
    # Pole rings collapse to closed disks centered in the measured section.
    at=surf.reshape(-1,3)
    top=at[:nu].mean(0);bottom=at[-nu:].mean(0)
    ti=len(at);bi=ti+1
    ends=np.arange(nu-1)
    tri=np.vstack([tri,np.stack([ends,ends+1,np.full_like(ends,ti)],axis=1),
                   np.stack([ends+(nv-1)*nu+1,ends+(nv-1)*nu,np.full_like(ends,bi)],axis=1)])
    # Each sample is a point on a 360-degree material chart. Observed paint is
    # confined to its owning region; the back hemisphere uses inferred material.
    tw=max(128,min(1024,round(np.percentile(radius,95)*np.pi*2)))
    th=max(64,min(2048 if style=="log" else 768,round(y1-y0)))
    av,au=np.mgrid[0:1:complex(th),0:1:complex(tw)]
    xyz,texxy,angle=points(au,av)
    x=np.clip(np.rint(texxy[:,:,0]).astype(int),0,mask.shape[1]-1)
    y=np.clip(np.rint(texxy[:,:,1]).astype(int),0,mask.shape[0]-1)
    if very_tall:
        # Continue bark and moss along the physical axis with repeated material. Sampling
        # the last texel would create a visible stripe around the extended cylinder.
        native_y=texxy[:,:,1]
        extent=max(2,mask.shape[0]-1)
        folded=extent-np.abs((native_y%(2*extent))-extent)
        shift=(native_y<0)|(native_y>extent)
        sampled=np.clip(np.rint(folded-y0).astype(int),0,len(yy)-1)
        x[shift]=np.rint((cx[sampled]+radius[sampled]*np.sin(angle))[shift]).astype(int).clip(0,mask.shape[1]-1)
        y[shift]=np.rint(folded[shift]).astype(int)
    source=mask.copy()
    if style=="berry":
        source &= rgb[:,:,0]>rgb[:,:,1]*1.17
    _,nearest=distance_transform_edt(~source,return_indices=True)
    sy=nearest[0,y,x];sx=nearest[1,y,x]
    color=rgb[sy,sx].astype('f')/255
    # Synthesize missing fruit paint from the opposite, observed side of that row.
    if style=="berry":
        missing=~source[y,x]
        mid=cx[np.clip(y-y0,0,len(yy)-1)]
        mx=np.rint(2*mid-x).astype(int).clip(0,mask.shape[1]-1)
        valid=missing&source[y,mx]
        color[valid]=rgb[y[valid],mx[valid]]/255
    dx=np.gradient(xyz,axis=1);dy=np.gradient(xyz,axis=0)
    normal=np.cross(dy,dx); normal/=np.maximum(1e-8,np.linalg.norm(normal,axis=2,keepdims=True))
    face_light=AMBIENT+SUN*np.maximum(0,normal@LIGHT)
    linear=np.where(color<=.04045,color/12.92,((color+.055)/1.055)**2.4)
    linear=np.clip(linear/face_light[:,:,None],0,1)
    paint=np.uint8(np.clip((np.where(linear<=.0031308,linear*12.92,1.055*linear**(1/2.4)-.055))*255,0,255))
    if style=="log":
        # Grazing and concealed bark use rectified, repeating material strips. The
        # calibrated front chart blends into them before optical foreshortening
        # collapses a whole circumferential band into one row of source pixels.
        axial=np.rint(np.clip(y,0,mask.shape[0]-1)).astype(int)
        row_idx=np.clip(axial-y0,0,len(yy)-1)
        offset=.5+.5*np.sin(angle*7.1+np.sin(axial*.012)*.48)
        moss_mix=np.clip((-np.sin(angle)-.18)*1.75,0,1)
        frac_bark=.09+.68*offset
        frac_moss=-.88+.52*offset
        frac=frac_bark*(1-moss_mix)+frac_moss*moss_mix
        strip_x=np.rint(cx[row_idx]+radius[row_idx]*frac).astype(int).clip(0,mask.shape[1]-1)
        wrap=rgb[axial,strip_x].astype(float)
        blend=np.clip((.63-np.cos(angle))/.48,0,1)
        paint=np.uint8((1-blend[:,:,None])*paint+blend[:,:,None]*wrap)
    if style in ('eye','head'):
        # Unknown rear skin is pigmented, with no replicated mouth or pupils.
        green=mask &(rgb[:,:,1]>=rgb[:,:,0]) &(rgb[:,:,1]>rgb[:,:,2])
        if np.any(green):pigment=np.median(rgb[green],axis=0)
        else:pigment=np.median(rgb[mask],axis=0)
        blend=np.clip(-np.cos(angle)*3,0,1)[:,:,None]
        paint=np.uint8(paint*(1-blend)+pigment*blend)
    return dict(vertices=np.vstack([at,top,bottom]),uvs=np.vstack([np.stack([u,v],axis=-1).reshape(-1,2),[.5,0],[.5,1]]),
                faces=tri,paint=paint,centre=med)

