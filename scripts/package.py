"""Package only selected, explicitly named exports from the production session."""
import os,subprocess,shutil,json
from pathlib import Path
root=Path(os.getenv('ATELIER_HOME',r'G:\Atelier'))
source=root/'output'
public=Path('site/media')
public.mkdir(parents=True,exist_ok=True)
def ff(*args):
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y',*map(str,args)],check=True)
def still(name,path,w=1600,q=91):
    ff('-i',path,'-map_metadata','-1','-vf',f"scale='min({w},iw)':-1",'-c:v','libwebp','-quality',q,public/(name+'.webp'))
def sound(name):
    ff('-i',source/(name+'_00001.flac'),'-map_metadata','-1','-c:a','libmp3lame','-b:a','224k',public/(name+'.mp3'))
for name in ['pilot','salt','rover','wake','crab','quay','canopy','crystal','shrine']:
    still(name,source/(name+'_00001_.png'))
    still(name+'-sm',source/(name+'_00001_.png'),620,82)
still('refit',source/'refit_00001_.png',1024,95)
for name in ['score','servo','ignition','wind']:sound(name)
for name in ['survey','pixal']:
    shutil.copyfile(source/(name+'_00001_.glb'),public/(name+'.glb'))
    still(name,source/(name+'-rig/0000.png'))
for name in ['enamel','salt']:
    still(name+'-rig',source/(name+'-rig/0000.png'))
    for tex in ['normal','color','orm','height']:
        still(name+'-'+tex,source/'maps'/name/(tex+'.png'),1024,96)
for key in ['pilot','salt','rover','pursuit','rush-navigator','rush-rover','rush-scout','rush-station']:
    src=source/(key+('-motion' if key in ('pilot','salt','rover') else '')+'_00001_.mp4')
    ff('-i',src,'-map_metadata','-1','-c','copy','-movflags','+faststart',public/(key+'.mp4'))
for name in ['discharge.mp4','discharge-8x8.png']:shutil.copyfile(source/'fx'/name,public/name)
ff('-ss',.6,'-i',public/'discharge.mp4','-frames:v',1,'-quality','90',public/'fx.webp')
ff('-i',source/'cutout_00001_.png','-c:v','libwebp','-quality',95,public/'cutout.webp')
