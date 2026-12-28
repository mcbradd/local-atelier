/** Diagnostic camera rotations use the same surface, bone, texture and shader inputs as beauty. */
import http from 'node:http'
import {readFile, mkdir} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
import path from 'node:path'
import {chromium} from 'playwright'

const root = fileURLToPath(new URL('../../', import.meta.url))
const slug = process.argv[2] || 'forest-delivery'
const sampleArg = process.argv[3] || '20,60,90,180,220'
const tracking = process.env.ATELIER_CAPTURE_TRACKING || path.join(root,'.local/realtime/tracking')
const samples = sampleArg === 'all' ?
  JSON.parse(await readFile(path.join(tracking,slug,'indices.json'),'utf8')) : sampleArg.split(',').map(Number)
const pass = process.argv[5] || 'final'
const pitch=Number(process.argv[6]||0)
const angles = (process.argv[4] || '0,20').split(',').map(Number)
const work = path.join(process.env.ATELIER_CAPTURE_WORK || path.join(root,'.local/realtime/work'), slug, 'preview')
await mkdir(work, {recursive:true})
const server = http.createServer(async (req,res) => {
  try {
    if (req.url === '/favicon.ico') { res.writeHead(204).end(); return }
    if (req.url === '/') {
      res.setHeader('content-type','text/html')
      return res.end(`<style>html,body,canvas{margin:0;display:block}</style><script type="module">
        import * as THREE from '/node_modules/three/build/three.module.js'
        import {createFilm} from '/src/realtime/scenes/${slug}.js'
        const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true})
        renderer.setSize(912,608);document.body.appendChild(renderer.domElement)
        const film=await createFilm({THREE,renderer,assetURL:p=>'/portfolio/realtime/'+p})
        window.show=(frame,angle,pass='final',pitch=0)=>{
          film.update({frame,localTime:frame/16,time:frame/16,shot:Math.floor(frame/80),light:0,pass})
          film.camera.aspect=1.5;film.camera.updateProjectionMatrix()
          if(angle||pitch){const offset=film.camera.position.clone().sub(film.orbitTarget)
            offset.applyAxisAngle(new THREE.Vector3(1,0,0),THREE.MathUtils.degToRad(pitch));offset.applyAxisAngle(new THREE.Vector3(0,1,0),THREE.MathUtils.degToRad(angle))
            film.camera.position.copy(film.orbitTarget).add(offset);film.camera.lookAt(film.orbitTarget)}
          if(film.render)film.render({frame,shot:Math.floor(frame/80)});else renderer.render(film.scene,film.camera);renderer.getContext().finish()
        }
      </script>`)
    }
    const file=path.resolve(root,'.'+decodeURIComponent(req.url))
    if(!file.startsWith(root))throw Error('invalid path')
    const type={'.webp':'image/webp','.json':'application/json','.js':'text/javascript'}
    res.setHeader('Content-Type',type[path.extname(file)]||'application/octet-stream')
    res.end(await readFile(file))
  } catch {res.writeHead(404).end()}
})
await new Promise(r=>server.listen(0,'127.0.0.1',r))
let browser
try {
  browser=await chromium.launch({channel:'chrome',headless:true, args:['--enable-unsafe-swiftshader']})
  const tab=await browser.newPage({viewport:{width:912,height:608}})
  tab.on('console', m=>{if(m.type()==='error')console.error(m.text())})
  tab.on('pageerror', e=>console.error(e))
  await tab.goto(`http://127.0.0.1:${server.address().port}/`)
  await tab.waitForFunction(()=>!!window.show,null,{timeout:30000})
  for(const frame of samples) for(const angle of angles) {
    await tab.evaluate(([f,a,p,v])=>window.show(f,a,p,v),[frame,angle,pass,pitch])
    await tab.screenshot({path:path.join(work,`${frame}-${angle}${pass === "final" ? "" : "-"+pass}${pitch ? "-p"+pitch : ""}.png`)})
  }
} finally {await browser?.close();server.close()}


