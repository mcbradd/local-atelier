"""Object-space materials for the inferred side of each physical surface."""
import numpy as np
from scipy.ndimage import gaussian_filter

def noise(p):
    def h(q):
        return np.mod(np.sin(q@np.array([127.1,311.7,74.7]))*43758.5453,1.)
    j=np.floor(p);f=p-j;f=f*f*(3-2*f);r=np.zeros(len(p))
    for x in (0,1):
        for y in (0,1):
            for z in (0,1):
                weights=np.where([x,y,z],f,1-f).prod(axis=1)
                r+=weights*h(j+[x,y,z])
    return r

def finish(name,points,default):
    p=points
    if name=='enamel-pressure-shell':
        q=(p-[.208,-.079,.97])/[.222,.239,.211]
        # Sun-scorched oxide, worn circumferential bottom bead and panel scratches.
        field=noise(q*4.2)+.44*noise(q*13)+.16*noise(q*49)
        grain=noise(q*244)-.5
        tint=default*(.76+.28*field[:,None]) + grain[:,None]*8
        a=np.arctan2(q[:,2],q[:,0]);y=q[:,1]
        lower=(1-np.clip((np.abs(y-.72)-.013)/.035,0,1))*.69
        tint=tint*(1-lower[:,None])+np.array([75,77,69])*lower[:,None]
        patch=(np.clip((field-1.225)*11,0,1)*np.clip((noise(q*31)-.32)*3,0,1))[:,None]
        tint=tint*(1-patch)+np.array([159,144,112])*patch
        scratch=np.clip((.005-np.abs(np.sin(a*4.2+y*22+.25*noise(q*14))))*155,0,1)
        scratch*=np.clip((noise(q*9)-.63)*5,0,1)
        return np.clip(tint+scratch[:,None]*32,0,255)
    if name in ('tidal-bar','wind-cut-dunes'):
        broad=noise(p*[.19,.22,.24]);detail=noise(p*[.73,1.4,.96]);grain=noise(p*7.)
        bands=(np.sin(p[:,2]*1.6+p[:,0]*.21+3*broad)+1)*.5
        h=default*(.85+.12*broad[:,None]+.1*detail[:,None])+bands[:,None]*5
        if name=='tidal-bar':
            salt=np.clip((detail+.39*bands-1.01)*4,0,1)[:,None]
            h=h*(1-salt)+np.array([227,214,183])*salt
        return np.clip(h+(grain[:,None]-.5)*5,0,255)
    if name in ('canvas-pressure-suit','knotted-neck-wrap','scarf-tail','pressure-coif'):
        field=noise(p*32);grain=noise(p*700)
        rows=np.sin(p[:,1]*7100+p[:,0]*1800)+np.sin(p[:,0]*6350+p[:,2]*900)
        folds=np.sin(p[:,0]*72+p[:,1]*29+p[:,2]*48+2*field)
        return np.clip(default*(.83+.21*field[:,None]+.12*folds[:,None])+rows[:,None]*3+(grain[:,None]-.5)*8,0,255)
    return None
