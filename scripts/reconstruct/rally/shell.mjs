import {createRequire} from 'node:module'
import {readFile, writeFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
const root=process.cwd(),require=createRequire(root+'/package.json')
const T=await import(pathToFileURL(require.resolve('three').replace('three.cjs','three.module.js')).href)
const {vehicle}=await import(pathToFileURL(root+'/src/realtime/scenes/salt/rally/vehicle.js').href)
const {finishes}=await import(pathToFileURL(root+'/src/realtime/scenes/salt/rally/workshop.js').href)
const data=JSON.parse(await readFile(root+'/portfolio/realtime/data/salt-circuit/rally/camera.json'))
for(const [name,far] of [['rover',false],['pursuit',true]]){
 const rig=vehicle(T,finishes(T),data.base,far);rig.update(0,0,0,0);rig.root.updateMatrixWorld()
 const chunks=[]
 rig.root.traverse(o=>{
   if(!o.geometry||o.material.transparent)return
   const g=o.geometry.clone().applyMatrix4(o.matrixWorld)
   const p=(g.index?g.toNonIndexed():g).getAttribute('position').array
   chunks.push(Buffer.from(p.buffer,p.byteOffset,p.byteLength))
 })
 await writeFile('G:/Atelier/runs/realtime-films/rally/'+name+'-mesh.f32',Buffer.concat(chunks))
}
