"""Render the film index, breakdowns and reproducible project downloads for Pages."""
from html import escape as esc
from pathlib import Path
import shutil
import tempfile
from kits import base, kit, read

ARCHIVE='https://github.com/mcbradd/local-atelier/blob/main/'
REPO='https://github.com/mcbradd/local-atelier-tools'
WEB='https://mcbradd.github.io/local-atelier/'
CODE=REPO+'/blob/main/'
FILMS=['forest-delivery','last-orders','contour','still-water']
SALT='salt-circuit'
ARROW='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 12h17m-8-8 8 8-8 8"/></svg>'
BACK='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M21 12H4m8-8-8 8 8 8"/></svg>'
UP='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 21V4m-8 8 8-8 8 8"/></svg>'
SLIDE='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M2 12h20M8 6l-6 6 6 6m8-12 6 6-6 6"/></svg>'
EXT='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 19 19 5M5 5h14v14"/></svg>'
DOWN='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 2v14m-6-6 6 6 6-6M3 21h18"/></svg>'
PLAY='<svg aria-hidden="true" class="triangle" viewBox="0 0 24 24"><path d="M6 3 21 12 6 21Z"/></svg>'
SETUP=r"""git clone https://github.com/mcbradd/local-atelier-tools.git
Set-Location local-atelier-tools
$env:ATELIER_HOME = "$HOME\Atelier"
$env:ATELIER_LIBRARY = "$HOME\AI\models"
$python = "$env:ATELIER_HOME\env\Scripts\python.exe"
./scripts/setup.ps1 -Root $env:ATELIER_HOME -Library $env:ATELIER_LIBRARY"""
ALTS={
    'canopy':'A small frog in a knitted sweater carries a strawberry on its back.',
    'quay':'A tiny floating noodle shop sits on a square of bright water.',
    'crystal':'An emerald set in carved gold rests on a slab of volcanic rock.',
    'shrine':'An ink heron towers over a boat beneath a red sun.'
}


def shell(content,title,description,image,root=''):
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · Bradd McBrearty</title>
<meta name="description" content="{esc(description)}">
<meta property="og:title" content="{esc(title)} · Bradd McBrearty">
<meta property="og:image" content="{WEB}{image}">
<meta name="theme-color" content="#fcfcf9">
<link rel="icon" href="{root}salt-circuit/mark.svg">
<link rel="preload" href="{root}salt-circuit/fonts/anton.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}atelier.css"><script src="{root}atelier.js" defer></script>
</head><body id="top">
<a class="skip" href="#main">Skip to content</a>
<aside style="text-align:center;background:#18212a;color:white;padding:8px;font:15px/1.5 sans-serif">Film archive · <a style="color:white;text-decoration:underline" href="https://github.com/mcbradd/local-atelier-tools">Local Atelier development moved to local-atelier-tools ↗</a></aside>
<header><a class="brand" href="{root or './'}"><i aria-hidden="true"></i>Bradd McBrearty</a>
<nav aria-label="Main"><a href="{root}#films">{'All films' if root else 'Films'}</a>
<a href="{root}#workflows">Workflows</a><a href="{root}#setup">Setup</a><a href="{REPO}">GitHub {EXT}</a></nav></header>
<main id="main">{content}</main>
<footer><div><h2>Bradd McBrearty</h2><p>I build visual worlds and tools for games. I made these studies with Codex assistance for generation, code and presentation.</p></div>
<div><a href="mailto:bradd.mcbrearty@gmail.com">bradd.mcbrearty@gmail.com {EXT}</a>
<a href="{REPO}">Source on GitHub {EXT}</a><a href="#top">Back to top {UP}</a></div></footer>
</body></html>
"""


def snippet(command):
    return f'<div class="sample"><pre><code>{esc(command)}</code></pre><button class="copy" aria-live="polite">Copy</button></div>'


def cinema(movie,poster,title,alt,home=False):
    label=f'<span>{title}<small>Watch film · 00:15</small></span>' if home else '<span>Play film</span>'
    return f"""<div class="cinema">
