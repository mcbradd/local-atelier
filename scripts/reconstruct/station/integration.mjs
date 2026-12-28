/** Exercise the six-shot production bundle, custom render state and sampled seeks. */
import http from 'node:http'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import {readFile,writeFile,mkdir} from 'node:fs/promises'
import {build} from 'esbuild'
import {chromium} from 'playwright'
const root=fileURLToPath(new URL('../../../',import.meta.url)),out=path.resolve(process.argv[2])
const temp=path.join(out,'browser-temp');await mkdir(temp,{recursive:true});process.env.TEMP=process.env.TMP=temp
const js=await build({stdin:{resolveDir:root,contents:`
  import * as THREE from 'three';
  import {createFilm} from './src/realtime/scenes/salt-circuit.js';
  const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
  renderer.setSize(1280,720);document.body.appendChild(renderer.domElement);
  const film=await createFilm({THREE,renderer,assetURL:p=>new URL(p,location.origin+'/realtime/').href});
  const starts=[0,66,138,215,253,339];
  window.check=(frame,light,orbited)=>{
    const shot=starts.findLastIndex(k=>k<=frame),localFrame=frame-starts[shot];
    const p={frame,time:frame/24,shot,localFrame,localTime:localFrame/24,light,pass:'final'};
    film.update(p);
    if(orbited){const axis=new THREE.Vector3(0,1,0),r=new THREE.Quaternion().setFromAxisAngle(axis,.35);
      film.camera.position.sub(film.orbitTarget).applyQuaternion(r).add(film.orbitTarget);film.camera.quaternion.premultiply(r);}
    const state=()=>JSON.stringify([renderer.getRenderTarget()?.texture.uuid??null,renderer.getActiveCubeFace(),
      renderer.getActiveMipmapLevel(),renderer.autoClear,renderer.getViewport(new THREE.Vector4()).toArray(),
      renderer.getScissor(new THREE.Vector4()).toArray(),renderer.getScissorTest(),renderer.getClearColor(new THREE.Color()).getHex(),
      renderer.getClearAlpha(),renderer.xr.enabled,renderer.shadowMap.autoUpdate]);
    const previous=state();film.render(p);const after=state();if(previous!==after)throw Error('State leak: '+frame+' '+previous+' => '+after);
    const gl=renderer.getContext(),pixels=new Uint8Array(4*1280*720);gl.readPixels(0,0,1280,720,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
    let h=2166136261,delta=0;for(let i=0;i<pixels.length;i+=68){h=Math.imul(h^pixels[i],16777619);delta+=pixels[i]}
    return {frame,light,orbit:orbited,hash:h>>>0,mean:delta/Math.ceil(pixels.length/68)};
  };
  window.release=()=>{film.dispose();renderer.dispose()};
`},bundle:true,format:'esm',write:false,minify:true})
const html='<style>*{margin:0}</style><script src="/bundle.js" type="module"></script>'
const server=http.createServer(async(req,res)=>{try{
  const url=decodeURIComponent(req.url)
  if(url==='/'){res.setHeader('Content-Type','text/html');return res.end(html)}
  if(url==='/bundle.js'){res.setHeader('Content-Type','text/javascript');return res.end(js.outputFiles[0].contents)}
  if(url==='/favicon.ico')return res.writeHead(204).end()
  let f
  if(url==='/salt-circuit/media/pixal.glb')f=path.join(root,'site/media/pixal.glb')
  else if(url.startsWith('/realtime/data/'))f=path.resolve(root,'portfolio','.'+url)
  else throw Error('unexpected path')
  if(!f.startsWith(root))throw Error('path outside workspace')
  res.setHeader('Content-Type',({'.json':'application/json','.webp':'image/webp'})[path.extname(f)]||'application/octet-stream')
  res.end(await readFile(f))
}catch(e){console.error(req.url,String(e));res.writeHead(404).end()}})
await new Promise(r=>server.listen(0,'127.0.0.1',r))
let browser
try {
  browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
  const page=await browser.newPage({viewport:{width:1280,height:720}}),errors=[],rows=[]
  page.on('pageerror',e=>{errors.push(String(e));console.error(e)})
  page.on('console',m=>{if(m.type()==='error'){errors.push(m.text());console.error(m.text())}})
  await page.goto('http://127.0.0.1:'+server.address().port);await page.waitForFunction(()=>!!window.check,null,{timeout:90000})
  for(const [frame,l,a] of [[16,0,false],[84,0,false],[146,0,false],[238,0,false],[279,0,false],[379,0,false],
    [146,1,true],[238,1,true],[16,1,true],[84,1,true],[16,0,false],[238,0,false],[84,0,false]]) {
    rows.push(await page.evaluate(args=>window.check(...args),[frame,l,a]))
  }
  await page.evaluate(()=>window.release())
  const check=new Map();for(const r of rows){const k=JSON.stringify([r.frame,r.light,r.orbit]);if(check.has(k)&&check.get(k)!==r.hash)throw Error('Seek differs '+k);check.set(k,r.hash)}
  if(errors.length)throw Error(errors.join('\n'))
  await writeFile(path.join(out,'salt-integration.json'),JSON.stringify(rows,null,2));console.log(rows)
} finally {await browser?.close();server.close()}
