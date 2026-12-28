"""Cut the reel from local motion shots, the turntable and the simulated discharge."""
import subprocess
from pathlib import Path
base=Path('site/media')
shots=[('salt',2.72),('pilot',3.00),('orbit',3.2),('discharge',1.60),('rover',3.55),('pursuit',4.5)]
sounds=['score','wind','servo','ignition']
inputs=[]
for n,d in shots:inputs+=['-i',str(base/(n+'.mp4'))]
for n in sounds:inputs+=['-i',str(base/(n+'.mp3'))]
filters=[]
for i,(n,d) in enumerate(shots):
    filters.append(f'[{i}:v]trim=duration={d},setpts=PTS-STARTPTS,scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,setsar=1,fps=24,format=yuv420p[v{i}]')
filters+=[''.join(f'[v{i}]' for i in range(len(shots)))+'concat=n=6:v=1:a=0,fade=t=in:d=0.22,fade=t=out:st=17.55:d=1[v]',
    '[6:a]atrim=duration=18.58,volume=0.67,afade=t=out:st=16.65:d=1.88[score]',
    '[7:a]atrim=duration=4.8,afade=t=out:st=3:d=1.8,volume=0.22[wind]',
    '[8:a]atrim=duration=3,volume=0.42,adelay=5600:all=1[click]',
    '[9:a]volume=0.52,adelay=9550:all=1[engine]',
    '[score][wind][click][engine]amix=inputs=4:duration=first:normalize=0,alimiter=limit=0.91:level=0[a]']
subprocess.run(['ffmpeg','-loglevel','error','-y',*inputs,'-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-c:v','libx264','-preset','medium','-crf','17','-c:a','aac','-b:a','224k','-movflags','+faststart',str(base/'reel.mp4')],check=True)