<video preload="none" controls playsinline src="{movie}" poster="{poster}" aria-label="{title}, 15 seconds, music and sound effects"></video>
<button class="cover"><img fetchpriority="high" src="{poster}" alt="{alt}"><span class="cover-copy"><i>{PLAY}</i>{label}</span></button></div>"""


def lineup(studies):
    links=[(d['slug'],d['title'],d['craft'],d['key'],15) for d in studies]
    links.append((SALT,'Salt Circuit','Sci-fi rally, 3D & VFX','pilot',19))
    return ''.join(f"""<a href="{slug}/" class="entry"><img src="salt-circuit/media/{img}-sm.webp" alt="">
<span><strong>{title}</strong><small>{esc(craft)}</small></span><time>00:{seconds}</time>{ARROW}</a>"""
                   for slug,title,craft,img,seconds in links)


def tools():
    models=read('scripts/models.json')
    buttons,panels=[],[]
    for i,(label,title,method,guide,args,source,poster,url,cta) in enumerate(read('portfolio/recipes.json')):
        buttons.append(f'<button aria-pressed="{str(i==0).lower()}" aria-controls="recipe-{i}">{label}</button>')
        if 'films/' in args or 'site/media/' in args:
            args=args.replace('films/', '../film-archive/films/').replace('site/media/', '../film-archive/site/media/').replace('scripts/rebuild.py','../film-archive/scripts/rebuild.py')
        terminal='& $python '+('' if args.startswith('../film-archive/scripts/') else 'atelier.py ')+args
        install=''
        if source.endswith('.py'):
            base_url=ARCHIVE if source=='scripts/rebuild.py' else CODE
            doc=f'<a href="{base_url}{source}">{Path(source).name} {EXT}</a>'
        else:
            graph=base(source)
            needed={v for n in graph.values() for v in n['inputs'].values() if isinstance(v,str) and v.endswith('.safetensors')}
            weights=[m for m in models if Path(m['path']).name in needed]
            assert len(weights)==len(needed)>0,source
            gb=sum(m['size'] for m in weights)/1e9
            cmd='./scripts/models.ps1 -Root $env:ATELIER_HOME -Library $env:ATELIER_LIBRARY -Only '+','.join(m['id'] for m in weights)
            install=f"""<details><summary>Only these weights · {gb:.1f} GB</summary>
<p>After the environment-only install, run this once before the first render. Restart your local server if it was already running.</p>
{snippet(cmd)}</details>"""
            path='forest-delivery/motion-02.json' if source=='rover-motion' else 'workflows/'+source+'.json'
            doc=f'<a download href="{path}">API graph {DOWN}</a><a href="{CODE}atelier.py">atelier.py {EXT}</a>'
        panels.append(f"""<article class="recipe" id="recipe-{i}">
<div><img loading="lazy" src="{poster}" alt=""><a href="{url}">{cta} {ARROW}</a></div>
<div><h3>{title}</h3><small>{method}</small><p>{guide}</p>{snippet(terminal)}
<div class="resources">{doc}</div>{install}</div></article>""")
    return f"""<section class="block" id="workflows">
<div class="heading"><h2>Workflow library</h2><p><a href="lab/">Compare tool results</a> or choose a technique. Run examples in local-atelier-tools after <a href="#setup">setup</a>. For examples with film inputs, extract the <a href="https://github.com/mcbradd/local-atelier/archive/refs/heads/main.zip">portfolio ZIP</a> alongside the tools checkout and rename the extracted local-atelier-main folder to film-archive.</p></div>
<div class="chooser" data-picker>{''.join(buttons)}</div>{''.join(panels)}
<div class="key"><p>ComfyUI graphs use the API format. The film kits include ready-to-run examples. In the library templates, replace prompt placeholders and input filenames before submitting.</p>
<a href="{REPO}/tree/main/workflows">All workflow templates {EXT}</a></div></section>"""


def setup():
    return f"""<section id="setup" class="block"><div class="heading"><h2>Run it locally</h2>
