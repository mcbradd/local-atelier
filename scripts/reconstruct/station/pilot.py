"""Fit the hollow pressure helmet, head, visor seals and clothes in metric space."""
import sys
from pathlib import Path
import cv2
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
from surface import *
from station import cylinder
from isolate import helmet_mask
from anatomy import load as facial_fit
from carapace import make as carapace
WINDOW=np.array([(680,168),(700,150),(731,142),(773,141),(817,145),(856,157),(885,176),(904,204),(915,235),(916,274),(907,316),(886,348),(857,377),(823,395),(776,413),(731,422),(680,423),(665,391),(652,351),(646,304),(649,253),(658,212)])
FACE=np.array([(722,192),(749,180),(807,177),(873,186),(911,209),(921,317),(884,367),(841,397),(772,419),(744,410),(745,375),(749,353),(729,343),(723,328),(728,311),(738,295),(734,286),(730,273),(734,260),(742,249),(738,236),(739,218)])
def polygon(im,points):
    m=np.zeros(im.shape[:2],'u1');cv2.fillPoly(m,[np.asarray(points,dtype='i4')],1);return m.astype(bool)
def loft(s,rows,depth,thickness,step=5):
    # Close the garment cross-sections behind the observed surface.
    rows=np.array(rows);theta=np.linspace(-np.pi,np.pi,118)
    y=np.linspace(rows[0,0],rows[-1,0],int((rows[-1,0]-rows[0,0])/step)+1)[:,None]
    left=PchipInterpolator(rows[:,0],rows[:,1])(y);right=PchipInterpolator(rows[:,0],rows[:,2])(y)
    x=(left+right)/2+(right-left)/2*np.sin(theta);z=depth-thickness*np.cos(theta)*np.minimum(1,(right-left)/60)
    return grid(s.ray(x,y,z),True)
def helmet(s):
    q=np.load(s.folder/'helmet-fit.npz');v,f=q['v'],q['f']
    # Surface registration uses both lips of the observed silhouette at each scanline.
    m=helmet_mask(s.img);p=project(v,s.K);depth,_,_=raster(p,v[:,2],f,720,1280)
    def ext(im):
        valid=im.any(1); yy=np.nonzero(valid)[0]
        return [np.interp(p[:,1],yy,a[valid]) for a in [im.argmax(1),1279-im[:,::-1].argmax(1)]]
    l,r=ext(depth<100);a,b=ext(m);u=np.clip((p[:,0]-l)/np.maximum(1,r-l),0,1)
    p[:,0]=p[:,0]+(a-l)*(1-u)+(b-r)*u;v=s.ray(p[:,0],p[:,1],v[:,2])
    window=polygon(s.img,WINDOW)
    shell,seal,glass=carapace(s,v)
    shellguard=m&~window
    # Enamel on the unseen back retains the donor geometry and a non-directional finish.
    h,w=1536,1536;gen=np.random.default_rng(684)
    ground=np.zeros((h,w,3),'u1');noise=gen.normal(0,2.4,(h,w))
    ground[:]=np.clip(np.array([125,59,29])+noise[:,:,None],0,255)
    # Mirror mechanical service fittings across the helmet sagittal plane.
    # Each cap is modeled on its own suspension boss and can be replaced.
    verts,fac,uvshell=shell
    sd,_,_=raster(project(verts,s.K),verts[:,2],fac,720,1280)
    plane=norm(np.array([.36,0,-.933]));origin=np.array([.208,-.079,.97])
    def reflected(v):return v-2*((v-origin)@plane)[:,None]*plane
    for name,x,y,r,l,axis,metal in [
      ('ear-service-cover',1037,254,.050,.005,[.39,-.04,-.92],(70,72,67)),
      ('pressure-connector',969,425,.018,.018,[.48,.18,-.86],(76,65,48))
    ]:
        a=norm(np.array(axis));d=sd[y,x]
        pos=s.ray(x,y,d)
        shaft=cylinder(pos-a*.035,pos+a*l,r*.78,r*.94,70)
        # Closed lathed front cap, with recessed concentric gasket and pins.
        basis=norm(np.cross(a,[0,1,0]));ortho=norm(np.cross(a,basis));ang=np.linspace(0,2*np.pi,71)
        ring=np.cos(ang)[:,None]*basis+np.sin(ang)[:,None]*ortho
        rows=np.array([pos+a*(l+offset)+radius*r*ring for radius,offset in [(1,-.003),(.99,0),(.91,.0012),(.87,-.0009),(.80,.0001),(.01,.001)]])
        v1,f1,u1=join([grid(rows),shaft])
        s.part('near-'+name,(v1,f1,u1),metal,384,group='head')
        other=reflected(pos[None,:])[0]
        direction=norm(other-origin)
        order=np.argsort(np.linalg.norm(norm(verts-origin)-direction,axis=1))[:16]
        distance=np.median(np.linalg.norm(verts[order]-origin,axis=1))
        correction=origin+direction*(distance-.005)-other
        s.part('far-'+name,(reflected(v1)+correction,f1[:,::-1],u1),metal,384,bake=False,group='head')
    s.part('enamel-pressure-shell',shell,(135,62,27),1536,shellguard,ground,group='head')
    s.part('woven-pressure-gasket',seal,(68,57,45),768,group='head')
    v,f,uv=shell;inner=np.array([.208,-.079,.97])+(v-[.208,-.079,.97])*.973
    s.part('interior-pressure-lining',(inner,f[:,::-1],uv),(44,39,34),128,bake=False,group='head')
    return glass
