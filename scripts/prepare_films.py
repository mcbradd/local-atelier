"""Import the selected local takes without their private run records.

Run from the repository root. Existing exports are preserved. To cut a variation
use rebuild.py with a new output name. This script is only for the authoring rig.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path
from rebuild import cut

source = Path(os.getenv('ATELIER_HOME',r'G:\Atelier'))/'output'


def export(file, target, *args):
    if target.exists() or not file.exists():
        return
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-n','-i',str(file),
                    '-map_metadata','-1',*args,str(target)],check=True)


for folder in sorted(Path('films').iterdir()):
    if not (folder/'study.json').is_file():
        continue
    key=json.loads((folder/'study.json').read_text(encoding='utf8'))['key']
    if not (folder/'01.webp').exists():
        shutil.copyfile(Path('site/media',key+'.webp'),folder/'01.webp')
    for i in range(1,4):
        if i>1:
            export(source/f'takes-{key}-{i}_00001_.png',folder/f'0{i}.webp',
                   '-c:v','libwebp','-lossless','1')
        export(source/f'film-{key}-{i}_00001_.mp4',folder/f'0{i}.mp4',
               '-c','copy','-movflags','+faststart')
    for i,name in enumerate(['ambience','cue']):
        export(source/f'foley-{key}-{i}_00001.flac',folder/(name+'.flac'),'-c','copy')
    if len(list(folder.glob('0?.mp4')))==3 and not (folder/'film.mp4').exists():
        cut(folder,folder/'film.mp4')
    print(folder.name, len(list(folder.glob('0?.mp4'))),'shots')