<p>Start with a finished edit on any CPU, bring your existing ComfyUI server, or install the same Windows toolchain I used.</p></div>
<details open><summary>01 &nbsp; Recut a film without a GPU</summary>
<div><p>Install Python 3.10 or later and FFmpeg with libx264 on your PATH. Extract the <a download href="forest-delivery/forest-delivery.zip">Forest Delivery kit</a>. Open a terminal in its folder. The first command writes my-cut.mp4. The second isolates the music against the picture.</p>
{snippet('python rebuild.py'+chr(10)+'python rebuild.py --no-effects --out music-only.mp4')}
<div class="resources"><a href="https://www.python.org/downloads/">Python {EXT}</a><a href="https://ffmpeg.org/download.html">FFmpeg {EXT}</a><a href="{ARCHIVE}scripts/rebuild.py">Editor source {EXT}</a></div></div></details>
<details><summary>02 &nbsp; Use an existing ComfyUI server</summary>
<div><p>Extract any of the four short film kits. Check the <a href="{CODE}scripts/models.json">model paths</a> and install the weights for the stage you want. Start a compatible local ComfyUI server. From the kit folder, inspect the graph, then animate frame two. Substitute your port if it differs.</p>
{snippet('python render_shot.py 2 --dry-run'+chr(10)+'python render_shot.py 2 --port 8188 --seed 906')}
<p>The script uploads just the selected image to your loopback server and prints the result name. Use <code>--stage frame</code> for an image edit or <code>--image</code> for your own art.</p>
<div class="resources"><a href="{ARCHIVE}scripts/render_shot.py">Graph runner {EXT}</a><a href="https://github.com/Comfy-Org/ComfyUI">ComfyUI {EXT}</a></div></div></details>
<details><summary>03 &nbsp; Install the Windows toolchain</summary>
<div><p>My reference machine uses an RTX 4090 with 24 GB VRAM, 64 GB RAM and NVMe storage. Have a CUDA 13 compatible NVIDIA driver, PowerShell 7, Git, uv and FFmpeg ready. Blender 5.2 is optional for the studio renders.</p>
<p>Choose a fresh install folder and a fast model library. The full download is 118.5 GB before reuse, plus space for Python, caches and renders. Review the <a href="{CODE}scripts/models.json">model sources</a> and their terms first. The installer pins ComfyUI v0.50.0 and checks file hashes.</p>
<p>For one technique, add <code>-SkipModels</code> to the last line and use the weight command under the matching workflow. Keep the same PowerShell session open.</p>
{snippet(SETUP)}
<p>After a full install, check all 24 files and required nodes. The CLI starts a private server on port 8199 on demand. Partial installs will report the omitted models.</p>
{snippet('& $python atelier.py doctor')}
<div class="resources"><a href="{CODE}scripts/setup.ps1">Installer source {EXT}</a><a href="https://docs.astral.sh/uv/getting-started/installation/">Get uv {EXT}</a><a href="{REPO}#agent-integration">Agent setup {EXT}</a></div></div></details>
</section>"""


def home(studies):
    first=studies[0]
    return shell(f"""<section id="films"><div class="intro"><h1>Local Atelier</h1>
<div><p>Five short films made on one GPU. Explore my technical art portfolio, then use the same ComfyUI workflows and scripts on your own machine.</p>
<a href="#setup">Get the tools {DOWN}</a></div></div>
<div class="program">{cinema('forest-delivery/film.mp4','forest-delivery/01.webp',first['title'],ALTS['canopy'],True)}
<div class="lineup">{lineup(studies)}</div></div></section>{tools()}{setup()}""",
                 'Local Atelier · Technical Art & AI Films',
                 'Five locally generated short films by Bradd McBrearty. Explore the shots, 3D assets, music and open workflows behind them.',
                 'forest-delivery/01.webp')


def shots(d):
    w,h=d['size']
    buttons,panels=[],[]
    for i,s in enumerate(d['shots'],1):
        buttons.append(f"""<button aria-pressed="{str(i==1).lower()}" aria-controls="take-{i}">
