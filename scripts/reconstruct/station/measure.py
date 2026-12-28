"""Measure native calibration RGB independently within the opening shots' features."""
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from paths import observations
def measure(path):
    files=observations('salt-circuit')
    rois=[{'sky':(0,0,900,258),'west-dish':(97,348,221,503),'near-dish':(455,261,650,491),'pylons':(701,0,1233,430),'dust':(817,347,1250,529),'walker':(414,519,449,583),'reflections':(0,581,1000,720)},
          {'enamel':(925,6,1130,358),'face':(727,203,892,417),'near-eye':(786,241,853,285),'visor':(642,135,922,434),'suit':(787,540,1240,719),'sky':(0,0,605,500),'salt':(0,508,635,720)}]
    rows=[]
    for frame,f in sorted(files.items()):
        p=path/'preview'/f'{frame}_0_0_final.png'
        if frame>=138 or not p.exists():continue
        a=np.asarray(Image.open(f).convert('RGB'),dtype=float);b=np.asarray(Image.open(p).convert('RGB'),dtype=float)
        delta=np.abs(a-b)/2.55
        def metric(box):
            x,y,r,d=box;return round(float(delta[y:d,x:r].mean()),5)
        rows.append(dict(frame=frame,full=metric((0,0,1280,720)),**{name:metric(box) for name,box in rois[int(frame>=66)].items()}))
    (path/'calibration-rgb.json').write_text(json.dumps(rows,indent=1))
    for a,b in [(0,66),(66,138)]:
        group=[r for r in rows if a<=r['frame']<b]
        if group:
            print(a,len(group),{k:np.round(np.percentile([r[k] for r in group],[50,95,100]),3).tolist() for k in group[0] if k!='frame'})
if __name__=='__main__':measure(Path(sys.argv[1]))
