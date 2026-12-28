"""Recover the cliff's eroded depth and talus brightness from its exposed stratigraphy.

Dark vertical gullies retract the ridge face. Bottom deposits are treated separately
from upper ledges. Central rock hidden behind the car is completed procedurally.
"""
from fit import PUBLIC,SPARSE
import numpy as np,json,cv2
from scipy.ndimage import gaussian_filter,median_filter
from PIL import Image
data=json.loads((PUBLIC/'camera.json').read_text())
rgb=np.asarray(Image.open(SPARSE/'0296.png').convert('RGB'),float)/255
xx=np.arange(1280);ridge=np.interp(xx,*np.array(data['mesa']).T)
xs=np.linspace(0,1279,640)
heights=np.linspace(0,1,39)
y=301+(np.interp(xs,xx,ridge)-301)[None,:]*heights[:,None]
x=np.broadcast_to(xs,y.shape)
rock=cv2.remap(rgb,x.astype('float32'),y.astype('float32'),cv2.INTER_LINEAR)
l=rock@[.213,.715,.072];sm=gaussian_filter(l,(2.7,7.6));shadow=np.clip((sm-l)*2.8+.26,0,1)
# Only dimensions tied to depth or deposit coverage are retained.
deposit=np.clip((l-.29)*1.13,0,1)
for j in range(len(xs)):
    if 373<xs[j]<907:
        a=(xs[j]-373)/(907-373)
        for val in [shadow,deposit]:
            val[:,j]=val[:,185]*(1-a)+val[:,460]*a+np.sin(j*.74+heights*4)*.04
raw=np.uint8(np.clip(np.dstack([shadow,deposit]),0,1)*255+.5)
(PUBLIC/'strata.bin').write_bytes(raw.tobytes())