<img loading="lazy" src="0{i}.webp" alt=""><span><time>00:{(i-1)*5:02}</time>{s['name']}</span></button>""")
        method='Qwen Image Edit 2511' if i>1 else 'Z-Image Turbo'
        seed=s['editSeed'] or base(d['key'])['8']['inputs']['seed']
        panels.append(f"""<article id="take-{i}" class="take">
<div><video playsinline controls loop preload="none" poster="0{i}.webp" src="0{i}.mp4" aria-label="Silent take {i}, {esc(s['name'])}"></video>
<div class="resources"><a download href="0{i}.webp">First frame {DOWN}</a><a download href="0{i}.mp4">Raw take {DOWN}</a></div></div>
<div><h3>{s['name']}</h3><small>Shot 0{i} / 03</small><p>{s['note']}</p>
<dl><dt>{method}</dt><dd>Seed {seed}</dd><dt>Wan 2.2 I2V</dt><dd>Seed {s['seed']}</dd></dl>
<details open><summary>Motion prompt</summary>{snippet(s['motion'])}</details>
<details><summary>Frame prompt</summary>{snippet(s['frame'])}</details>
<div class="resources"><a download href="frame-0{i}.json">Frame graph {DOWN}</a><a download href="motion-0{i}.json">Motion graph {DOWN}</a></div>
</div></article>""")
    return f"""<section class="block" id="shots"><div class="heading"><h2>Shot breakdown</h2>
<p>{d['idea']}</p></div><div class="timeline" data-picker>{''.join(buttons)}</div>
{''.join(panels)}<div class="key"><p>Each take runs for 81 frames at 16 fps. The edit keeps the first 80. The prompts are examples for new takes. The downloads include the actual source frames and silent footage.</p>
<b>{w} × {h} &nbsp; / &nbsp; 4 steps &nbsp; / &nbsp; CFG 1</b></div></section>"""


def compare(d):
    return f"""<section class="block duo" id="compare">
<div><h2>Keeping continuity</h2><p>{d['art']}</p>
<p>{d['limits']}</p><p>Both later frames start from the opening image. Drag across the picture to compare the original with either edit.</p>
<div class="options"><button data-image="02.webp" aria-pressed="true">Shot 02</button><button data-image="03.webp" aria-pressed="false">Shot 03</button></div></div>
<div class="wipe"><img loading="lazy" src="01.webp" alt="{ALTS[d['key']]}">
<img loading="lazy" class="after" src="02.webp" alt="{esc(d['shots'][1]['note'])}" data-last="{esc(d['shots'][2]['note'])}">
<span aria-hidden="true">{SLIDE}</span><input type="range" min="0" max="100" value="50" aria-label="Reveal opening frame on the left"></div></section>"""


def sound(d):
    layers=[]
    for name,label,source,offset in [('score',d['score'][0],'score.py',0),('ambience',d['effects'][0],'ambience.json',0),('cue',d['effects'][1],'cue.json',d['cueAt'])]:
        layers.append(f"""<div class="stem"><div><b>{label}</b><small>{name.title()} · enters at {offset:.2f}s</small></div>
<audio controls preload="metadata" src="{name}.flac" aria-label="{esc(label)}"></audio>
<div class="resources"><a download href="{name}.flac" aria-label="Download {name} FLAC">FLAC {DOWN}</a>
<a download href="{source}">{source} {DOWN}</a></div></div>""")
    return f"""<section id="sound" class="block duo"><div><h2>Sound design</h2>
<p>{d['score'][1]}</p><p>Listen to the original Python score and two Stable Audio 3 Small effects in isolation. The edit levels them separately and fades the tails.</p></div>
<div>{''.join(layers)}</div></section>"""


def film(d,nxt,prev,mb):
    slug=d['slug']
    w,h=d['size']
    return shell(f"""<section class="film"><div class="breadcrumb"><a href="../{prev['slug']}/">{BACK} {prev['title']}</a><span>{d['craft']} &nbsp; / &nbsp; 00:15</span></div>
