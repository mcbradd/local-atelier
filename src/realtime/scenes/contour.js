import {makeSignet} from './contour/signet.js'
import {createPalm} from './contour/palm.js'
import {makePaper} from './contour/paper.js'
import {makeRoom} from './contour/room.js'

const focal=1450
function sample(keys,t){
  let b=keys.findIndex(row=>row[0]>=t)
  if(b<0)b=keys.length-1
  const a=Math.max(0,b-1),p=keys[a],q=keys[b]
  const mix=a===b?0:Math.max(0,Math.min(1,(t-p[0])/(q[0]-p[0])))
  return p.slice(1).map((v,i)=>v+(q[i+1]-v)*mix)
}
export async function createFilm({THREE:T,renderer,assetURL}){
  const base='data/contour/'
  const load=async(name,method='json')=>{
    const res=await fetch(assetURL(base+name))
    if(!res.ok)throw new Error('Failed to load Contour '+name)
    return res[method]()
  }
  const texLoader=new T.TextureLoader()
  const names=['basalt','hand-albedo','walnut','wedding-print','plaster','glass','vertical-jamb','cross-jamb','window-sill']
  const [rock,buffer,tracks,lampTracks,skinSpec,skinBuffer,optics,chasing,maps]=await Promise.all([
    load('basalt.json'),load('basalt.bin','arrayBuffer'),load('gem-track.json'),load('wall-lights.json'),load('articulated-hand.json'),load('articulated-hand.bin','arrayBuffer'),load('emerald.json'),texLoader.loadAsync(assetURL(base+'gold-relief.png')),
    Promise.all(names.map(n=>texLoader.loadAsync(assetURL(base+n+'.webp'))))
  ])
  maps.forEach(map=>{map.colorSpace=T.SRGBColorSpace;map.flipY=false;map.anisotropy=4})
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(2*Math.atan(304/focal)*180/Math.PI,1.5,5,9000),orbitTarget=new T.Vector3()
  const roots=[new T.Group(),new T.Group(),new T.Group()]
  scene.add(...roots);roots.forEach((r,i)=>r.name=['Stone','Palm','Paper'][i])
  const at=(u,v,z)=>new T.Vector3((u-456)*(1-z/focal),(304-v)*(1-z/focal),z)
  const objects=[],materials=new Set(),geometries=new Set(),lamp={value:0}
  const plain=new T.MeshStandardMaterial({color:0xaaa49a,roughness:.86,side:T.DoubleSide})
  const meshMat=new T.MeshBasicMaterial({color:0x92b9ae,wireframe:true})
  const black=new T.MeshBasicMaterial({color:0x000000,side:T.DoubleSide})
  const ids=new Map()
  function add(root,name,geometry,finish,isFx=false){
    const m=new T.Mesh(geometry,finish)
    m.name=name
    if(!ids.has(name))ids.set(name,new T.MeshBasicMaterial({color:new T.Color().setHSL((ids.size*.61803)%1,.68,.49),side:T.DoubleSide}))
    m.userData={final:finish,id:ids.get(name),fx:isFx}
    objects.push(m);materials.add(finish);geometries.add(geometry);root.add(m)
    return m
  }
  chasing.flipY=false
  const chaseCanvas=document.createElement('canvas');chaseCanvas.width=chasing.image.width;chaseCanvas.height=chasing.image.height
  const chaseContext=chaseCanvas.getContext('2d');chaseContext.drawImage(chasing.image,0,0)
  const ctx={T,add,at,lamp,optics,chasing,chasePixels:chaseContext.getImageData(0,0,chaseCanvas.width,chaseCanvas.height)}
  const data=(Type,k)=>new Type(buffer,...rock.fields[k])
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.BufferAttribute(data(Float32Array,'xyz'),3))
  g.setAttribute('uv',new T.BufferAttribute(data(Float32Array,'uv'),2))
  g.setIndex(new T.BufferAttribute(data(Uint32Array,'tri'),1));g.computeVertexNormals()
  const lavaMat=new T.MeshPhysicalMaterial({map:maps[0],specularIntensity:.007,roughness:.86,side:T.DoubleSide})
  const lava=add(roots[0],'vesicular basalt',g,lavaMat);lava.receiveShadow=true
  const wallUniforms={base:{value:0},origin:{value:[new T.Vector2(),new T.Vector2()]},axis:{value:[new T.Vector2(),new T.Vector2()]},beam:{value:[new T.Vector3(),new T.Vector3()]},lamp}
  const wallMat=new T.ShaderMaterial({uniforms:wallUniforms,side:T.DoubleSide,
    vertexShader:'varying vec3 w;void main(){ w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}',
    fragmentShader:`varying vec3 w;uniform vec2 origin[2];uniform vec2 axis[2];uniform vec3 beam[2];uniform float lamp;uniform float base;
      void main(){vec3 c=vec3(base,base*.81,base*.72);
        for(int i=0;i<2;i++){vec2 delta=w.xy-origin[i];float distance=dot(delta,axis[i])/max(.01,dot(axis[i],axis[i]));float side=delta.x-axis[i].x*distance;
          float width=beam[i].x+max(-20.,distance)*.09;
          float b=beam[i].y*exp(-.5*pow((side+sin(lamp)*300.)/max(8.,width),2.))*exp(-max(-60.,distance)*beam[i].z);
          c+=vec3(b,b*.80,b*.58);}
        gl_FragColor=vec4(clamp(c,0.,1.),1.);
      }`})
  const wall=add(roots[0],'studio cyclorama',new T.BoxGeometry(12000,6500,25),wallMat,true);wall.position.z=-1100
  const rings=roots.map((r,i)=>makeSignet(ctx,r,i))
  const updateHand=createPalm(T,add,roots[1],skinSpec,skinBuffer,maps[1])
  makeRoom(ctx,roots[1],Object.fromEntries(names.map((name,i)=>[name,maps[i]])))
  const paper=makePaper(ctx,roots[2],maps[2],maps[3])
  const amb=new T.AmbientLight(0xfffbfa,2.62),sun=new T.DirectionalLight(0xffe5c8,1.35)
  scene.add(amb,sun,sun.target);sun.target.position.set(0,-35,-40)
  sun.castShadow=true;sun.shadow.mapSize.set(1536,1536)
  Object.assign(sun.shadow.camera,{left:-710,right:710,top:650,bottom:-650,near:70,far:2550})
  sun.shadow.camera.updateProjectionMatrix();sun.shadow.normalBias=.86;sun.shadow.bias=-.00008
  for(const m of objects){
    if(m.name.includes('gold')||m.name.includes('bezel')||m.name.includes('crown')||m.name.includes('claw')||m.name.includes('emerald'))m.castShadow=true
  }
  // Caustics arise on a receiving 3D surface and move with the incident ray.
  const caustics=[0,1].map(i=>{
    const mat=new T.ShaderMaterial({uniforms:{strength:{value:1},phase:{value:0}},transparent:true,depthWrite:false,blending:T.AdditiveBlending,side:T.DoubleSide,
      vertexShader:'varying vec2 p;void main(){p=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader:`varying vec2 p;uniform float strength;uniform float phase;void main(){float e=exp(-4.*dot(p,p));float v=abs(sin(8.*p.x+6.*p.y+phase)+.7*cos(9.*p.y-4.*p.x));float l=e*strength*(.2+.8*exp(-3.*v));gl_FragColor=vec4(.012,.94,.53,l);}`})
    const m=add(roots[i],'emerald caustic',new T.PlaneGeometry(96,52),mat,true)
    return m
  })
  const dustP=new Float32Array(3*65),seeds=[]
  let seed=347
  const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
  for(let i=0;i<65;i++)seeds.push([rnd()*1190-595,rnd()*600-240,rnd()*240-60,rnd()*6.28])
  const dustG=new T.BufferGeometry();dustG.setAttribute('position',new T.BufferAttribute(dustP,3));geometries.add(dustG)
  const dustMat=new T.PointsMaterial({size:1.65,color:0xffead0,opacity:.63,transparent:true,depthWrite:false});materials.add(dustMat)
  const dust=new T.Points(dustG,dustMat);dust.frustumCulled=false;roots[2].add(dust)
  const shotTracks=roots.map((_,i)=>tracks.filter(r=>Math.floor(r[0]/80)===i))
  const hit=new T.Raycaster(),coord=new T.Vector2(),wallPlane=new T.Plane(new T.Vector3(0,0,1),1087.5)
  function hitPlane(u,v){
    coord.set(u/456-1,1-v/304);hit.setFromCamera(coord,camera)
    return hit.ray.intersectPlane(wallPlane,new T.Vector3())||new T.Vector3()
  }
  function sourceWorld(u,v,z){
    return at(u,v,z).sub(new T.Vector3(0,0,focal)).applyQuaternion(camera.quaternion).add(camera.position)
  }
  let prevPass
  const lightsOff=new T.Color(0x000000)
  function update({frame,shot=Math.floor(frame/80),pass='final',light=0}){
    roots.forEach((r,i)=>r.visible=i===shot)
    lamp.value=light
    camera.position.set(0,0,focal);camera.quaternion.identity()
    if(shot===0){
      const [qx,qy,qz,qw,x,y,z]=sample(rock.cameras,frame)
      camera.position.add(new T.Vector3(x,y,z));camera.quaternion.set(qx,qy,qz,qw).normalize()
    } else if(shot===2){
      camera.position.x=.7*Math.sin((frame-160)*.034);camera.position.y=.5*Math.sin((frame-160)*.047)
    }
    camera.updateMatrixWorld(true);camera.updateProjectionMatrix()
    const [u,v,w,h,roll]=sample(shotTracks[shot],frame),ring=rings[shot]
    let z=-31, yaw
    if(shot===0){
      coord.set(u/456-1,1-(v+h*.59+9)/304);hit.setFromCamera(coord,camera)
      lava.updateWorldMatrix(true,false)
      const meet=hit.intersectObject(lava)[0]
      z=meet?camera.worldToLocal(meet.point.clone()).z+focal:-65
      yaw=Math.acos(T.MathUtils.clamp(w/(h*.862),0,1))*(frame<74?1:Math.max(-.25,1-(frame-74)*.18))
      const lights=sample(lampTracks,frame)
      wallUniforms.base.value=lights[0]
      for(let k=0;k<2;k++){
        const [x,dx,width,power,fall]=lights.slice(1+k*5,6+k*5)
        const head=hitPlane(x,0),tip=hitPlane(x+dx*150,150),right=hitPlane(x+width,0)
        wallUniforms.origin.value[k].copy(head)
        wallUniforms.axis.value[k].set((tip.x-head.x)/150,(tip.y-head.y)/150)
        wallUniforms.beam.value[k].set(right.distanceTo(head),power,fall)
      }
      const glow=caustics[0]
      const gx=u+37-(frame/79)*42,gy=v+h*.80
      coord.set(gx/456-1,1-gy/304);hit.setFromCamera(coord,camera)
      const where=hit.intersectObject(lava)[0]
      if(where){
        glow.position.copy(where.point).addScaledVector(where.face.normal,1.5)
        glow.quaternion.setFromUnitVectors(new T.Vector3(0,0,1),where.face.normal.clone().normalize())
      }
      glow.material.uniforms?.phase && (glow.material.uniforms.phase.value=frame*.035)
    }else if(shot===1){
      updateHand(frame)
      z=15; yaw=-.03-(frame-80)*.002
      caustics[1].position.copy(at(u+42,v+79,-5));caustics[1].rotation.x=-.48
      caustics[1].userData.final.uniforms.strength.value=Math.max(0,1-(frame-85)/32)
    }else{
      const support=paper.planePoint(u,v+h*.58,8);z=support.z+9;yaw=-.56
      for(let i=0;i<seeds.length;i++){
        const [x,y,depth,phase]=seeds[i],t=(frame-160)/16
        dustP[3*i]=x+4*t+5*Math.sin(phase+t*.54);dustP[3*i+1]=y+t*3+6*Math.cos(phase+t*.68);dustP[3*i+2]=depth+3*Math.sin(phase+t*.3)
      }
      dustG.attributes.position.needsUpdate=true
    }
    const size=h*.5*(1-z/focal)
    ring.body.position.copy(sourceWorld(u,v,z))
    ring.body.quaternion.copy(camera.quaternion)
    ring.body.rotateZ(-roll*Math.PI/180);ring.body.rotateY(yaw)
    ring.body.scale.set(size*(shot===2?1.17:1),size,size)
    ring.dim(shot===1?Math.max(.12,1-(frame-86)/49):1)
    orbitTarget.copy(ring.body.position)
    const angle=light+(shot===0?-.63+(frame/79)*.69:-.7)
    sun.position.set(1000*Math.sin(angle),780,660*Math.cos(angle));sun.updateMatrixWorld()
    sun.intensity=shot===1?1.05:.80
    scene.background=pass==='effects'?lightsOff:new T.Color([0x17120f,0x180f09,0x2b180d][shot])
    if(prevPass!==pass){
      for(const m of objects){
        if(pass==='final')m.material=m.userData.final
        else if(pass==='ids')m.material=m.userData.id
        else if(pass==='mesh')m.material=meshMat
        else if(pass==='clay')m.material=plain
        else m.material=m.userData.fx?m.userData.final:black
        m.visible=!m.userData.fx||pass==='final'||pass==='effects'
      }
      dust.visible=pass==='final'||pass==='effects'
      prevPass=pass
    }
  }
  return {scene,camera,orbitTarget,update,render(){
    const previous=renderer.shadowMap.enabled
    renderer.shadowMap.enabled=prevPass==='final'
    try{renderer.render(scene,camera)}finally{renderer.shadowMap.enabled=previous}
  },dispose(){
    for(const m of objects)for(const mat of [].concat(m.userData.final))materials.add(mat)
    for(const mat of [plain,meshMat,black,...ids.values(),...materials])mat.dispose()
    for(const geo of geometries)geo.dispose()
    maps.forEach(map=>map.dispose());chasing.dispose();scene.clear()
  }}
}




