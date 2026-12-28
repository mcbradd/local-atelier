"""Build the two opening sets from released observations and a local helmet donor."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CANONICAL='https://raw.githubusercontent.com/google-ai-edge/mediapipe/a908d668c730da128dfa8d9f6bd25d519d006692/mediapipe/modules/face_geometry/data/canonical_face_model.obj'
DIGEST='8bac80443397e113f41a8b565ea72c59390bc031d9defab289dba7bc0c54e618'

def run():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',required=True,type=Path,help='Private folder for model input, intermediate fits and diagnostics.')
    p.add_argument('--tracking',required=True,type=Path,help='Released tracking root containing salt-circuit/indices.json.')
    p.add_argument('--out',type=Path,default=ROOT/'portfolio/realtime/data/salt-circuit/station')
    p.add_argument('--atelier-python',type=Path,help='Generate a missing helmet.glb using this local Atelier environment.')
    args=p.parse_args();work=args.work.resolve();work.mkdir(exist_ok=True,parents=True)
    env=dict(os.environ,TEMP=str(work),TMP=str(work),NUMBA_CACHE_DIR=str(work/'numba'),
             ATELIER_CAPTURE_TRACKING=str(args.tracking.resolve()),PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1')
    def python(name,*values):
        subprocess.run([sys.executable,str(HERE/(name+'.py')),*map(str,values)],env=env,check=True)
    canonical=work/'canonical_face_model.obj'
    if not canonical.exists():
        with urllib.request.urlopen(CANONICAL,timeout=30) as response:canonical.write_bytes(response.read())
    if hashlib.sha256(canonical.read_bytes()).hexdigest()!=DIGEST:raise ValueError('Incorrect canonical mesh')
    released=ROOT/'.local/realtime/calibration/salt-circuit'
    if not {16,84}.issubset(json.loads((released/'indices.json').read_text())):raise ValueError('Missing released keys')
    if not (work/'helmet.glb').exists():
        if not args.atelier_python:raise FileNotFoundError('Supply the private Pixal helmet.glb or --atelier-python')
        python('isolate',released/'0084.png',work/'helmet-input.png')
        job=subprocess.run([str(args.atelier_python),str(ROOT/'atelier.py'),'pixal','--input',str(work/'helmet-input.png'),
                            '--seed','684','--faces','52000','--name','realtime-station-helmet'],env=env,check=True,capture_output=True,text=True)
        result=json.loads(job.stdout.strip().splitlines()[-1]);glb=next(Path(f) for f in result['files'] if f.lower().endswith('.glb'))
        shutil.copyfile(glb,work/'helmet.glb');(work/'pixal-result.json').write_text(json.dumps(result,indent=2))
    python('helmet_fit',work,released/'0084.png')
    python('station',work,released/'0016.png',args.out/'flats')
    python('pilot',work,released/'0084.png',args.out/'pilot')
    python('motion',work,args.out)
    python('eyelid',args.out/'pilot')
    for license in ('MediaPipe-LICENSE.txt','MediaPipe-NOTICE.txt'):
        source=ROOT/'portfolio/realtime/data/salt-circuit/station/pilot'/license
        dest=args.out/'pilot'/license
        if source.resolve()!=dest.resolve():shutil.copyfile(source,dest)
if __name__=='__main__':run()