<h1>{d['title']}</h1>
<div class="premiere" style="--shape:{w}/{h}">{cinema('film.mp4','01.webp',d['title'],ALTS[d['key']])}
<div><h2>{d['line']}</h2><p>{d['logline']}</p>
<a class="action" href="#shots">Shot breakdown {DOWN}</a>
<button class="inspect-film" data-realtime="{slug}">Explore in 3D</button>
<script type="module" src="../realtime/launch.js"></script>
<a href="#kit">Get the project {DOWN}</a>
<small>Original score &amp; effects · No dialogue</small></div></div></section>
{shots(d)}{compare(d)}{sound(d)}
<section class="block duo" id="kit"><div><h2>Rebuild the film</h2>
<p>Three stills, three takes, three audio layers, eight API graphs and the Python tools for editing, scoring and rendering. Model weights are separate.</p>
<a class="action" href="{slug}.zip" download>Download kit · {mb} {DOWN}</a></div>
<div><p>Extract the ZIP. From that folder, run the editor with Python 3.10+ and FFmpeg to make my-cut.mp4. Swap the middle shot for your own five-second clip to try a new direction.</p>
{snippet('python rebuild.py'+chr(10)+'python rebuild.py --replace 2 new.mp4 --out alternate.mp4')}
<div class="resources"><a href="../#setup">Machine setup {ARROW}</a><a download href="film.mp4">Finished film {DOWN}</a></div></div></section>
<a class="next" href="../{nxt['slug']}/"><img loading="lazy" src="../salt-circuit/media/{nxt['key']}-sm.webp" alt=""><span><small>Next film</small><strong>{nxt['title']}</strong></span>{ARROW}</a>""",
                d['title']+' · Local Atelier',d['logline'],slug+'/01.webp','../')


def build():
    out=Path('dist')
    studies=[read(Path('films',s,'study.json')) for s in FILMS]
    following=studies[1:]+[dict(title='Salt Circuit',slug=SALT,key='pilot')]
    # Stage in a fresh tree. Never publish stray work files from a previous build.
    with tempfile.TemporaryDirectory(dir='.') as temp:
        stage=Path(temp)
        shutil.copytree('site',stage/SALT)
        lab=stage/'lab'
        lab.mkdir()
        for path in Path('portfolio/lab').iterdir():
            if path.is_symlink() or not path.is_file() or path.suffix not in {'.css','.js','.json','.png','.html','.mp4'}:
                raise ValueError(f'Unexpected comparison file {path}')
            shutil.copyfile(path,lab/path.name)
        realtime=Path('portfolio/realtime')
        if (realtime/'player.js').is_file():
            for path in realtime.rglob('*'):
                if path.is_symlink() or any(p.startswith('.') for p in path.relative_to(realtime).parts):
                    raise ValueError(f'Unexpected realtime asset {path}')
                if path.is_file() and not 0 < path.stat().st_size < 40*1024**2:
                    raise ValueError(f'Invalid realtime asset size {path}')
            shutil.copytree(realtime,stage/'realtime')
        else:
            raise RuntimeError('Build the realtime player with npm run build:realtime')
        guide = Path('agents/local-atelier/SKILL.md').read_text(encoding='utf8')
        (stage/'local-atelier.md').write_text(guide,encoding='utf8',newline='\n')
        shutil.copyfile('docs/production-research.md',stage/'production-research.md')
        (stage/'workflows').mkdir()
        for graph in Path('workflows').glob('*.json'):
            (stage/'workflows'/graph.name).write_bytes(graph.read_text(encoding='utf8').encode())
        for file in ['atelier.css','atelier.js']:
            shutil.copyfile(Path('portfolio',file),stage/file)
        (stage/'index.html').write_bytes(home(studies).encode())
        for d,nxt,prev in zip(studies,following,[following[-1]]+studies[:-1]):
            folder=stage/d['slug']
            size=kit(d,folder)
            (folder/'index.html').write_bytes(film(d,nxt,prev,size).encode())
        if out.exists():
            if out.is_symlink() or out.resolve()!=Path.cwd()/'dist' or not (out/'atelier.css').is_file():
                raise RuntimeError('Choose a checkout without an unrelated dist directory')
            shutil.rmtree(out)
        stage.rename(out)
    return out


if __name__=='__main__':
    print(build())
