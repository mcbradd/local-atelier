import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js'

function rig(el, label, distance){
 const renderer=new T.WebGLRenderer({antialias:true,alpha:true})
 renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.75))
 renderer.toneMapping=T.ACESFilmicToneMapping
 renderer.toneMappingExposure=1.15
 const camera=new T.PerspectiveCamera(35,1,.015,40)
 const scene=new T.Scene()
 const env=new RoomEnvironment()
 const pm=new T.PMREMGenerator(renderer)
 scene.environment=pm.fromScene(env).texture
 scene.environmentIntensity=.72
 pm.dispose();env.dispose()
 const light=new T.DirectionalLight(0xfff1da,2.1)
 light.position.set(-1,2,3)
 scene.add(light)
 const rim=new T.DirectionalLight(0xa4d9ff,2.1)
 rim.position.set(1,2,-2)
 scene.add(rim)
 const canvas=renderer.domElement
 canvas.tabIndex=0
 canvas.setAttribute('aria-label',label+' · Drag or use arrow keys to orbit')
 canvas.setAttribute('role','img')
 el.append(canvas)
 const controls=new OrbitControls(camera,canvas)
 controls.enablePan=false
 controls.enableZoom=false
 controls.minPolarAngle=.12
 controls.maxPolarAngle=Math.PI-.1
 const group=new T.Group()
 scene.add(group)
 function paint(){renderer.render(scene,camera)}
 controls.addEventListener('change',paint)
 function reset(){
   camera.position.set(distance*-.21,distance*.19,distance)
   group.rotation.set(0,0,0)
   controls.update()
   paint()
 }
 function resize(){
   const {clientWidth:w,clientHeight:h}=el
   if(!w||!h)return
   renderer.setSize(w,h)
   camera.aspect=w/h
   camera.zoom=Math.min(1,w/h/1.23)
   camera.updateProjectionMatrix()
   paint()
 }
 new ResizeObserver(resize).observe(el)
 canvas.addEventListener('keydown',e=>{
   if(!['ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(e.key))return
   e.preventDefault()
   const a=new T.Spherical().setFromVector3(camera.position)
   a.theta+=({'ArrowLeft':-.14,'ArrowRight':.14}[e.key]||0)
   a.phi+=({'ArrowUp':-.14,'ArrowDown':.14}[e.key]||0)
   camera.position.setFromSpherical(a.makeSafe());controls.update()
 })
 resize();reset()
 return {group,paint,reset,scene,light,canvas}
}
export function model(){
 const s=rig(document.querySelector('#viewer'),'Survey robot',1.34)
 const cache=new Map()
 let current,wire=false,serial=0
 const loader=new GLTFLoader()
 function finish(){
   current.traverse(o=>{if(o.isMesh){o.material.wireframe=wire;o.material.needsUpdate=true}})
   s.paint()
 }
 return {
   async load(key){
     const ticket=++serial
     if(!cache.has(key))cache.set(key,loader.loadAsync('media/'+key+'.glb').catch(err=>{cache.delete(key);throw err}))
     const obj=(await cache.get(key)).scene
     if(ticket!==serial)return
     s.group.clear()
     current=obj
     s.group.add(obj)
     finish()
   },
   wire(on){wire=on;finish()},reset:s.reset
 }
}
export function material(){
 const s=rig(document.getElementById('material'),'Relightable material sphere',2.05)
 s.scene.environmentIntensity=.4
 s.light.intensity=3.5
 const loader=new T.TextureLoader(),cache=new Map()
 const ball=new T.Mesh(new T.SphereGeometry(.54,180,120),new T.MeshStandardMaterial())
 s.group.add(ball)
 let serial=0
 return {
   async load(type){
     const ticket=++serial
     if(!cache.has(type))cache.set(type,Promise.all(['color','normal','orm','height'].map(async key=>{
        const t=await loader.loadAsync('media/'+type+'-'+key+'.webp')
        if(key==='color')t.colorSpace=T.SRGBColorSpace
        t.wrapS=t.wrapT=T.RepeatWrapping
        t.repeat.set(3,1.5)
        t.anisotropy=4
        return t
     })).catch(e=>{cache.delete(type);throw e}))
     const [map,normalMap,orm,displacementMap]=await cache.get(type)
     if(ticket!==serial)return
     Object.assign(ball.material,{map,normalMap,aoMap:orm,roughnessMap:orm,metalnessMap:orm,metalness:1,roughness:1,displacementMap,displacementScale:.022,displacementBias:-.011})
     ball.material.needsUpdate=true
     s.paint()
   },
   light(deg){const r=deg*Math.PI/180;s.light.position.set(-Math.sin(r)*3,1,Math.cos(r)*3);s.paint()}
 }
}
