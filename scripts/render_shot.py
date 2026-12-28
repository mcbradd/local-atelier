"""Submit a trusted study graph to a running local ComfyUI. Python 3.10+.

Run beside the extracted JSON files. Try --dry-run before submitting.
    python render_shot.py 2 --port 8188 --prompt "A slow pan to the left."
    python render_shot.py 2 --stage frame --seed 330
    python render_shot.py cue --seed 550
"""
import argparse
import hashlib
import json
from pathlib import Path
import time
from urllib import request, error
import uuid


def run():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('shot', choices=['1','2','3','ambience','cue'])
    parser.add_argument('--stage', choices=['frame','motion'], default='motion')
    parser.add_argument('--port', type=int, default=8199)
    parser.add_argument('--prompt')
    parser.add_argument('--seed', type=int)
    parser.add_argument('--image', type=Path, help='Use your own WebP, JPEG or PNG instead of the supplied frame')
    parser.add_argument('--dry-run', action='store_true', help='Print the graph without a network request')
    parser.add_argument('--queue', action='store_true', help='Return immediately after getting a prompt ID')
    parser.add_argument('--folder', type=Path, default=Path(__file__).resolve().parent)
    args=parser.parse_args()
    name = f'{args.stage}-0{args.shot}' if args.shot.isdigit() else args.shot
    graph = json.loads((args.folder/(name+'.json')).read_text(encoding='utf8'))
    source = None
    for node in graph.values():
        params=node['inputs']
        if node['class_type']=='LoadImage':
            source = args.image or args.folder/Path(params['image']).name
            if source.suffix.lower() not in ('.webp','.png','.jpeg','.jpg'):
                parser.error('Use a WebP, PNG or JPEG image')
            data = source.read_bytes()
            filename='atelier-'+hashlib.sha256(data).hexdigest()[:20]+source.suffix.lower()
            params['image']=filename
        if args.seed is not None:
            for key in ['seed','noise_seed']:
                if key in params: params[key]=args.seed
        if args.prompt:
            for key in ['text','prompt']:
                if params.get(key): params[key]=args.prompt
    if args.image and not source:
        parser.error('The selected graph has no image input')
    if args.dry_run:
        print(json.dumps(graph,indent=2))
        return

    base=f'http://127.0.0.1:{args.port}/'
    def api(route,body=None,mime='application/json'):
        req=request.Request(base+route,body,{'Content-Type':mime})
        try:
            with request.urlopen(req,timeout=60) as res:
                return json.load(res)
        except error.HTTPError as exc:
            raise SystemExit(exc.read().decode(errors='replace')) from exc
        except error.URLError as exc:
            raise SystemExit(f'Check that ComfyUI is running at {base} ({exc.reason})') from exc

    if source:
        boundary=uuid.uuid4().hex
        payload=(f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{filename}"\r\n'
                 f'Content-Type: application/octet-stream\r\n\r\n').encode()+data+f'\r\n--{boundary}--\r\n'.encode()
        result=api('upload/image',payload,'multipart/form-data; boundary='+boundary)
        for node in graph.values():
            if node['class_type']=='LoadImage':
                node['inputs']['image']=result['name']
    job=api('prompt',json.dumps({'prompt':graph}).encode())['prompt_id']
    print(job,flush=True)
    if args.queue:
        return
    while True:
        record=api('history/'+job).get(job)
        if record:
            if record['status']['status_str']!='success':
                raise SystemExit('Render failed. Check the ComfyUI queue for this job.')
            for output in record['outputs'].values():
                for files in output.values():
                    if isinstance(files,list):
                        for file in files:
                            if isinstance(file,dict) and 'filename' in file:
                                print(Path(file.get('subfolder',''))/file['filename'])
            return
        time.sleep(2)


if __name__=='__main__':
    run()
