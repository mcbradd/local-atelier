/** Export measured poses of an editable digital hand rig for donor registration. */
import fs from 'node:fs/promises'
import path from 'node:path'
import * as T from 'three'
import {skinHand} from '../../../src/realtime/scenes/contour/hand.js'
const dir=path.join(process.env.ATELIER_CAPTURE_WORK,'contour','rig')
await fs.mkdir(dir,{recursive:true})
const root=new T.Group(), parts=[]
const at=(u,v,z)=>new T.Vector3((u-456)*(1-z/1450),(304-v)*(1-z/1450),z)
const add=(p,name,g,m)=>{const o=new T.Mesh(g,m);o.name=name;p.add(o);if(!name.startsWith('nail'))parts.push(o);return o}
const update=skinHand({T,add,at},root,null,null)
for(const f of [80,85,90,95,100,105,110,119,120,123,126,135,137,140,145,150,155,159]){
  update(f)
  root.updateWorldMatrix(true,true)
  const buf=Buffer.concat(parts.map(o=>Buffer.from(o.geometry.attributes.position.array.buffer)))
  await fs.writeFile(path.join(dir,f+'.bin'),buf)
}
await fs.writeFile(path.join(dir,'sections.json'),JSON.stringify(parts.map(o=>[o.name,o.geometry.attributes.position.count])))
