"""Fit an open hand and closed-knuckle donor using privately isolated skin and the local Pixal model."""
import json,shutil,subprocess,sys
from fit import WORK,ROOT,rgb,readmask,clean,dilate
from PIL import Image
import numpy as np
import cv2

def isolate(i):
    a=rgb(i);y,x=np.indices(a.shape[:2])
    if i==80:
        m=readmask(i);mask=m['hand']|dilate(m['signet'],7);mask=cv2.morphologyEx(mask.astype('u1'),cv2.MORPH_CLOSE,np.ones((7,7),'u1')).astype(bool)
        hole=dilate(m['signet'],25)|(((x-506)/76)**2+((y-399)/53)**2<1)
        a=clean(a,hole)
    else:
        poly=np.int32([[42,607],[94,552],[130,457],[149,349],[164,266],[190,226],[234,199],[270,148],[302,119],[390,111],[459,89],[475,107],[477,122],[508,150],[518,157],[550,151],[582,170],[607,197],[631,226],[636,263],[658,278],[680,303],[682,367],[688,409],[689,537],[684,607]])
        seed=cv2.fillPoly(np.zeros(a.shape[:2],'u1'),[poly],1)
        gc=np.full(seed.shape,cv2.GC_BGD,'u1')
        gc[dilate(seed,29)]=cv2.GC_PR_BGD;gc[seed>0]=cv2.GC_PR_FGD
        core=cv2.erode(seed,np.ones((19,19),'u1'))>0;gc[core]=cv2.GC_FGD
        cv2.grabCut(a,gc,None,np.zeros((1,65)),np.zeros((1,65)),6,cv2.GC_INIT_WITH_MASK)
        mask=(gc==1)|(gc==3)
        hole=(((x-423)/44)**2+((y-394)/55)**2<1)&(x<457)&(y>334)
        a=clean(a,hole)
    # Extrapolate beyond the picture crop to give the generator a complete wrist.
    lastrow=np.max(np.where(mask)[0]);mask[lastrow:]=mask[lastrow];ext=155;last=np.where(mask[-1])[0];l,r=last.min(),last.max(); extra=np.zeros((ext,912,3),'u1')+232
    for j in range(ext):
        t=j/ext;left=int(l+(r-l)*.12*t);right=int(r-(r-l)*.22*t)
        strip=cv2.resize(a[605-int(j*.16):606-int(j*.16),l:r],(right-left,1))
        extra[j,left:right]=strip
    photo=np.vstack([np.where(mask[...,None],a,232),extra])
    Image.fromarray(photo).save(WORK/f'isolated-{i}.png')
    np.save(WORK/f'hand-mask-{i}.npy',mask)
def run(i):
    dest=WORK/f'hand-{i}.glb'
    if i in (80,159):
        sys.path.insert(0,str(ROOT))
        import atelier
        # Retain the approved matte. Automatic background removal picked
        # the negative space inside the fingers of the original open-palm donor.
        a=np.array(Image.open(WORK/f'isolated-{i}.png'));mask=np.any(a!=232,axis=2)
        b=np.zeros((1024,1024,3),'u1')
        h,w=a.shape[:2];size=int(max(w,h)*1.10)
        s=1024/size;res=cv2.resize(np.where(mask[...,None],a,0),(round(w*s),round(h*s)))
        yy=(1024-res.shape[0])//2;xx=(1024-res.shape[1])//2
        b[yy:yy+res.shape[0],xx:xx+res.shape[1]]=res
        img=WORK/f'known-matte-{i}.png';Image.fromarray(b).save(img)
        graph=atelier.mesh(atelier.stage(img),923,f'contour-matte-hand-{i}',48000,pixal=True)
        del graph['2'],graph['3'],graph['4']
        for node in graph.values():
            for key,value in node['inputs'].items():
                if value==['4',0]:node['inputs'][key]=['1',0]
        (WORK/f'known-matte-recipe-{i}.json').write_text(json.dumps(graph,indent=2))
        out=atelier.submit(graph)
        shutil.copyfile(next(x for x in out if x.endswith('.glb')),dest)
        return
    if dest.exists():return
    proc=subprocess.run(['G:/Atelier/env/Scripts/python.exe',str(ROOT/'atelier.py'),'pixal','--input',str(WORK/f'isolated-{i}.png'),'--seed',str(843+i),'--faces','48000','--name',f'contour-hand-{i}'],check=True,capture_output=True,text=True)
    result=json.loads(proc.stdout.strip().splitlines()[-1]);print(result,flush=True)
    shutil.copyfile(next(p for p in result['files'] if p.lower().endswith('.glb')),dest)
if __name__=='__main__':
    for key in [80,159]:
        isolate(key);run(key)



