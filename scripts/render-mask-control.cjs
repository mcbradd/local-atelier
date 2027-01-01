// Generate matched RGB and alpha inputs from the same public GLB. Run from the repository root.
const {chromium}=require('playwright')
const fs=require('node:fs')
const {buildSync}=require('esbuild')
const out=process.argv[2]
if(!out)throw Error('Supply an output directory')
fs.mkdirSync(out,{recursive:true})
const source=`
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js'
window.render=async()=>{
 const renderer=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true})
 renderer.setSize(960,640)
 renderer.toneMapping=T.ACESFilmicToneMapping
 renderer.toneMappingExposure=1.15
 const camera=new T.PerspectiveCamera(35,1.5,.015,40)
 camera.position.set(-.34,.31,1.54)
 camera.lookAt(0,0,0)
 const scene=new T.Scene()
 scene.environment=new T.PMREMGenerator(renderer).fromScene(new RoomEnvironment()).texture
 scene.environmentIntensity=.72
 const key=new T.DirectionalLight(0xfff1da,2.1),rim=new T.DirectionalLight(0xa4d9ff,2.1)
 key.position.set(-1,2,3)
 rim.position.set(1,2,-2)
 const robot=(await new GLTFLoader().loadAsync('/pixal.glb')).scene
 scene.add(robot,key,rim)
 const outputs={}
 for(const [index,degrees] of [0,90,180].entries()){
  robot.rotation.y=degrees*Math.PI/180
  for(const [k,color] of [null,0xd7d7d7,0x202020].entries()){
   scene.background=k?new T.Color(color):null
   renderer.render(scene,camera)
   outputs[k?'robot'+(index*2+k-1):'target'+(index||'')]=renderer.domElement.toDataURL()
  }
 }
 return outputs
}`
const code=buildSync({stdin:{contents:source,resolveDir:process.cwd()},write:false,bundle:true}).outputFiles[0].text
;(async()=>{
 const b=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
 try{
  const page=await b.newPage()
  await page.route('http://localhost/**',route=>route.request().url().endsWith('.glb')
   ?route.fulfill({path:'site/media/pixal.glb',contentType:'model/gltf-binary'})
   :route.fulfill({body:'<!doctype html>',contentType:'text/html'}))
  await page.goto('http://localhost/')
  await page.addScriptTag({content:code})
  const images=await page.evaluate(()=>window.render())
  for(const [name,data] of Object.entries(images))fs.writeFileSync(out+'/'+name+'.png',Buffer.from(data.split(',')[1],'base64'))
 }finally{await b.close()}
})()
