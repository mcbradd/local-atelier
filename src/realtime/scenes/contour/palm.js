/** One indexed skin with a continuous wrist. Its articulated cage and registered
 * shape correctives are baked into the quantized, interpolated vertex poses. */
export function createPalm(T,add,root,spec,bytes,atlas) {
  const field=(Type,name)=>new Type(bytes,...spec.fields[name])
  const rest=field(Float32Array,'rest'),moves=field(Int16Array,'motion')
  const position=new T.BufferAttribute(rest.slice(),3).setUsage(T.DynamicDrawUsage)
  const geometry=new T.BufferGeometry()
  geometry.setAttribute('position',position)
  geometry.setAttribute('uv',new T.BufferAttribute(field(Uint16Array,'uv'),2,true))
  geometry.setIndex(new T.BufferAttribute(field(Uint32Array,'tri'),1))
  const skin=new T.MeshPhysicalMaterial({map:atlas,roughness:.79,specularIntensity:.014,side:T.DoubleSide})
  const object=add(root,'articulated hand, wrist and nails',geometry,skin)
  object.castShadow=true;object.receiveShadow=true;object.frustumCulled=false
  let current=-1
  return frame=>{
    if(frame===current)return
    const keys=spec.frames
    let b=keys.findIndex(k=>k>=frame)
    if(b<0)b=keys.length-1
    const a=Math.max(0,b-1),factor=a===b?0:(frame-keys[a])/(keys[b]-keys[a])
    const stride=rest.length,p=position.array
    for(let n=0;n<stride;n++){
      const l=moves[a*stride+n],r=moves[b*stride+n]
      p[n]=rest[n]+(l+(r-l)*factor)/spec.positionUnits
    }
    position.needsUpdate=true;geometry.computeVertexNormals();current=frame
  }
}
