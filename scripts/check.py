"""Validate the public bundle and graph templates with only the standard library."""
import ast, hashlib, json, re, struct
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse
from zipfile import ZipFile
from portfolio import build, FILMS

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
        for key in ('src','href','srcset','poster'):
            if key in a:self.refs.append(a[key])

def verify():
    site=Path('site')
    public=build()
    guide=(public/'local-atelier.md').read_text(encoding='utf8')
    tools='https://github.com/mcbradd/local-atelier-tools'
    assert tools in guide and (public/'production-research.md').is_file()
    assert 'git clone '+tools+'.git' in (public/'index.html').read_text(encoding='utf8')
    pages={}
    for page in public.rglob('*.html'):
        html=Page()
        html.feed(page.read_text(encoding='utf8'))
        assert tools in html.refs,page
        assert not any('local-atelier-tools-tools' in ref for ref in html.refs),page
        pages[page.resolve()]=html
    assert len(pages)==7 and (public/'lab/index.html').resolve() in pages
    results=json.loads((public/'lab/results.json').read_text())
    for slug in FILMS:
        assert results[slug]['27']==[80,160]
        for i in (1,2,3):
            for size in (1024,1536,"Atelier"):
                assert (public/'lab'/f'{slug}{i}-{size}.png').read_bytes().startswith(b'\x89PNG')
    for base in (f'robot{i}' for i in range(6)):
        for suffix in ('','-1024','-1536','-Atelier'):
            assert (public/'lab'/f'{base}{suffix}.png').is_file()
    for name in ('target','target1','target2'):
        assert (public/'lab'/f'{name}.png').is_file()
    for clip in ('first','second'):
        assert (public/'lab'/f'{clip}.mp4').read_bytes()[4:8]==b'ftyp'
    for name in ('box4','box6','rig','timing','pilot'):
        assert json.loads((public/'lab'/f'{name}.json').read_text())
    for page,html in pages.items():
        for ref in html.refs:
            url=urlparse(ref)
            if url.scheme:
                assert url.scheme in ('https','mailto'),ref
                continue
            target=(page.parent/url.path).resolve() if url.path else page
            if target.is_dir():target=target/'index.html'
            assert target.is_relative_to(public.resolve()) and target.is_file(),(page,ref)
            if url.fragment:assert url.fragment in pages[target].ids,(page,ref)
    for slug in FILMS:
        folder=public/slug
        with ZipFile(folder/(slug+'.zip')) as z:
            assert len(z.namelist())==22 and z.testzip() is None
            for name in z.namelist():
                if name!='README.md':assert z.read(name)==(folder/name).read_bytes()
        data=(folder/'film.mp4').read_bytes()
        assert data[4:8]==b'ftyp' and b'avc1' in data and b'mp4a' in data
        for path in folder.glob('*.json'):
            if path.name=='study.json':continue
            g=json.loads(path.read_text(encoding='utf8'))
            assert any(n['class_type'].startswith('Save') for n in g.values())
            for node in g.values():
                inputs=node['inputs']
                if node['class_type']=='LoadImage':assert (folder/inputs['image']).is_file()
                assert not any(str(x).startswith(('[YOUR ','[MOTION ')) for x in inputs.values())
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
    for path in public.rglob('*'):
        if not path.is_file():continue
        data=path.read_bytes()
        assert 0<len(data)<40*1024**2,path
        assert not any(marker in data for marker in [b'C:\\Users\\',b'G:\\Atelier',b'PRIVATE KEY-----',b'github_pat_',b'hf_token']),path
        if path.suffix in ['.glb','.mp4','.png','.webp','.flac','.mp3']:
            assert b'CLIPTextEncode' not in data and b'"class_type"' not in data,path
        assets[path.relative_to(public).as_posix()]=hashlib.sha256(data).hexdigest()
    print(f'{len(assets)} publication files, {len(models)} pinned models, {len(list(Path("workflows").glob("*.json")))} workflow templates verified')
    return assets
if __name__=='__main__':verify()
