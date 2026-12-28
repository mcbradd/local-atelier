/** Standalone native-resolution harness for the separately owned opening shots. */
import http from 'node:http'
import path from 'node:path'
import {readFile,writeFile,mkdir} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
import {chromium} from 'playwright'

const root=fileURLToPath(new URL('../../../',import.meta.url))
const [folder,frames='16,84',angles='0',lights='0',pass='final']=process.argv.slice(2)
const out=path.resolve(folder,'preview');await mkdir(out,{recursive:true})
const temp=path.resolve(folder,'browser-temp');await mkdir(temp,{recursive:true});process.env.TEMP=process.env.TMP=temp
const html=`<style>*{margin:0}canvas{display:block}</style><script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/"}}</script><script type="module">
import * as THREE from 'three';import {createShot as a} from '/src/realtime/scenes/salt/station.js';import {createShot as b} from '/src/realtime/scenes/salt/pilot.js';
const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});renderer.setSize(1280,720);document.body.appendChild(renderer.domElement);
const c={THREE,renderer,assetURL:p=>'/portfolio/realtime/'+p};const films=await Promise.all([a(c),b(c)]);
window.show=(frame,yaw,light,pass)=>{const shot=frame<66?0:1,localFrame=shot?frame-66:frame;const p={frame,time:frame/24,localFrame,localTime:localFrame/24,shot,light,pass};const film=films[shot];film.update(p);const cam=film.camera;const only=${JSON.stringify(process.env.ATELIER_PREVIEW_OBJECT||'')};if(only)film.scene.traverse(o=>{if(o.isMesh)o.visible=o.name===only});
const [az,el]=yaw.split(':').map(Number);if(az||el){const o=cam.position.clone().sub(film.orbitTarget);
const r=new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0).applyQuaternion(cam.quaternion),az*Math.PI/180);
r.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1,0,0).applyQuaternion(cam.quaternion),(el||0)*Math.PI/180));cam.position.copy(o.applyQuaternion(r).add(film.orbitTarget));cam.quaternion.premultiply(r);}
if(film.render)film.render(p);else renderer.render(film.scene,cam);
renderer.getContext().finish();document.body.style.backgroundColor='black';renderer.domElement.style.opacity=Math.min(1,frame/(24*.22));
};</script>`
const server=http.createServer(async(req,res)=>{try{
  if(req.url==='/'){res.setHeader('Content-Type','text/html');return res.end(html)}
  if(req.url==='/favicon.ico'){res.writeHead(204).end();return}
  const f=path.resolve(root,'.'+decodeURIComponent(req.url));if(!f.startsWith(root))throw Error('invalid path')
  res.setHeader('Content-Type',({'.js':'text/javascript','.json':'application/json','.webp':'image/webp'})[path.extname(f)]||'application/octet-stream')
  res.end(await readFile(f))
}catch{res.writeHead(404).end()}})
await new Promise(r=>server.listen(0,'127.0.0.1',r))
let browser
try{
  browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
  const page=await browser.newPage({viewport:{width:1280,height:720}})
  const errors=[]
  page.on('console',m=>{if(m.type()==='error'){errors.push(m.text());console.error(m.text())}})
  page.on('pageerror',e=>{errors.push(String(e));console.error(e)})
  await page.goto('http://127.0.0.1:'+server.address().port)
  await page.waitForFunction(()=>!!window.show,null,{timeout:60000})
  for(const frame of frames.split(',').map(Number))for(const angle of angles.split(','))for(const light of lights.split(',').map(Number)){
    await page.evaluate(args=>window.show(...args),[frame,angle,light,pass])
    await page.screenshot({path:path.join(out,[frame,angle.replace(':','p'),light,pass].join('_')+'.png')})
  }
  if(errors.length)throw Error(errors.join('\n'))
}finally{await browser?.close();server.close()}
