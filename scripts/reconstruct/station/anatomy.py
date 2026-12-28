"""Register a symmetric anatomical face to measured eye, mouth, and nose landmarks.

Uses the Apache-2.0 MediaPipe canonical face topology, fetched separately by the
operator or build script. Coordinates are first fit in 3D, then the metric shape
receives a smooth subject-specific correction at observed landmarks.
"""
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import RBFInterpolator
from scipy.spatial.transform import Rotation
from surface import project,norm
POINTS={1:(733,338),4:(730,322),2:(754,350),327:(788,339),326:(773,343),
        168:(757,245),6:(753,262),195:(746,293),5:(737,311),
        33:(737,274),133:(758,276),159:(744,269),145:(745,279),
        263:(839,264),362:(793,264),386:(811,255),374:(814,273),
        291:(813,390),61:(753,386),0:(761,380),13:(769,390),14:(770,393),17:(773,402),
        152:(803,441),199:(788,429),10:(778,181),300:(845,235),70:(731,246)}
def load(s):
    lines=(s.folder/'canonical_face_model.obj').read_text().splitlines()
    model=np.array([l.split()[1:] for l in lines if l.startswith('v ')],float)
    uv=np.array([l.split()[1:] for l in lines if l.startswith('vt ')],float)
    faces=np.array([[tuple(int(i)-1 for i in a.split('/')[:2]) for a in l.split()[1:]] for l in lines if l.startswith('f ')])
    indices=list(POINTS);measured=np.array(list(POINTS.values()))
    def physical(p):
        yaw,pitch,roll,scale,stretch,tx,ty=p
        v=model*[1,stretch,1]@Rotation.from_euler('yxz',[yaw,pitch,roll],degrees=True).as_matrix().T
        return v*[scale,-scale,-scale]+[tx,ty,.973]
    def objective(p):
        return (project(physical(p)[indices],s.K)-measured).ravel()
    p=least_squares(objective,[-52,4,0,.015,1,.139,-.028],bounds=([-85,-28,-20,.009,.65,-.05,-.2],[-20,30,25,.025,1.4,.35,.2]),loss='soft_l1',f_scale=5).x
    v=physical(p)
    delta=measured-project(v[indices],s.K)
    # Compact radial correction fades across the unobserved cranial region.
    d=np.linalg.norm(model[:,None]-model[indices],axis=2)
    A=np.exp(-(d/1.9)**2)
    shift=A@np.linalg.solve(A[indices]+np.eye(len(indices))*.05,delta)
    v[:,:2]+=shift*v[:,2,None]/s.F
    # Preserve an uninterrupted eye surface under moving lids. Closed mouth is
    # bridged by the inner lip contours, the eyeballs fill the eyelid apertures.
    ind,rev=np.unique(faces.reshape(-1,2),axis=0,return_inverse=True)
    pUV=uv[ind[:,1]].copy();pUV[:,1]=1-pUV[:,1]
    return (v[ind[:,0]],rev.reshape(-1,3),pUV),v
