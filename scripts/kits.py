"""Assemble small, offline film projects and local ComfyUI API examples."""
import json
from pathlib import Path
import shutil
from zipfile import ZipFile, ZipInfo


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def base(name):
    return read(Path('workflows',name+'.json'))


def recipes(study):
    for i,shot in enumerate(study['shots'],1):
        graph=base('rover-motion')
        graph['1']['inputs']['image']=f'0{i}.webp'
        graph['4']['inputs']['text']=shot['motion']
        graph['6']['inputs'].update(width=study['size'][0],height=study['size'][1],length=81)
        for step in ['10','14']:
            graph[step]['inputs']['noise_seed']=shot['seed']
        yield f'motion-0{i}',graph
        if i==1:
            graph=base(study['key'])
            graph['4']['inputs']['text']=shot['frame']
        else:
            graph=base('edit')
            graph['1']['inputs']['image']='01.webp'
            graph['10']['inputs']['prompt']=shot['frame']
            graph['13']['inputs']['seed']=shot['editSeed']
        yield f'frame-0{i}',graph
    for i,layer in enumerate(['ambience','cue']):
        graph=base('ignition')
        graph['3']['inputs']['text']=study['effects'][i]+', clean isolated natural sound, no speech or music'
        graph['5']['inputs']['seconds']=[15,6][i]
        graph['6']['inputs']['seed']=study['effectSeeds'][i]
        yield layer,graph


def notes(d):
    return f"""# {d['title']} / Local Atelier by Bradd McBrearty

{d['idea']}

## Edit without a GPU

Extract to a new directory. Open a terminal there. Use Python 3.10+ and
FFmpeg with libx264 on PATH. Leave the audio and video files beside the scripts.

    python rebuild.py
    python rebuild.py --replace 2 03.mp4 --replace 3 02.mp4 --out reverse-ending.mp4
    python rebuild.py --no-effects --out music-only.mp4

The first command writes my-cut.mp4. Each take is 81 frames. The editor uses
the first 80 at 16 fps, fits replacement footage by cropping or holding its
last frame, and uses the external soundtrack only. Adjust cueAt in study.json
to move the {d['effects'][1].lower()} sound from {d['cueAt']} seconds.
To change the original music, edit the {d['key']} entry in CUES in score.py.

    python -m pip install numpy scipy soundfile
    python score.py --out variation.flac
    python rebuild.py --music variation.flac --out variation.mp4

## Generate a different take

The JSON graphs use ComfyUI API format. Review the code and graphs before
running. The model files are separate. See the setup and model list at
https://github.com/mcbradd/local-atelier-tools and use a running local server.
Local Atelier uses port 8199. Add --port 8188 for the usual ComfyUI port.

    python render_shot.py 2 --dry-run
    python render_shot.py 2 --seed {d['shots'][1]['seed']+1}
    python render_shot.py 2 --stage frame --prompt "Reframe at eye level."
    python render_shot.py cue

Frame 1 uses Z-Image. Frames 2 and 3 are independent Qwen edits of 01.webp.
Motion uses Wan 2.2 and the corresponding still. Use --image file.png to
supply a replacement. Ambience and cue use Stable Audio 3 Small. The script
prints the result name under the server output directory. Pass the full
video path to rebuild.py --replace 2 and choose a new --out.

The takes and sound layers are the actual edit sources. The prompts are
teaching examples. Generation varies with the text, weights and hardware.
Check upstream model terms before reuse.

https://mcbradd.github.io/local-atelier/{d['slug']}/
"""


def kit(d,folder):
    source=Path('films',d['slug'])
    folder.mkdir(parents=True,exist_ok=True)
    entries=['study.json','ambience.flac','cue.flac','score.flac']
    entries.extend(f'0{i}.{ext}' for i in range(1,4) for ext in ['webp','mp4'])
    for name in entries+['film.mp4']:
        shutil.copyfile(source/name,folder/name)
    for name,graph in recipes(d):
        for node in graph.values():
            if node['class_type'].startswith('Save'):
                node['inputs']['filename_prefix']=d['slug']+'-'+name
        file=name+'.json'
        (folder/file).write_bytes((json.dumps(graph,indent=2)+'\n').encode())
        entries.append(file)
    for name in ['rebuild.py','score.py','render_shot.py']:
        (folder/name).write_bytes(Path('scripts',name).read_text(encoding='utf8').encode())
        entries.append(name)
    archive=folder/(d['slug']+'.zip')
    with ZipFile(archive,'w') as project:
        for name in sorted(entries+['README.md']):
            data=notes(d).encode() if name=='README.md' else (folder/name).read_bytes()
            info=ZipInfo(name)
            info.create_system=3
            info.external_attr=0o100644<<16
            project.writestr(info,data)
    return f'{archive.stat().st_size/1e6:.1f} MB'
