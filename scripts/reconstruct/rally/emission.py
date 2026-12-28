"""Calibrate the pair of emitter histories in the pursuit from oxide extinction.

All runtime puffs are born at the wheel contacts. The source fit stores emission
strength and crosswind against birth time, never a density image or a timed texture.
"""
from fit import PUBLIC,SPARSE,imagepaths
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import interp1d
import cv2,json,numpy as np
from scipy.optimize import least_squares
def pursuit_cam(row):
    _,u,top,width=row
    D=1000*2.73/width+1.32
    return -(u-601)*D/1000,1.96+(top-362)*D/1000,D

def main():
    data=json.loads((PUBLIC/'camera.json').read_text());poses=np.array(data['pursuit'])
    films=imagepaths(339,431);tm=[];samples=[];Y=np.linspace(471,718,53);X=np.arange(1280)
    for n,f in films.items():
        if (n-339)%3==1:continue
        im=cv2.cvtColor(cv2.imread(str(f)),cv2.COLOR_BGR2RGB).astype(float)/255/min(1,18.55-n/24)
        frame=[]
        for side in [-1,1]:
            values=[]
            for y in Y:
                spread=(y-362)/110
                mid=601+((53+side*78)*spread)+side*11*(spread-1)
                # The dark separate central ruts contain very little red oxide.
                span=25+spread*32
                ix=abs(X-mid)<span
                if side<0:ix&=X<625+(y-465)*.16
                else:ix&=X>685+(y-465)*.47
                row=im[int(y)-2:int(y)+3].mean(0)
                oxide=np.maximum(0.,row[:,0]-row[:,2]-.10)
                weight=(oxide*ix)**1.4
                amount=weight.sum()/max(1,ix.sum())/0.51
                cx=(X*weight).sum()/max(1e-6,weight.sum())
                rad=(((X-cx)**2*weight).sum()/max(1e-6,weight.sum()))**.5
                values.append([amount,cx,rad])
            frame.append(values)
        tm.append((n-339)/24);samples.append(frame)
    samples=np.array(samples);tm=np.array(tm)
    cams=np.array([pursuit_cam(poses[np.argmin(abs(poses[:,0]-(339+t*24)))]) for t in tm])
    # Compare the persistence of a moving clump with a fixed contact release time.
    births=np.arange(-4,4.7,1/16)
    def profiles(params,full=False):
        speed,drift,height=params
        allrows=[]
        for j,s in enumerate([-1,1]):
            obs=[];ids=[];deltas=[];sizes=[]
            for i,t in enumerate(tm):
                cx,H,D=cams[i]
                d=(H-height)*1000/(Y-362)
                dist=D-d-1.32
                age=np.interp(dist, speed*np.linspace(0,5,201)+drift*(1-np.exp(-1.32*np.linspace(0,5,201))),np.linspace(0,5,201))
                birth=t-age
                vals=np.interp(births,birth[::-1],samples[i,j,:,0][::-1],left=np.nan,right=np.nan)
                xs=np.interp(births,birth[::-1],samples[i,j,:,1][::-1],left=np.nan,right=np.nan)
                rs=np.interp(births,birth[::-1],samples[i,j,:,2][::-1],left=np.nan,right=np.nan)
                depth=np.interp(births,birth[::-1],d[::-1],left=np.nan,right=np.nan)
                lateral=(xs-601)*depth/1000+cx-s*1.15
                obs.append(vals);deltas.append(lateral);sizes.append(rs*depth/1000)
            obs=np.array(obs)
            count=np.sum(np.isfinite(obs),axis=0)
            strength=np.nansum(obs,axis=0)/np.maximum(1,count)
            diff=obs-strength[None,:]
            if full:
                knots=[]
                for b,amp,k,xx,sz in zip(births,strength,count,np.array(deltas).T,np.array(sizes).T):
                    keep=np.isfinite(xx)&(abs(xx)<2)
                    lateral=np.median(xx[keep]) if np.any(keep) else .30*s
                    rad=np.nanmedian(sz) if np.isfinite(sz).any() else .22
                    if k:knots.append([round(b,5),round(float(amp),4),round(float(lateral),4),round(float(rad),4)])
                allrows.append(knots)
            else:allrows.append(np.nanmean(np.square(diff[:,count>5])))
        return allrows
    best=None
    for speed in np.arange(3.6,10.4,.6):
        for drift in [0.5,2.,3.5]:
            err=sum(profiles([speed,drift,.19]))
            if best is None or err<best[0]:best=(err,speed,drift)
    _,speed,drift=best
    curves=profiles([speed,drift,.19],True)
    (PUBLIC/'emission.json').write_text(json.dumps({'speed':speed,'drift':drift,'curves':curves},separators=(',',':')))
    print('pursuit motion fit',best,'wind and stream strength',np.percentile(np.array(curves[1])[:,1:],[10,50,90],axis=0))
if __name__=='__main__':main()
