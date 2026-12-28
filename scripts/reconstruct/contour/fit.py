"""Build permanent material charts, basalt topology and rigid camera measurements from released Contour views."""
from pathlib import Path
import json
import sys
import os
import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, median_filter
from scipy.spatial import Delaunay
from scipy.spatial.transform import Rotation

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from paths import CACHE,ROOT,observations

WORK=CACHE/'contour'
DEST=ROOT/'portfolio/realtime/data/contour'
FILES=observations('contour')
F=1450.
K=np.float64([[F,0,456],[0,F,304],[0,0,1]])
def rgb(i): return np.array(Image.open(FILES[i]).convert('RGB'))
def tex(name,a): Image.fromarray(a.astype('uint8')).save(DEST/(name+'.webp'),quality=94,method=6)
def save(name,obj): (DEST/(name+'.json')).write_text(json.dumps(obj,separators=(',',':'), allow_nan=False,default=float))
def readmask(i): return dict(np.load(WORK/f'{i:04}-masks.npz'))
def clean(a,hole):
    import onnxruntime as ort
    if not hasattr(clean,'model'):
        options=ort.SessionOptions();options.intra_op_num_threads=4;options.log_severity_level=3
        model=Path(os.environ.get('ATELIER_INPAINT_MODEL',CACHE/'reconstruction/models/lama.onnx'))
        clean.model=ort.InferenceSession(str(model),sess_options=options,providers=['CPUExecutionProvider'])
    warp=lambda x:cv2.resize(x,(512,512),interpolation=cv2.INTER_AREA)
    feed={'image':warp(a).astype('f').transpose(2,0,1)[None]/255,'mask':(warp(hole.astype('f'))>.15).astype('f')[None,None]}
    out=clean.model.run(None,feed)[0][0].transpose(1,2,0)
    out=cv2.resize(np.clip(out,0,255).astype('u1'),(a.shape[1],a.shape[0]),interpolation=cv2.INTER_CUBIC)
    return np.where(hole[...,None],out,a)
def dilate(mask,n):return cv2.dilate(mask.astype('u1'),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))).astype(bool)
def pad(a,m):
    _,ij=distance_transform_edt(~m,return_indices=True)
    return a[ij[0],ij[1]]
def pixel_world(xy,z):
    return np.column_stack([(xy[:,0]-456)*(1-z/F),(304-xy[:,1])*(1-z/F),z])
