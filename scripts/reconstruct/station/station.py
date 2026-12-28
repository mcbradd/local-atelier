"""Measured salt station solids, dish paraboloids, elevated dunes and intertidal bar."""
from pathlib import Path
import numpy as np
import cv2
from surface import *
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
def tower(s,name,top,base,distance,color):
    # First three corners describe the two visible facades. Their shared corner
    # is nearest the camera. The fourth corner closes the actual building volume.
    def loop(q):
        a,b,c=[s.ray(x,y,distance+dz) for x,y,dz in q]
        return np.array([a,b,c,a+c-b])
    hi,lo=loop(top),loop(base);allp=[]
    for j in range(4):
        k=(j+1)%4;allp.append(grid(np.array([[hi[j],hi[k]],[lo[j],lo[k]]])))
    allp.append(grid(np.array([[hi[0],hi[1]],[hi[3],hi[2]]])))
    s.part(name,join(allp),color,1024)
def box(s,name,points,depth,diff,color):
    x0,top,x1,bottom=points
    tower(s,name,[(x0,top+2,diff),(x1-8,top,0),(x1,top+2,diff)],[(x0,bottom,diff),(x1-8,bottom,0),(x1,bottom,diff)],depth,color)
def cylinder(a,b,ra,rb,res=24):
    axis=norm(np.array(b)-a);t=norm(np.cross(axis,[0,0,1]) if abs(axis[2])<.95 else np.cross(axis,[0,1,0]))
    u=np.cross(axis,t);theta=np.linspace(0,2*np.pi,res)
    ring=np.cos(theta[:,None])*t+np.sin(theta[:,None])*u
    pts=np.stack([a+ra*ring,b+rb*ring])
    return grid(pts)
def dish(s,label,cx,cy,r,depth,angle,ratio,base):
    # Ellipse major axis and foreshortening set the tilted collecting mouth.
    if label=='near-array':
        marks=np.array([(463,363),(467,351),(481,334),(510,311),(539,295),(560,286),(581,276),(610,269),(633,267),(641,268),(644,273),(637,287),(621,305),(592,327),(562,346),(533,359),(504,368),(482,373),(466,370)])
    else:
        marks=np.array([(106,418),(111,399),(122,383),(138,368),(160,357),(181,352),(200,353),(213,359),(218,370),(213,387),(198,405),(181,419),(159,432),(138,436),(118,433),(108,427)])
    from scipy.spatial import cKDTree
    theta=np.linspace(0,2*np.pi,512)
    def setup(v):
        px,py,r,angle,ratio=v;dx=np.cos(angle);dy=np.sin(angle)
        X=np.array([dx,dy,0]);Y=np.array([-dy*ratio,dx*ratio,-np.sqrt(1-ratio**2)])
        axis=-norm(np.cross(X,Y))
        return s.ray(px,py,depth),X,Y,axis,r*depth/s.F
    def loss(v):
        c,X,Y,axis,R=setup(v)
        edge=project(c+R*(np.cos(theta[:,None])*X+np.sin(theta[:,None])*Y),s.K)
        _,ix=cKDTree(edge).query(marks);return (edge[ix]-marks).ravel()
    fit=least_squares(loss,[cx,cy,r,angle,.55],bounds=([cx-18,cy-18,.83*r,angle-.35,.23],[cx+18,cy+18,1.17*r,angle+.35,.93])).x
    c,X,Y,axis,radius=setup(fit)
    # Perspective moves the near rim outward; fit centroid and radius to traced ellipse.
    def rings(radii,offset,rev=False):
        a=np.linspace(0,2*np.pi,120);d=np.array(radii)[:,None,None]
        xy=np.cos(a[:,None])*X+np.sin(a[:,None])*Y
        return grid(c+radius*d*xy+(offset(d)*radius)*axis,rev)
    power=lambda d:-.52*(1-d*d)
    pale=(213,195,148);rust=(120,97,76)
    aperture=np.zeros(s.img.shape[:2],'u1');cv2.fillPoly(aperture,[marks],1)
    s.part(label+'-reflector',rings(np.linspace(.0001,1,30),power),pale,768,aperture.astype(bool))
    s.part(label+'-ribs',rings(np.linspace(.0001,1,30),lambda d:power(d)-.027,True),rust,768)
    # Elevation mechanism, steel yoke and central feed, all round in cross-section.
    support=[]; hub=c-.50*radius*axis;feed=s.ray(534 if label=='near-array' else 158,279 if label=='near-array' else 378,depth-.44*radius)
    for a in (.70,2.35,4.90):
        rim=c+radius*(np.cos(a)*X+np.sin(a)*Y)
        support.append(cylinder(rim,feed,.009*radius,.012*radius))
    support.append(cylinder(c-.4*axis*radius,feed,.023*radius,.042*radius))
    support.append(cylinder(feed-.045*radius*axis,feed+.10*radius*axis,.089*radius,.080*radius))
    s.part(label+'-receiver',join(support),(158,155,134),384)
    top=s.ray(base[0],base[1],depth);bottom=s.ray(base[0]-1,base[2],depth)
    frame=[]
    for d in (-.105,.105):
        off=radius*X*d
        hinge=hub+radius*(.35*X+.18*Y)
        frame.append(cylinder(top+off,hinge+off,.095*radius,.118*radius))
        frame.append(cylinder(hinge+off,hub+off,.16*radius,.12*radius))
        frame.append(cylinder(top+off,hub-radius*.17*X+off,.077*radius,.067*radius))
    frame.append(cylinder(top,bottom,.124*radius,.18*radius))
    s.part(label+'-elevation-yoke',join(frame),(129,118,99),512)
    bx,_,by=base;sc=r/103
    box(s,label+'-pedestal',[bx-26*sc,by-12*sc,bx+24*sc,by+5*sc],depth,.55*sc,(198,186,162))
