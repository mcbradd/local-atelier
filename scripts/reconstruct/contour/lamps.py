"""Identify two warm pools of light on the bare studio wall."""
import numpy as np
from scipy.optimize import least_squares
from fit import rgb,FILES,save
def fit():
    rows=[]
    for i in sorted(t for t in FILES if 5<=t<80):
        a=rgb(i);ys,xs=np.mgrid[2:143:8,0:912:9]
        val=a[ys,xs,0]/255
        def model(p):
            total=np.full(xs.shape,p[0])
            for x,slope,w,amp,dy in p[1:].reshape(-1,5):
                total+=amp*np.exp(-.5*((xs-x-ys*slope)/(w+ys*.09))**2)*np.exp(-ys*dy)
            return total
        p=[.07,-70+(i/79)**3*260,-.3,55,.1,.0007,184+(i/79)**1.8*405,.5,78,.77,.003]
        lo=[.01,-450,-1.5,20,0,-.002,-60,-1.5,20,.1,-.002];hi=[.19,340,1.5,175,1.3,.02,820,1.5,190,1.3,.02]
        out=least_squares(lambda p:(model(p)-val).ravel(),p,bounds=(lo,hi),loss='soft_l1',f_scale=.03,max_nfev=80)
        rows.append([i,*np.round(out.x,5)])
    save('wall-lights',rows)
if __name__=='__main__':fit()
