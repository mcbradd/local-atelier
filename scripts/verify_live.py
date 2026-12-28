"""Check the published revision, then compare every site's byte stream to this checkout."""
import concurrent.futures, hashlib, subprocess, time, urllib.request
from check import verify
sha=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
base='https://mcbradd.github.io/local-atelier/'
def get(path):
    for i in range(4):
        try:
            with urllib.request.urlopen(base+path+'?v='+sha,timeout=50) as r:return r.read()
        except OSError:
            if i==3:raise
            time.sleep(3*(i+1))
assert get('revision.txt').decode().strip()==sha,'Pages revision differs'
assets=verify()
def match(path):
    if hashlib.sha256(get(path)).hexdigest()!=assets[path]:raise ValueError('Different bytes for '+path)
with concurrent.futures.ThreadPoolExecutor(6) as pool:list(pool.map(match,assets))
for name,checksum in assets.items():
    if name.endswith('index.html'):
        assert hashlib.sha256(get(name.removesuffix('index.html'))).hexdigest()==checksum,name
print('Verified',sha,base,len(assets),'identical assets and root page')
