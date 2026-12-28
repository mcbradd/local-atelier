"""Regularize the donor shell around the actual 3D visor aperture."""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from surface import norm,grid,project

# Trace the boundary between the rigid rim and the transparent optical window.
# The left side is the lip on the opposite side of the head, visible through glass.
MOUTH=np.array([(690,168),(708,150),(751,140),(794,141),(841,150),(877,169),(901,196),(914,234),(916,267),
 (909,298),(897,327),(877,352),(851,375),(816,394),(774,409),(732,418),(689,423),
 (703,403),(718,381),(726,353),(730,319),(729,282),(722,247),(708,218),(698,193)])
def make(stage,donor):
    s=stage
    # From the measured near and far sill depths, all visor rim samples lie on
    # one raked physical hoop. The window bulges forward from it.
    curve=CubicSpline(np.arange(len(MOUTH)+1),np.vstack([MOUTH,MOUTH[0]]),bc_type='periodic')
    outline=curve(np.linspace(0,len(MOUTH),193));x,y=outline.T
    depths=[.902,.879,.853,.825,.798,.780,.767,.759,.756,.758,.764,.775,.788,.809,.829,.855,.885,.932,.982,1.021,1.053,1.068,1.049,1.001,.952]
    z=CubicSpline(np.arange(len(MOUTH)+1),depths+depths[:1],bc_type='periodic')(np.linspace(0,len(MOUTH),193))
    rim=s.ray(x,y,z);center=np.array([.208,-.079,.97])
    direction=norm(rim-center);front=norm(np.array([-2.1,-.06,-1.]));back=-front
    az=norm(direction-(direction@back)[:,None]*back)
    angle=np.arccos(np.clip(direction@back,-1,1))
    # Remesh the original generated volume, estimating radial distance over
    # neighboring donor directions. This prevents welded fragments in the opening.
    tree=cKDTree(norm(donor-center));rad=np.linalg.norm(donor-center,axis=1)
    rows=[];span=np.linspace(0,1,129)
    for t in span:
        theta=angle*(1-t*.99995);d=az*np.sin(theta[:,None])+back*np.cos(theta[:,None])
        dist,ix=tree.query(d,k=17);w=1/np.maximum(.008,dist)**1.45
        radius=np.sum(np.minimum(rad[ix],np.median(rad[ix],axis=1)[:,None]+.012)*w,axis=1)/w.sum(1)
        blend=np.minimum(1,t/.08);blend=blend*blend*(3-2*blend)
        ideal=1/np.sqrt(np.sum((d/[.222,.239,.211])**2,axis=1))
        # Retain measured shape without preserving isolated spikes from fittings.
        radius=ideal+np.clip(radius-ideal,-.025,.025)
        r=np.linalg.norm(rim-center,axis=1)*(1-blend)+radius*blend
        rows.append(center+d*r[:,None])
    from scipy.ndimage import gaussian_filter
    sculpt=np.array(rows)
    smooth=gaussian_filter(sculpt,(1.25,1.35,0),mode=('nearest','wrap','nearest'))
    smooth[0]=sculpt[0]
    shell=grid(smooth)
    # Form a rolled, recessed edge whose inner lip is a distinct physical surface.
    rimCtr=rim[:-1].mean(0)
    inner=rimCtr+(rim-rimCtr)*.926-front*.006
    medial=rimCtr+(rim-rimCtr)*.968+front*.0015
    seal=grid(np.array([rim,medial,inner,inner-front*.009]))
    theta=np.linspace(0,np.pi/2,47)
    glass=np.array([rimCtr+(rim-rimCtr)*np.sin(t)+front*.055*np.cos(t) for t in theta])
    return shell,seal,grid(glass)
