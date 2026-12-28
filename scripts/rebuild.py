"""Cut a study from three clips. Python 3.10+ and FFmpeg with libx264, no GPU.

In a downloaded kit run: python rebuild.py
In this checkout run: python scripts/rebuild.py films/forest-delivery
To test a new shot: python rebuild.py --replace 2 rainy-path.mp4 --out rain.mp4
"""
import argparse
import json
from pathlib import Path
import re
import subprocess


def gain(file, target):
    """Level unequal production stems before adding them together."""
    log = subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',str(file),
                          '-af','volumedetect','-f','null','-'],check=True,
                         stderr=subprocess.PIPE,text=True,errors='replace').stderr
    mean = float(re.search(r'mean_volume: ([-.0-9]+)',log).group(1))
    peak = float(re.search(r'max_volume: ([-.0-9]+)',log).group(1))
    return min(target-mean,-2-peak)


def cut(folder,out,replace=None,music=None,fx=True):
    if out.exists():
        raise FileExistsError(f'Choose a new --out path to keep {out}')
    study=json.loads((folder/'study.json').read_text(encoding='utf8'))
    width,height=study['size']
    clips=[folder/f'0{i}.mp4' for i in range(1,4)]
    for slot,file in replace or []:
        if slot not in ('1','2','3'):
            raise ValueError('Replacement shot must be 1, 2 or 3')
        clips[int(slot)-1]=Path(file)
    tracks=[music or folder/'score.flac']
    if fx:
        tracks.extend([folder/'ambience.flac',folder/'cue.flac'])
    args=['ffmpeg','-nostdin','-n','-loglevel','error']
    for file in clips+tracks:
        args.extend(['-i',str(file)])
    filters=[]
    for i in range(3):
        # A precise five seconds per scene. Pad a short replacement with its last frame.
        filters.append(f'[{i}:v]setpts=PTS-STARTPTS,'
                       f'scale={width}:{height}:force_original_aspect_ratio=increase,'
                       f'crop={width}:{height},setsar=1,fps=16,'
                       f'tpad=stop_mode=clone:stop_duration=5,trim=end_frame=80,'
                       f'setpts=PTS-STARTPTS,format=yuv420p[v{i}]')
    filters.append('[v0][v1][v2]concat=n=3:v=1:a=0,fade=in:0:5,fade=out:226:14[v]')
    delay=round(1000*float(study['cueAt']))
    for i,file in enumerate(tracks):
        db=gain(file,[-19,-30,-26][i])
        effects=['afade=t=out:st=13.8:d=1.2',
                 'afade=t=in:d=0.45,afade=t=out:st=13:d=2',
                 f'atrim=duration=5.9,afade=t=in:d=0.12,afade=t=out:st=4.9:d=1,adelay={delay}:all=1'][i]
        filters.append(f'[{3+i}:a]aresample=48000,aformat=channel_layouts=stereo,'
                       f'volume={db:.2f}dB,{effects},apad=whole_dur=15,atrim=duration=15[a{i}]')
    labels=''.join(f'[a{i}]' for i in range(len(tracks)))
    filters.append(labels+f'amix=inputs={len(tracks)}:normalize=0,alimiter=limit=0.91:level=0:latency=1[a]')
    out.parent.mkdir(exist_ok=True,parents=True)
    subprocess.run(args+['-filter_complex',';'.join(filters),'-map','[v]','-map','[a]',
                         '-c:v','libx264','-preset','medium','-crf','16','-c:a','aac',
                         '-b:a','224k','-movflags','+faststart','-map_metadata','-1',str(out)],check=True)
    print(out.resolve())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('folder',nargs='?',type=Path,default=Path(__file__).resolve().parent)
    parser.add_argument('--replace',nargs=2,action='append',metavar=('SHOT','CLIP'))
    parser.add_argument('--music',type=Path)
    parser.add_argument('--no-effects',action='store_true')
    parser.add_argument('--out',type=Path,default=Path('my-cut.mp4'))
    opts=parser.parse_args()
    cut(opts.folder,opts.out,opts.replace,opts.music,not opts.no_effects)