def complete_face(s):
    file=s.out/'pilot-head.webp';rgb=np.asarray(Image.open(file)).astype(float)
    h,w=rgb.shape[:2];yy,xx=np.indices((h,w))
    u=(xx+.5)/w;v=(yy+.5)/h
    # The near cheek is the measured side. Far silhouette and helmet catches
    # cannot supply facial pigment. Use the corresponding contralateral UV.
    mirror=np.where(u[:,:,None]<.5,rgb[:,::-1],rgb)
    y=(v-.49);x=abs(u-.5)
    seed=np.random.default_rng(185)
    grain=gaussian_filter(seed.normal(0,1,(h,w)),.65)
    pigment=np.zeros_like(rgb)+[168,119,94]+grain[:,:,None]*4
    pigment+=18*np.exp(-(x/.24)**2-(y/.42)**2)[:,:,None]
    rose=np.exp(-((x-.20)/.12)**2-((v-.56)/.095)**2)
    pigment+=rose[:,:,None]*[6,-3,-4]
    lips=np.exp(-((x/.162)**2+((v-.697)/.043)**2)**2)
    pigment+=lips[:,:,None]*[0,-22,-16]
    crease=np.exp(-((x/.135)**2+((v-.692)/.006)**2))
    pigment-=crease[:,:,None]*[43,41,38]
    confidence=np.clip((v-.175)/.08,0,1)*np.clip((.713-v)/.042,0,1)*np.clip((.42-x)/.085,0,1)
    # Reject visor highlights, far-side gasket, and the dark balaclava.
    valid=(mirror[:,:,0]>mirror[:,:,2]*1.15)&(mirror[:,:,0]>73)&(mirror.max(2)<231)
    confidence*=np.clip(cv2.distanceTransform(valid.astype('u1'),cv2.DIST_L2,3)/6,0,1)
    # Optical glare on the brow is modeled by the visor shader.
    glare=np.exp(-(((x-.045)/.07)**2+((v-.34)/.084)**2))
    confidence*=1-.92*glare
    weight=cv2.GaussianBlur(confidence,(0,0),21)
    fill=cv2.GaussianBlur(mirror*confidence[:,:,None],(0,0),21)/np.maximum(.001,weight[:,:,None])
    blend=np.minimum(1,weight*4.5)*.87
    pigment=pigment*(1-blend[:,:,None])+fill*blend[:,:,None]
    alpha=cv2.GaussianBlur(confidence,(0,0),3.8)
    # The almost edge-on opposite nostril cannot supply central nose texture.
    alpha*=1-.94*np.exp(-((x/.065)**2+((v-.535)/.079)**2)**2)
    alpha*=1-.97*np.exp(-((x/.044)**2+((v-.422)/.065)**2)**2)
    color=mirror*alpha[:,:,None]+pigment*(1-alpha[:,:,None])
    Image.fromarray(np.uint8(np.clip(color,0,255))).save(file,quality=95)