def contour_mesh(mask,height,spacing=6):
    edges=cv2.findContours(mask.astype('u1'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]
    edge=max(edges,key=cv2.contourArea)[:,0][::3]
    ys,xs=np.nonzero(mask[::spacing,::spacing])
    xy=np.unique(np.vstack((edge,np.c_[xs,ys]*spacing)),axis=0)
    tri=Delaunay(xy).simplices
    keep=np.ones(len(tri),bool)
    for bary in [[1/3]*3,[.5,.5,0],[0,.5,.5],[.5,0,.5]]:
        p=np.rint(np.einsum('ijk,j->ik',xy[tri],bary)).astype(int);keep&=mask[p[:,1],p[:,0]]
    tri=tri[keep]; inds,tri=np.unique(tri,return_inverse=True);xy=xy[inds];tri=tri.reshape(-1,3)
    return xy,tri[:,::-1],height[xy[:,1],xy[:,0]]
def pack(name,arrs):
    blob=bytearray(); fields={}
    for k,(v,t) in arrs.items():
        while len(blob)%4:blob.append(0)
        a=np.asarray(v,dtype=t);fields[k]=[len(blob),a.size];blob.extend(a.tobytes())
    (DEST/(name+'.bin')).write_bytes(blob)
    return fields
def rock():
    a=rgb(20);m=readmask(20);mask=m['basalt'].copy()
    # The top surface continues under the seated signet.
    ys,xs=np.indices(mask.shape);mask |= m['signet']&(ys>211+(xs-450)*.12)
    outlines=cv2.findContours(mask.astype('u1'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]
    mask=cv2.drawContours(np.zeros(mask.shape,'u1'),[max(outlines,key=cv2.contourArea)],0,1,-1).astype(bool)
    # The ring's negative space is an occlusion in the measured mask. Rebuild
    # the missing top surface under the entire concavity before triangulation.
    ridge=np.interp(np.arange(912),[0,94,205,305,450,573,640,701,763,791,859,904],[274,221,195,206,212,233,256,281,302,359,414,510])
    mask |= (ys>=ridge[None,:])&(xs>223)&(xs<645)&(ys<480)
    hole=dilate(m['signet'],17)|((xs-552)**2/48**2+(ys-485)**2/24**2<1)
    paint=clean(a,hole)
    # Replace the unobserved seat with adjacent real porous basalt.
    region=hole&(ys>213)
    sx=(xs*.43+13).astype(int).clip(0,237);sy=(ys*.6+180).astype(int).clip(280,592)
    fitted=a[sy,sx].astype(float);residual=fitted-cv2.GaussianBlur(fitted,(0,0),2.4)
    paint[region]=np.clip(paint[region]+residual[region]*.35,0,255).astype('u1')
    paint=pad(paint,mask)
    tex('basalt',paint)
    raw=np.load(WORK/'0020-depth.npy').astype('f')
    near=mask&~hole&~dilate(~mask,5)
    d=pad(raw,near)
    d=cv2.GaussianBlur(d,(0,0),3)
    z=(d-3.9)*145-75
    z+=((cv2.cvtColor(paint,cv2.COLOR_RGB2GRAY).astype(float)/255)**.55-.4)*9
    xy,tri,front=contour_mesh(mask,z)
    vertices=pixel_world(xy,front)
    n=len(xy)
    # Cut basalt extends past the shot crop. Form a rounded, uneven opposite pole
    # with a full rim and underside, sharing the front edge exactly.
    back=vertices.copy();back[:,0]*=.83;back[:,1]=back[:,1]*.79-62;back[:,2]=-495-.08*np.abs(back[:,0])
    # Continue the cropped lower and left faces into the stone, so the native
    # framing and an inspection orbit reveal real thickness below the seat.
    bottom=xy[:,1]>=601
    vertices[bottom,1]-=98
    back[bottom,1]-=170
    left=xy[:,0]<=4
    vertices[left,0]-=92
    back[left,0]-=109
    both=np.vstack((vertices,back))
    all_edges=np.vstack((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]));_,iv,ct=np.unique(np.sort(all_edges,axis=1),axis=0,return_inverse=True,return_counts=True)
    e,f=all_edges[ct[iv]==1].T
    tris=np.vstack([tri,tri[:,::-1]+n,np.c_[f,e,e+n],np.c_[f,e+n,f+n]])
    uv=(xy+.5)/[912,608];arr=pack('basalt',{'xyz':(both,'<f4'),'uv':(np.vstack([uv,np.c_[uv[:,0]*.48,.65+uv[:,1]*.3]]),'<f4'),'tri':(tris,'<u4')})
    # Track a rigid subset in the depth-calibrated frame; weak/occluded tracks
    # are rejected by forward-backward closure before robust perspective fitting.
    gray=lambda i:cv2.createCLAHE(clipLimit=2,tileGridSize=(8,8)).apply(cv2.cvtColor(rgb(i),cv2.COLOR_RGB2GRAY))
    g=gray(20);points=cv2.goodFeaturesToTrack(g,1700,.007,5,mask=(near.astype('u1')*255))[:,0]
    depths=z[np.rint(points[:,1]).astype(int),np.rint(points[:,0]).astype(int)]
    world=pixel_world(points,depths);cv_world=(world-[0,0,F])*[1,-1,-1]
    cameras={20:[0,0,0,1,0,0,0]};fit_errors=[]
    for path in [sorted((t for t in FILES if 3<=t<20),reverse=True),sorted(t for t in FILES if 20<t<80)]:
        prev=g;xy=points.copy();ok=np.ones(len(xy),bool)
        for t in path:
            new=gray(t)
            p,v,_=cv2.calcOpticalFlowPyrLK(prev,new,xy,None,winSize=(25,25),maxLevel=4)
            q,w,_=cv2.calcOpticalFlowPyrLK(new,prev,p,None,winSize=(25,25),maxLevel=4)
            ok&=v.ravel().astype(bool)&w.ravel().astype(bool)&(np.linalg.norm(q-xy,axis=1)<1.5)
            ids=np.where(ok)[0]
            solved,r,tr,keep=cv2.solvePnPRansac(cv_world[ids],p[ids],K,None,iterationsCount=120,reprojectionError=4,flags=cv2.SOLVEPNP_EPNP)
            if solved:
                take=ids[keep.ravel()];r,tr=cv2.solvePnPRefineLM(cv_world[take],p[take],K,None,r,tr)
                mat=cv2.Rodrigues(r)[0];C=np.diag([1,-1,-1]);rot=C@mat.T@C
                pos=-C@mat.T@tr.ravel()
                quat=Rotation.from_matrix(rot).as_quat()
                cameras[t]=[*quat,*pos]
                pix=cv2.projectPoints(cv_world[take],r,tr,K,None)[0][:,0]
                fit_errors.append([t,len(take),float(np.median(np.linalg.norm(pix-p[take],axis=1)))])
            prev=new;xy=p
    (WORK/'basalt-camera-residuals.json').write_text(json.dumps(fit_errors))
    save('basalt',{'fields':arr,'cameras':[[t,*np.round(cameras[t],6)] for t in sorted(cameras)]})
def materials():
    a=rgb(180);m=readmask(180);y,x=np.indices(a.shape[:2])
    head=m['signet'];flower=m['bouquet']
    cast=cv2.fillPoly(np.zeros_like(head,'u1'),[np.int32([[462,362],[503,396],[659,456],[713,433],[639,366],[563,344]])],1).astype(bool)
    hole=dilate(head,13)|dilate(flower,13)|cast
    cleanprint=clean(a,hole)
    corners=np.float32([[42,164],[638,54],[895,410],[181,557]])
    goal=np.float32([[0,0],[766,0],[766,500],[0,500]])
    rect=cv2.warpPerspective(cleanprint,cv2.getPerspectiveTransform(corners,goal),(767,501))
    tex('wedding-print',rect)
    # Build one finite wood chart from the exposed grain in each row. Occluded 
    # regions inherit adjacent grain, preserving direction, lateral tint and scale.
    mask=dilate(m['print']|flower|head,45)
    table=a.copy()
    for v in range(608):
        good=np.where(~mask[v])[0]
        if len(good)<8: continue
        for ch in range(3):
            row=a[v,:,ch].astype(float); smooth=cv2.GaussianBlur(row[None],(0,0),8)[0]
            table[v,:,ch]=np.clip(np.interp(x[v],good,smooth[good]) + np.interp(x[v],good,row[good]-smooth[good]),0,255)
    tex('walnut',table)
    ap=rgb(80);mp=readmask(80);palm=clean(ap,dilate(mp['signet'],17)|(((x-510)/42)**2+((y-406)/28)**2<1))
    # Retire the cast signet shadow in the rest skin chart.
    tex('skin',pad(palm,mp['hand']))
    # Skin sampled on the palm/thenar only; other shots supply no animated maps.
    tex('skin-grain',cv2.resize(palm[368:458,75:189],(180,160)))
    # A small diffuse room texture for the wooden jamb only.
    tex('jamb-grain',cv2.resize(ap[10:132,90:124],(64,240)))
def jewelry():
    rows=[]
    for t in sorted(FILES):
        if t<4 or 111<=t<160 or t>225: continue
        a=rgb(t).astype(float);r,g,b=a.transpose(2,0,1);y,x=np.indices(g.shape)
        m=(g>1.15*r+3)&(g>1.07*b)&(g>12)&(y>100)&(y<(425 if t<80 else (390 if t<100 else 450)))&(x>230)&(x<640)
        edges=cv2.findContours(cv2.morphologyEx(m.astype('u1'),cv2.MORPH_CLOSE,np.ones((7,7),'u1')),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]
        if not edges:continue
        c=cv2.convexHull(max(edges,key=cv2.contourArea))
        if len(c)<6:continue
        (u,v),(w,h),angle=cv2.fitEllipse(c)
        angle=((angle+90)%180)-90
        rows.append([t,*np.round([u,v,w,h,angle],3)])
    # Green threshold fragments as fingers cast a shadow. Directed rim observations
    # locate the setting during the remainder of the closing action.
    rows += [[110,454,348,84,101,3],[120,449,365,84,101,4],[126,442,375,81,103,4],[135,433,391,81,101,7],[140,426,397,82,98,7],[150,423,401,80,99,6],[159,426,401,80,99,6]]
    save('gem-track',sorted({r[0]:r for r in rows}.values()))
if __name__=='__main__':
    DEST.mkdir(parents=True,exist_ok=True)
    rock();materials();jewelry()



