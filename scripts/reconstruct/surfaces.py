"""Construct manifold component shells, permanent object-space paint and inferred hidden surfaces."""
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import Delaunay
from tracking import unproject, sample

LIGHT = np.array([-.33,-.59,-.74])
LIGHT /= np.linalg.norm(LIGHT)
AMBIENT = .68
SUN = .48


def chart(rgb, mask, xy, triangles, irradiance):
    x,y,w,h=cv2.boundingRect(mask.astype(np.uint8))
    x0,y0=max(0,x-3),max(0,y-3)
    x1,y1=min(rgb.shape[1],x+w+3),min(rgb.shape[0],y+h+3)
    crop=rgb[y0:y1,x0:x1].copy()
    inside=mask[y0:y1,x0:x1].astype(bool)
    # Rasterize and de-light the front chart in linear RGB under the fitted key.
    # A color chart stops at the component silhouette; exterior padding is nearest-island color.
    amount=np.ones(inside.shape,np.float32)
    texxy=xy-[x0,y0]
    for tri in triangles:
        cv2.fillConvexPoly(amount,np.rint(texxy[tri]).astype(np.int32),float(irradiance[tri].mean()))
    amount=cv2.GaussianBlur(amount,(5,5),1.0)
    color=crop.astype(np.float32)/255
    linear=np.where(color<=.04045,color/12.92,((color+.055)/1.055)**2.4)
    linear=np.minimum(1,linear/np.maximum(.25,amount[...,None]))
    corrected=np.where(linear<=.0031308,12.92*linear,1.055*linear**(1/2.4)-.055)
    crop=np.uint8(np.clip(corrected*255+.5,0,255))
    _,nearest=distance_transform_edt(~inside,return_indices=True)
    crop=crop[nearest[0],nearest[1]]
    uv=(texxy+.5)/[crop.shape[1],crop.shape[0]]
    return crop,uv


