/** Continue the measured miniature set through the full inspection orbit. All placement is in scene units. */
export async function extendWoodland(T, root, spec, path) {
  const loader=new T.TextureLoader()
  const [soil, woods]=await Promise.all([loader.loadAsync(path('soil.webp')),loader.loadAsync(path('woods.webp'))])
  woods.colorSpace=T.SRGBColorSpace;woods.wrapS=T.RepeatWrapping
  soil.wrapS=soil.wrapT=T.RepeatWrapping
  soil.repeat.set(30,30);soil.colorSpace=T.SRGBColorSpace;soil.anisotropy=4
  const groundGeometry=new T.PlaneGeometry(76,76,96,96)
  groundGeometry.rotateX(-Math.PI/2)
  const pos=groundGeometry.attributes.position
  for(let i=0;i<pos.count;i++) {
    const x=pos.getX(i),z=pos.getZ(i)
    pos.setY(i,-1.5+.08*Math.sin(.57*x+.39*z)+.055*Math.cos(.63*z-.32*x))
  }
  groundGeometry.computeVertexNormals()
  const groundMaterial=new T.MeshStandardMaterial({map:soil,roughness:.96})
  groundMaterial.onBeforeCompile=shader=>{
    shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',`
      vec2 uv=vMapUv;
      vec3 a=texture2D(map,uv).rgb;
      vec3 b=texture2D(map,mat2(.73,-.68,.68,.73)*uv*1.63+vec2(.29,.47)).rgb;
      vec3 c=texture2D(map,mat2(.44,.89,-.89,.44)*uv*.67+vec2(.61,.17)).rgb;
      diffuseColor.rgb*=mix(mix(a,b,.43),c,.28);`)
  }
  const landscape=root.getObjectByName('woodland-terrain')
  if(landscape){
    const material=landscape.material
    material.transparent=true
    material.onBeforeCompile=shader=>{
      shader.uniforms.soilPatch={value:soil}
      shader.vertexShader='varying vec3 terrainPoint;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nterrainPoint=position;')
      shader.fragmentShader='varying vec3 terrainPoint; uniform sampler2D soilPatch;\n'+shader.fragmentShader.replace('#include <map_fragment>',`
        #include <map_fragment>
        float edge=max(smoothstep(.22,.39,abs(vMapUv.x-.5)),smoothstep(.36,.48,abs(vMapUv.y-.5)));
        float earth=1.-smoothstep(-1.25,-.78,terrainPoint.y);
        vec2 soilUV=terrainPoint.xz*.48;
        vec3 cover=texture2D(soilPatch,soilUV).rgb*.55+
          texture2D(soilPatch,mat2(.73,.68,-.68,.73)*soilUV*1.63).rgb*.45;
        diffuseColor.rgb=mix(diffuseColor.rgb,cover,edge*earth);
        diffuseColor.a*=1.-edge*(1.-earth);`)
    }
  }
  const floor=new T.Mesh(groundGeometry,groundMaterial)
  floor.name='Continuous woodland ground';floor.receiveShadow=true
  root.add(floor)
  const resources=[soil,groundGeometry,groundMaterial]
  const night=spec.key===90, amber=spec.key===180
  const sphere=new T.SphereGeometry(43,40,24)
  const skyMaterial=new T.MeshBasicMaterial({map:woods,side:T.BackSide})
  const enclosure=new T.Mesh(sphere,skyMaterial);enclosure.name='Forest light beyond the set'
  enclosure.position.z=-4;root.add(enclosure);resources.push(sphere,skyMaterial,woods)
  let seed=5137
  const rand=()=>{seed=(1664525*seed+1013904223)>>>0;return seed/4294967296}
  const barkMap=soil.clone()
  barkMap.repeat.set(1.1,2.6)
  const bark=new T.MeshStandardMaterial({map:barkMap,color:night?0x314351:amber?0xae8b60:0x85837a,roughness:1})
  resources.push(barkMap)
  const leaves=new T.MeshStandardMaterial({color:night?0x205455:amber?0x8c8848:0x647a4a,roughness:.93,vertexColors:true})
  const branch=new T.CylinderGeometry(.10,.16,1,9)
  const crown=new T.IcosahedronGeometry(1,3)
  const cp=crown.attributes.position, cc=[]
  for(let i=0;i<cp.count;i++){
    const x=cp.getX(i),y=cp.getY(i),z=cp.getZ(i)
    const t=.46*Math.sin(x*12+z*18)+.29*Math.cos(y*24-x*14)+.21*Math.sin(z*35+y*19)
    const r=1+t*.32
    cp.setXYZ(i,x*r,y*r,z*r)
    cc.push(.53+t*.17,.58+t*.19,.49+t*.13)
  }
  crown.setAttribute('color',new T.Float32BufferAttribute(cc,3));crown.computeVertexNormals()
  const trees=new T.InstancedMesh(branch,bark,100), canopy=new T.InstancedMesh(crown,leaves,150)
  const pose=new T.Object3D()
  let limb=0, cluster=0
  for(let i=0;i<25;i++){
    const a=(i+rand()*.55)*Math.PI*2/25, r=18+rand()*12
    const x=Math.cos(a)*r,z=-4+Math.sin(a)*r
    const ht=5.8+rand()*4.6, width=1.8+rand()*2
    pose.position.set(x,-1.6+ht/2,z);pose.rotation.set(.05*(rand()-.5),a,.08*(rand()-.5));pose.scale.set(width,ht,width)
    pose.updateMatrix();trees.setMatrixAt(limb++,pose.matrix)
    for(let j=0;j<3;j++) {
      const b=a+j*2.1, dx=Math.cos(b),dz=Math.sin(b),y=ht*(.45+.075*j)
      pose.position.set(x+dx*.7,y-1,z+dz*.7);pose.rotation.set(dz*.92,0,-dx*.92);pose.scale.set(width*.58,2.6,width*.58)
      pose.updateMatrix();trees.setMatrixAt(limb++,pose.matrix)
      for(let k=0;k<2;k++) {
        pose.position.set(x+dx*(1.1+k*.8),y+.6+k*.8,z+dz*(1.1+k*.8))
        pose.rotation.set(rand(),b,rand());pose.scale.set(1.6+rand(),1.1+rand(),1.6+rand())
        pose.updateMatrix();canopy.setMatrixAt(cluster++,pose.matrix)
      }
    }
  }
  trees.name='Trunks beyond the clearing';canopy.name='Surrounding canopy'
  const distant=new T.Scene()
  distant.add(enclosure,trees,canopy,new T.AmbientLight(0xffffff,Math.PI*.70))
  const farLight=new T.DirectionalLight(0xffffff,Math.PI*.45)
  farLight.position.set(-.33,.59,.74)
  distant.add(farLight)
  distant.fog=new T.FogExp2(night?0x10253b:amber?0x89805a:0x65745b,.027)
  skyMaterial.fog=false
  const defocus=new T.WebGLRenderTarget(72,48,{minFilter:T.LinearFilter,magFilter:T.LinearFilter})
  resources.push(defocus)
  resources.push(bark,leaves,branch,crown,trees,canopy)
  const sprigGeometry=new T.SphereGeometry(1,5,4)
  const sprigMaterial=new T.MeshStandardMaterial({roughness:.95,vertexColors:false})
  const samples=spec.dressing.moss
  const moss=new T.InstancedMesh(sprigGeometry,sprigMaterial,samples.length*4)
  const tint=new T.Color(),radial=new T.Vector3(),up=new T.Vector3(0,1,0)
  samples.forEach((s,i)=>{
    const [x,y,z,r,g,b,size]=s
    for(let j=0;j<4;j++){
      const a=Math.PI*2*(j/4+rand()*.18)
      radial.set(Math.cos(a)*.6,.70+rand()*.44,Math.sin(a)*.6).normalize()
      pose.position.set(x,y,z).addScaledVector(radial,size*.4)
      pose.quaternion.setFromUnitVectors(up,radial);pose.scale.set(size*.17,size*.66,size*.15)
      pose.updateMatrix();moss.setMatrixAt(i*4+j,pose.matrix)
      tint.setRGB(r/255,g/255,b/255,T.SRGBColorSpace);moss.setColorAt(i*4+j,tint)
    }
  })
  moss.name='Moss shoots rooted in the bark'
  root.add(moss);resources.push(moss,sprigMaterial,sprigGeometry)
  const diagnostics=new Map()
  for(const m of [floor,enclosure,trees,canopy,moss])diagnostics.set(m,m.material)
  const clay=new T.MeshStandardMaterial({color:0x999999,roughness:.9,side:T.DoubleSide})
  const mesh=new T.MeshBasicMaterial({color:0x718f80,wireframe:true,side:T.DoubleSide})
  const black=new T.MeshBasicMaterial({color:0,side:T.DoubleSide})
  resources.push(clay,mesh,black)
  return {
    background(renderer,camera){
      const height=56,width=Math.max(1,Math.round(height*camera.aspect))
      if(defocus.width!==width)defocus.setSize(width,height)
      const target=renderer.getRenderTarget()
      renderer.setRenderTarget(defocus)
      renderer.render(distant,camera)
      renderer.setRenderTarget(target)
      return defocus.texture
    },
    pass(value){
      for(const [obj,original] of diagnostics){
        obj.material=value==='clay'?clay:value==='mesh'?mesh:value==='effects'||value==='ids'?black:original
      }
    }, dispose(){resources.forEach(r=>r.dispose())}
  }
}
