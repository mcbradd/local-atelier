from pathlib import Path
import argparse,json,cv2,numpy as np
from scipy.ndimage import median_filter
arguments=argparse.ArgumentParser(description="Fit the rigid water block in the physical water plane")
for name in ('calibration','stage','output'):arguments.add_argument(name,type=Path)
args=arguments.parse_args()
root=args.calibration
access=json.loads((root/'indices.json').read_text())
cams=json.loads(args.stage.read_text())['camera']
out=[]
for shot in [0,1]:
 samples=[]
 for f in access[::3]:
  if f<5 or f//80!=shot:continue
  b,g,r=cv2.imread(str(root/f'{f:04}.png')).astype('float32').transpose(2,0,1)
  mask=(g-r>22)&(b-r>27)&(g>128 if shot==0 else g>55)&(b>147 if shot==0 else b>81)&(g>b*.64)
  y,x=np.where(mask);a,e,s,u,v=cams[f]
  i=(x-u)/s;d=((y-v)/s)/np.sin(e)
  xx=i*np.cos(a)-d*np.sin(a);zz=i*np.sin(a)+d*np.cos(a)
  theta=np.arctan2(zz,xx)
  span=[]
  for deg in range(0,360,5):
   angle=np.radians(deg);dtheta=np.abs(np.arctan2(np.sin(theta-angle),np.cos(theta-angle)))
   rr=np.hypot(xx,zz)[dtheta<.011]
   maxr=2.4/max(abs(np.cos(angle)),abs(np.sin(angle)))
   span.append(np.percentile(rr,98.8) if len(rr)>5 and rr.max()>maxr*.85 else np.nan)
  samples.append(span)
 truth=np.array(samples)
 d=np.nanmedian(truth,axis=0)
 baseline=2.4/np.max(abs(np.c_[np.cos(np.radians(np.arange(0,360,5))),np.sin(np.radians(np.arange(0,360,5)))]),axis=1)
 d=np.where(np.isfinite(d),d,baseline)
 radius=baseline+median_filter(np.clip(d-baseline,-.26,.14),3,mode='wrap')*.79
 result=np.round(np.c_[np.cos(np.radians(np.arange(0,360,5)))*radius,np.sin(np.radians(np.arange(0,360,5)))*radius],4)
 print(shot,result[::9])
 if shot==1:
  # The storm block has four straight sides. Register the three exposed
  # corners directly in both endpoint views and complete the parallelogram.
  corners=[]
  for f,xy in [(80,[[123,360],[481,542],[809,376]]),(159,[[78,364],[489,567],[867,376]])]:
   if f not in access:raise ValueError('Missing approved endpoint')
   a,e,sc,u,v=cams[f];xy=np.array(xy,float)
   lateral=(xy[:,0]-u)/sc;front=(xy[:,1]-v)/(sc*np.sin(e))
   corners.append(np.stack([lateral*np.cos(a)-front*np.sin(a),lateral*np.sin(a)+front*np.cos(a)],axis=1))
  back,near,right=np.mean(corners,axis=0);result=np.round([back,near,right,back+right-near],4)
 out.append(result.tolist())
args.output.write_text(json.dumps(out,separators=(',',':'))+'\n')
