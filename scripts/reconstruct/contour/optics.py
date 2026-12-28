"""Fit illumination of the faceted emerald. Each source sample contributes a
ray through the closed convex cut to a shared angular studio-light model."""
from fit import FILES,DEST,WORK,K,F,rgb,np,save
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from scipy.optimize import lsq_linear
import json
def unit(a):return a/np.maximum(1e-9,np.linalg.norm(a,axis=-1,keepdims=True))
def cut():
    p=[]
    for rad,z,count,angle,cx,cy in [
        (.036,-.67,8,.20,.033,-.022),(.58,-.344,8,.21,.012,-.012),(.985,-.038,24,0,0,0),
        (1,.010,24,0,0,0),(.76,.164,12,.14,-.008,.012),(.485,.237,8,.18,-.031,.05)]:
        for i in range(count):
            a=angle+2*np.pi*i/count
            p.append([.862*(cx+rad*np.cos(a)),cy+rad*np.sin(a),z])
    p=np.array(p);h=ConvexHull(p);faces=h.simplices.copy()
    for k,(a,b,c) in enumerate(faces):
        if np.dot(np.cross(p[b]-p[a],p[c]-p[a]),h.equations[k,:3])<0:faces[k]=[a,c,b]
    eq=np.unique(np.round(h.equations,7),axis=0)
    return p,faces,eq
def refl(v,n):return v-2*(v*n).sum(-1,keepdims=True)*n
def refr(v,n,k):
    c=-(v*n).sum(-1,keepdims=True)
    return k*v+(k*c-np.sqrt(np.maximum(0,1-k*k*(1-c*c))))*n
def path(origin,direction,eq):
    n=eq[:,:3];d=eq[:,3];vs=direction@n.T
    t=-(origin@n.T+d)/np.where(abs(vs)>1e-9,vs,1e-9)
    near=np.where(vs<0,t,-1e8);far=np.where(vs>0,t,1e8)
    enter=near.max(1);ok=(enter<far.min(1))&(enter>0);idx=near.argmax(1)
    pt=origin+enter[:,None]*direction;normal=n[idx];ray=refr(direction,normal,1/1.58)
    primary=refl(direction,normal);fx=.050+.48*(1-np.abs((normal*direction).sum(1)))**5
    pt+=ray*.001;length=np.zeros(len(pt));done=np.zeros(len(pt),bool);escaped=ray.copy()
    for _ in range(5):
        vs=ray@n.T;dis=-(pt@n.T+d)/np.where(abs(vs)>1e-9,vs,1e-9)
        dis=np.where((dis>.0001)&(vs>0),dis,1e7);j=dis.argmin(1);how=np.minimum(2.7,dis.min(1));face=n[j]
        length+=np.where(done,0,how);pt+=ray*how[:,None]
        escape=~done&((ray*face).sum(1)>.778)
        escaped[escape]=refr(ray[escape],-face[escape],1.58);done|=escape
        ray=refl(ray,face);pt+=ray*.001
    escaped[~done]=ray[~done]
    return ok,primary,escaped,fx,length,np.where(done,1,.36)
def build():
    p,f,eq=cut()
    gold=np.deg2rad(137.508);j=np.arange(32);dy=1-(2*j+1)/len(j)
    centers=np.c_[np.sqrt(1-dy**2)*np.cos(gold*j),dy,np.sqrt(1-dy**2)*np.sin(gold*j)]
    # These broad softboxes span approximately 38 to 72 degrees. They have no
    # image coordinates, texels or shot-frame index, and illuminate every facet.
    kappa=np.where(j%3==0,9.0,4.8)
    profiles=[];stats=[]
    tracks=json.loads((DEST/'gem-track.json').read_text())
    cameras={r[0]:r[1:5] for r in json.loads((DEST/'basalt.json').read_text())['cameras']}
    for shot,times in enumerate([[9,20,29,40,51,60,71,79],[80,90,100,105],[160,171,180,200,220]]):
        A=[];B=[]
        for t in times:
            _,u,v,w,h,roll=next(row for row in tracks if row[0]==t)
            yaw=np.arccos(min(1,w/(h*.862)))*(1 if t<74 else max(-.25,1-(t-74)*.18)) if shot==0 else (-.03-(t-80)*.002 if shot==1 else -.56)
            camera=Rotation.from_quat(cameras[t]).as_matrix() if shot==0 else np.eye(3)
            body=Rotation.from_euler('z',-roll,degrees=True).as_matrix()@Rotation.from_euler('y',yaw).as_matrix()
            z=-60 if shot==0 else 15 if shot==1 else -50
            s=h*.5*(1-z/F);sz=np.array([s*(1.17 if shot==2 else 1),s,s])
            center=np.array([(u-456)*(1-z/F),(304-v)*(1-z/F),z])
            iy,ix=np.mgrid[max(0,int(v-h*.49)):int(v+h*.49):4,int(u-w*.48):int(u+w*.48):4]
            iy=iy.ravel();ix=ix.ravel();distF=np.array([0.,0.,F])
            dir=unit(np.c_[ix-456,304-iy,np.full(len(ix),-F)])
            org=np.broadcast_to(((distF-center)@body)/sz,dir.shape)
            ok,prim,sec,fx,travel,esc=path(org,unit((dir@body)/sz),eq)
            primary=prim@body.T@camera.T;secondary=sec@body.T@camera.T
            A1=np.exp((np.clip(primary@centers.T,-1,1)-1)*kappa)
            A2=np.exp((np.clip(secondary@centers.T,-1,1)-1)*kappa)
            tint=np.array([.004,.54,.32])[None,:]*np.exp(-travel[:,None]*np.array([1.5,.34,.42]))*esc[:,None]
            features=fx[:,None,None]*A1[:,:,None]+tint[:,None,:]*A2[:,:,None]
            col=rgb(t)[iy,ix]/255;col=np.where(col<.04045,col/12.92,((col+.055)/1.055)**2.4)
            # Exclude claws, gold rims and any exposed skin, using chromaticity.
            ok &= (col[:,1]>=col[:,0]*1.03)&(np.max(col,1)>.006)
            A.append(features[ok].transpose(0,2,1).reshape(-1,len(j)));B.append(col[ok].reshape(-1))
        a,b=np.vstack(A),np.concatenate(B);ww=np.ones(len(b))
        for _ in range(3):
            weights=lsq_linear(np.vstack([a*ww[:,None],np.eye(len(j))*.43]),np.r_[b*ww,np.zeros(len(j))],bounds=(0,7)).x
            ww=1/np.sqrt(1+abs(a@weights-b)/.075)
        profiles.append(np.round(weights,6).tolist());stats.append(float(np.mean(abs(a@weights-b))))
    save('emerald',{'vertices':p.round(6).tolist(),'faces':f.tolist(),'planes':eq.tolist(),'lights':np.c_[centers,kappa].round(6).tolist(),'profiles':profiles})
    print('Fitted linear-RGB ray residuals:',stats)
if __name__=='__main__':build()