def landscape(s):
    xs=np.arange(-500.,1801,8)
    edge=np.interp(xs,[-500,0,56,120,180,245,295,380,410,500,605,636,715,800,900,1030,1140,1280,1800],[480,466,458,477,491,483,470,489,495,474,476,467,481,476,464,458,441,412,450])
    y0=np.linspace(0,1,68)[:,None];depth=197*np.exp(-1.98*y0)+9
    front=549+.0015*(xs-640)
    ys=edge*(1-y0)+front*y0
    # Visible dunes sit higher than the tidal flat and recede behind the buildings.
    p=s.ray(xs[None,:],ys,depth+4*np.sin(xs/124)[None,:]*np.sin(y0*np.pi))
    # The dishes sit on raised berms. Solve physical support directly in the
    # terrain height field, including the full footprint under each building.
    for x,y,z,wx,wz in [(579,484,56,2.0,3.8),(180,499,71,1.5,3.6),
                         (760,454,79,4.8,5),(986,411,78,7,10),(1175,409,94,6,7),
                         (873,414,141,3.8,5),(917,472,68,5,3),(761,487,67,3.5,2.5),(705,482,72,2.8,2.2)]:
        ctr=s.ray(x,y,z);ex=np.maximum(0,abs(p[:,:,0]-ctr[0])-wx)
        ez=np.maximum(0,abs(p[:,:,2]-z)-wz)
        # Flat foundation at contact; surrounding loose salt falls at its angle of repose.
        support=ctr[1]-.014+.94*np.sqrt(ex*ex+ez*ez)
        p[:,:,1]=np.minimum(p[:,:,1],support)
    terr=s.img.astype(float);guard=(terr[:,:,0]>terr[:,:,2]*1.11)
    cv2.rectangle(guard.view('u1'),(414,520),(446,590),0,-1)
    for polygon in [[(103,350),(223,348),(225,494),(138,505),(100,437)],[(455,266),(646,262),(647,476),(507,498),(462,382)],[(681,455),(711,411),(734,114),(810,102),(830,415),(862,269),(886,265),(910,0),(1070,0),(1090,410),(1115,403),(1130,135),(1204,125),(1231,398),(1090,450),(1010,480),(718,499)]]:
        cv2.fillPoly(guard.view('u1'),[np.array(polygon)],0)
    s.part('wind-cut-dunes',grid(p),(213,169,119),1536,guard)
    # Low bar is a horizontal salt-clay formation. Sample only dry, unobscured material.
    xs=np.linspace(-450,1790,370)
    bank=np.interp(xs,[-450,0,120,300,342,390,450,535,610,720,820,890,992,1080,1180,1280,1790],
                   [554,550,554,561,570,584,589,594,600,616,625,633,643,649,662,677,724])
    t=np.linspace(0,1,45)[:,None];ys=544+(bank-544)*t;d=2*s.F/(ys-s.cy)
    p=s.ray(xs,ys,d);p[:,:,1]-=.012*np.sin(t*np.pi)
    s.part('tidal-bar',grid(p),(218,189,151),1536,guard)
def build(s):
    tower(s,'west-pylon',[(736,119,6),(767,106,0),(809,117,8)],[(704,458,6),(759,465,0),(827,445,8)],77,(179,162,137))
    tower(s,'principal-pylon',[(915,-37,13),(987,-58,0),(1052,-41,14)],[(875,402,13),(985,422,0),(1092,397,14)],72,(195,178,151))
    tower(s,'east-pylon',[(1135,139,8),(1177,128,0),(1205,138,10)],[(1117,410,8),(1190,422,0),(1234,402,10)],91,(133,127,116))
    tower(s,'far-pylon',[(853,279,4),(869,274,0),(879,276,4)],[(844,417,4),(870,420,0),(891,415,4)],138,(134,135,120))
    box(s,'power-house',[869,373,977,473],67,3,(201,185,150))
    box(s,'west-annex',[728,430,798,489],66,2,(195,182,156))
    box(s,'annex-porch',[681,453,735,481],70,2,(191,175,148))
    dish(s,'near-array',553,321,103,56,-.49,.235,(579,436,480))
    dish(s,'west-array',162,393,63,71,-.53,.49,(180,467,495))
    landscape(s)
if __name__=='__main__':
    import sys
    folder,ref,out=map(Path,sys.argv[1:4]);s=Stage(16,1030,493,2,folder,out,ref);build(s);s.finish()