def build(s):
    glass=helmet(s)
    face=polygon(s.img,FACE)
    head,landmarks=facial_fit(s)
    # Visible photo-material is completed across the opposite anatomical side.
    s.part('pilot-head',head,(170,117,91),1024,face,group='head',symmetric=True)
    eyes=[]
    for name,markers in [('near',(362,263,386,374)),('far',(33,133,159,145))]:
        a,b,c,d=landmarks[list(markers)]*[1,-1,-1]+[0,s.eye,0]
        eyes.append(dict(name=name,left=a.tolist(),right=b.tolist(),top=c.tolist(),lower=d.tolist()))
    # The anatomical face oval forms the seam of a closed, padded fabric hood.
    oval=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,
          148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109,10]
    seam=landmarks[oval].copy()
    seam[:,1]+=np.clip((-seam[:,1]-.096)*.53,0,.020)
    from scipy.interpolate import CubicSpline
    seam=CubicSpline(np.arange(len(oval)),seam,axis=0,bc_type='periodic')(np.linspace(0,len(oval)-1,145))
    ctr=(landmarks[234]+landmarks[454])*.5
    forward=norm(landmarks[1]-ctr);back=-forward
    # The crown and nape remain continuous at all alternate viewing angles.
    directions=norm(seam-ctr);a=np.arccos(np.clip(directions@back,-1,1))
    az=norm(directions-(directions@back)[:,None]*back);rows=[]
    initial=np.linalg.norm(seam-ctr,axis=1)
    for t in np.linspace(0,1,58):
        theta=a*(1-t*.9999)
        d=az*np.sin(theta[:,None])+back*np.cos(theta[:,None])
        radius=initial*(1-t)+.120*t+.019*np.sin(t*np.pi)
        rows.append(ctr+d*radius[:,None])
    wrap=grid(np.array(rows))
    s.part('pressure-coif',wrap,(47,38,33),768,~face,group='head')
    # Independent collar, scarf, pressure suit and both rolled hose connections.
    suit=loft(s,[(489,880,1096),(515,822,1182),(561,784,1233),(609,754,1275),(677,700,1322),(755,670,1370),(869,651,1396),(1020,700,1367),(1090,750,1329)],1.06,.187)
    scarf=loft(s,[(425,958,1073),(458,883,1113),(513,793,1122),(553,788,1110),(587,786,1033),(616,808,974),(645,827,910),(687,801,858),(760,755,843),(796,763,799)],1.003,.191)
    suitmask=polygon(s.img,[(644,720),(700,628),(746,593),(773,568),(797,532),(898,488),(1118,449),(1150,464),(1194,477),(1230,506),(1280,570),(1280,720)])
    s.part('canvas-pressure-suit',suit,(151,134,105),1024,suitmask,group='suit')
    scarfmask=s.img[:,:,0].astype(float)>1.52*s.img[:,:,1]
    s.part('knotted-neck-wrap',scarf,(71,30,26),768,suitmask&scarfmask,group='suit')
    # A second hanging scarf end crosses behind the pressurization collar.
    cloth=loft(s,[(451,1232,1251),(457,1187,1248),(464,1126,1237),(477,1102,1238),(489,1106,1232),
                 (507,1122,1229),(521,1141,1223),(535,1169,1217),(544,1194,1214)],1.098,.042,2.4)
    s.part('scarf-tail',cloth,(63,31,24),512,scarfmask,group='suit')
    # Close the tubing all the way round the shoulder, with physical accordion ribs.
    for name,control,rad in [('air-return',[(1011,758,.89),(1038,670,.865),(1074,609,.853),(1134,566,.856),(1195,551,.87),(1250,563,.90),(1330,636,.96)],.009),
                             ('air-supply',[(650,775,1.03),(683,696,1.01),(723,629,1.),(770,571,.99),(814,542,.99)],.011)]:
        c=np.array(control);dense=np.column_stack([PchipInterpolator(np.arange(len(c)),col)(np.linspace(0,len(c)-1,75)) for col in c.T])
        pts=s.ray(dense[:,0],dense[:,1],dense[:,2]);rows=[]
        for j,pt in enumerate(pts):
            direction=norm(pts[min(len(pts)-1,j+1)]-pts[max(0,j-1)])
            a=norm(np.cross(direction,[0,0,1]));b=np.cross(direction,a)
            t=np.linspace(0,2*np.pi,16)[:,None]
            rows.append(pt+rad*(.91+.09*(-1)**j)*(np.cos(t)*a+np.sin(t)*b))
        s.part(name+'-hose',grid(np.array(rows)),(77,72,57),512,suitmask,group='suit')
    s.finish()
    complete_face(s)
    mf=s.out/'surface.json';spec=json.loads(mf.read_text())
    for obj in spec['objects']:
        if obj['name'] in ('far-ear-service-cover','far-pressure-connector'):
            obj['map']=obj['name'].replace('far-','near-',1)+'.webp'
    mf.write_text(json.dumps(spec,separators=(',',':')))
    # The transparent glass is a separate curved optical component. Its depth
    # and static seals are constrained by the donor shell and measured opening.
    gv,gf,_=glass;front=gv*[1,-1,-1]+[0,s.eye,0]
    (s.out/'optics.json').write_text(json.dumps(dict(glass=np.round(front,6).ravel().tolist(),tri=gf.ravel().tolist(),eyes=eyes),separators=(',',':')))
if __name__=='__main__':
    folder,ref,out=map(Path,sys.argv[1:4]);s=Stage(84,1080,360,1.57,folder,out,ref);build(s)