def shell(mask, rgb, depth, K, kind, thickness, spacing):
    contours,_=cv2.findContours(mask.astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
    loops=[]
    for contour in contours:
        count=len(contour)
        if count>=8:
            step=max(1,min(3,spacing//2))
            loops.append(contour[::step,0,:])
    if not loops:
        return None
    h,w=mask.shape
    gy,gx=np.mgrid[1:h:spacing,1:w:spacing]
    inside=mask[gy,gx]
    pts=np.unique(np.vstack([*loops,np.column_stack([gx[inside],gy[inside]])]),axis=0)
    if len(pts)<4 or np.ptp(pts,axis=0).min()==0:
        return None
    tri=Delaunay(pts).simplices
    keep=np.ones(len(tri),bool)
    for bary in ([1/3,1/3,1/3],[.5,.5,0],[0,.5,.5],[.5,0,.5]):
        edge=np.rint(np.einsum('ijk,j->ik',pts[tri],bary)).astype(int)
        keep &= mask[edge[:,1],edge[:,0]]
    tri=tri[keep]
    if not len(tri):
        return None
    used,tri=np.unique(tri,return_inverse=True)
    tri=tri.reshape(-1,3)
    xy=pts[used]
    d_inside=cv2.distanceTransform(mask.astype(np.uint8),cv2.DIST_L2,5)
    area=mask.sum()
    centre=np.median(depth[mask])
    if kind=="environment":
        front=sample(depth,xy)[:,0]
    else:
        # A rounded cross section turns behind the visible contour. The monocular cue fits
        # the local relief; clamping removes mixed foreground/background samples at the seam.
        zz=depth[mask & (d_inside>=min(3,d_inside.max()*.4))]
        lo,hi=np.percentile(zz,[7,93])
        # Extend only the interior depth estimate to the contour. Monocular predictors
        # commonly blend background and subject across a two-to-five pixel band.
        core=mask & (d_inside>min(4,.4*d_inside.max()))
        _,nearest=distance_transform_edt(~core,return_indices=True)
        clean=np.clip(depth[nearest[0],nearest[1]],lo,hi)
        z_surface=sample(cv2.GaussianBlur(clean,(0,0),2.8),xy)[:,0]
        r=min(1.5,np.sqrt(area/np.pi)*centre/K[0,0])
        d=d_inside[xy[:,1],xy[:,0]]/max(1,np.percentile(d_inside[mask],98))
        bulge=np.sqrt(1-(1-np.clip(d,0,1))**2)
        front=.38*z_surface+.62*centre+(1-bulge)*r*.33
    front=np.float32(front)
    vertices=unproject(xy,front,K)
    # Reuse canonical vertex order at each boundary, including apertures. Edges of
    # incident triangles give oriented loops and therefore a watertight front/rear join.
    edges=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
    _,inverse,counts=np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True,return_counts=True)
    border=edges[counts[inverse]==1]
    delta=thickness*np.sqrt(area/np.pi)*centre/K[0,0]
    if kind=="environment":
        delta=min(2,max(.12,delta))
    distance=d_inside[xy[:,1],xy[:,0]]
    roundness=np.sqrt(np.clip(distance/max(1,np.percentile(distance,95)),0,1))
    n=len(xy);a,b=border.T
    # Round the return behind the contour and taper it toward the opposite pole.
    # All points on the join lie on the viewing ray through the fitted outline.
    # This preserves the directed silhouette, including objects far off optical axis.
    rear_z=front+max(.018,delta)*(.22+1.35*roundness)
    centre_xy=xy.mean(axis=0)
    shrink=.12 if kind=="object" and thickness>.55 else .0
    rear_xy=centre_xy+(xy-centre_xy)*(1-shrink)
    rear=unproject(rear_xy,rear_z,K)
    edge_nodes,rim=np.unique(border,return_inverse=True)
    rim=rim.reshape(-1,2); c,e=rim.T
    edge_front=vertices[edge_nodes]
    roll_z=front[edge_nodes]+max(.015,delta)*.16
    roll_xy=centre_xy+(xy[edge_nodes]-centre_xy)*(1-shrink*.22)
    rolled=unproject(roll_xy,roll_z,K)
    front_wall=2*n; mid_wall=front_wall+len(edge_nodes); back_wall=mid_wall+len(edge_nodes)
    faces=np.vstack([tri[:,::-1],tri+n,
                     np.column_stack([c+front_wall,e+front_wall,e+mid_wall]),
                     np.column_stack([c+front_wall,e+mid_wall,c+mid_wall]),
                     np.column_stack([c+mid_wall,e+mid_wall,e+back_wall]),
                     np.column_stack([c+mid_wall,e+back_wall,c+back_wall])])
    allv=np.vstack([vertices,rear,edge_front,rolled,rear[edge_nodes]])
    normals=np.zeros_like(allv)
    surface=allv[faces]
    face_n=np.cross(surface[:,1]-surface[:,0],surface[:,2]-surface[:,0])
    for corner in range(3):
        np.add.at(normals,faces[:,corner],face_n)
    normals/=np.maximum(1e-9,np.linalg.norm(normals,axis=1))[:,None]
    shade=AMBIENT+SUN*np.maximum(0,normals[:n]@LIGHT)
    paint,uv=chart(rgb,mask,xy,tri,shade)
    if kind=="environment":
        # The landscape is the upper surface of the surrounding earth. A vertical lip
        # along the source crop would leave a stripe in lateral inspection views.
        return dict(vertices=vertices,uvs=uv,faces=tri[:,::-1],paint=paint,centre=centre)
    # Broad, unmarked back paint varies by local surface color. The circumferential
    # band retains the material edge color and smooths toward that inferred finish.
    median=np.median(paint.reshape(-1,3),axis=0)
    back=cv2.GaussianBlur(paint,(0,0),max(2,min(paint.shape[:2])*.11))
    back=np.uint8(.42*back+.58*median)
    # Vertical object-space atlas holds front and back islands.
    atlas=np.concatenate([paint,back],axis=0)
    rim_uv=uv[edge_nodes]*[1,.5]
    uvs=np.vstack([uv*[1,.5],uv*[1,.5]+[0,.5],rim_uv,rim_uv,rim_uv])
    return dict(vertices=allv,uvs=uvs,faces=faces,paint=atlas,centre=centre)


def fill_static(rgb,depth,removed):
    """Complete surfaces behind actors with neighboring material from the same height."""
    h,w=removed.shape
    yy,xx=np.mgrid[:h,:w]
    # Choose left/right observations within each depth stratum, retaining high-frequency
    # detail in the filled region rather than blurring across the occlusion.
    known=~removed
    left=np.maximum.accumulate(np.where(known,xx,-w),axis=1)
    right=np.minimum.accumulate(np.where(known,xx,2*w)[:,::-1],axis=1)[:,::-1]
    width=np.maximum(1,right-left)
    blend=np.clip((xx-left)/width,0,1).astype(np.float32)
    # C1 crossfade between horizontally sampled material patches avoids a seam at
    # the medial axis of the occluded region. Edges use the available side alone.
    blend=blend*blend*(3-2*blend)
    blend[left<0]=1;blend[right>=w]=0
    _,nearest=distance_transform_edt(removed,return_indices=True)
    colors=[];depths=[]
    for side in (2*left-xx,2*right-xx):
        sx=side.clip(0,w-1)
        sy=yy.copy()
        invalid=removed[sy,sx]
        sy[invalid]=nearest[0][invalid];sx[invalid]=nearest[1][invalid]
        colors.append(rgb[sy,sx]);depths.append(depth[sy,sx])
    fill=np.uint8((1-blend[...,None])*colors[0]+blend[...,None]*colors[1])
    z=(1-blend)*depths[0]+blend*depths[1]
    fill[known]=rgb[known];z[known]=depth[known]
    return fill,z.astype(np.float32)
