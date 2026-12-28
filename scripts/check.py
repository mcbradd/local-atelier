"""Validate the public bundle and graph templates with only the standard library."""
import ast, hashlib, json, re, struct
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.refs=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:
            assert a['id'] not in self.ids,a['id']
            self.ids.add(a['id'])
        for key in ('src','href','srcset'):
            if key in a:self.refs.append(a[key])

def verify():
    site=Path('site')
    html=Page()
    html.feed((site/'index.html').read_text(encoding='utf8'))
    for ref in html.refs:
        if ref.startswith('#'):assert ref[1:] in html.ids,ref
        elif not urlparse(ref).scheme:assert (site/ref).is_file(),ref
    for path in [Path('atelier.py'),*Path('scripts').glob('*.py')]:ast.parse(path.read_text(encoding='utf8'))
    models=json.loads(Path('scripts/models.json').read_text(encoding='utf-8-sig'))
    assert len(set(m['id'] for m in models))==len(models)
    assert len(set(m['path'] for m in models))==len(models)
    for m in models:
        assert re.fullmatch(r'https://huggingface\.co/[^/]+/[^/]+/resolve/[0-9a-f]{40}/.+',m['url']),m
        assert re.fullmatch('[a-f0-9]{64}',m['sha256'])
        assert m['size']>0 and '..' not in m['path'] and not m['path'].startswith('/')
    for path in Path('workflows').glob('*.json'):
        graph=json.loads(path.read_text(encoding='utf8'))
        assert any(n['class_type'].startswith('Save') for n in graph.values())
        for n in graph.values():
            for k,v in n['inputs'].items():
                if isinstance(v,list):assert v[0] in graph and isinstance(v[1],int),path
                if isinstance(v,str) and v.endswith('.safetensors'):assert any(m['path'].endswith('/'+v) for m in models),v
                if k in ('text','prompt','tags','lyrics'):assert v in ('','[YOUR PROMPT]','[MOTION PROMPT]','[YOUR EDIT]','[Instrumental]'),path
    shots=['rush-navigator','rush-rover','rush-scout','rush-station']
    for name in shots:
        recipe=json.loads(Path('workflows',name+'.json').read_text())
        image=recipe['1']['inputs']['image']
        assert image==name.removeprefix('rush-')+'.png'
        assert (site/'assets/plates'/image).is_file(),image
    for name in ['reel','salt','orbit','rover','pilot','pursuit','discharge',*shots]:
        data=(site/'media'/f'{name}.mp4').read_bytes()
        assert data[4:8]==b'ftyp' and b'avc1' in data
        if name=='reel':assert b'mp4a' in data
    for name,count in [('pixal',41998),('survey',55000)]:
        data=(site/'media'/f'{name}.glb').read_bytes()
        magic,version,total,n=struct.unpack_from('<4sIII',data)
        assert (magic,version,total)==(b'glTF',2,len(data))
        obj=json.loads(data[20:20+n])
        assert sum(obj['accessors'][p['indices']]['count'] for m in obj['meshes'] for p in m['primitives'])==3*count
        assert obj['images'] and 'baseColorTexture' in obj['materials'][0]['pbrMetallicRoughness']
    assets={}
    for path in site.rglob('*'):
        if not path.is_file():continue
        data=path.read_bytes()
        assert 0<len(data)<40*1024**2,path
        assert not any(marker in data for marker in [b'C:\\Users\\',b'G:\\Atelier',b'CLIPTextEncode',b'127.0.0.1:8199',b'github_pat_',b'hf_token']),path
        assets[path.relative_to(site).as_posix()]=hashlib.sha256(data).hexdigest()
    print(f'{len(assets)} publication files, {len(models)} pinned models, {len(list(Path("workflows").glob("*.json")))} workflow templates verified')
    return assets
if __name__=='__main__':verify()
