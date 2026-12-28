/** Sclera and pupil share a socket and light, with measured gaze at discrete pose keys. */
export function makeEyes(T,root,eyes) {
  const sockets=[],geometry=new T.SphereGeometry(1,30,20),normal=new T.Vector3(),up=new T.Vector3(0,0,1)
  const scratch=new T.Vector3(),resources=[geometry]
  for(const eye of eyes||[]) {
    const color=new T.Color().setRGB(...eye.white.map(v=>v/255),T.SRGBColorSpace)
    const sclera=new T.MeshPhysicalMaterial({color,roughness:.33,specularIntensity:.045})
    const black=new T.MeshPhysicalMaterial({color:0x070707,roughness:.25,specularIntensity:.17})
    const globe=new T.Mesh(geometry,sclera),pupil=new T.Mesh(geometry,black)
    globe.name=eye.name+' globe';pupil.name=eye.name+' pupil'
    globe.scale.fromArray(eye.radius)
    root.add(globe,pupil)
    resources.push(sclera,black)
    sockets.push({eye,globe,pupil})
  }
  return {
    update(frame,pass) {
      for(const {eye,globe,pupil} of sockets) {
        globe.visible=pupil.visible=pass==='final'
        if(!globe.visible)continue
        const keys=eye.keys
        let j=keys.findIndex(k=>k[0]>frame)
        if(j<0)j=keys.length
        const l=keys[Math.max(0,j-1)],r=keys[Math.min(j,keys.length-1)]
        const t=l===r?0:(frame-l[0])/(r[0]-l[0])
        globe.position.fromArray(l,1).lerp(scratch.fromArray(r,1),t)
        normal.fromArray(l,4).lerp(scratch.fromArray(r,4),t).normalize()
        pupil.position.copy(globe.position).add(scratch.copy(normal).multiply(globe.scale).multiplyScalar(.967))
        pupil.quaternion.setFromUnitVectors(up,normal)
        pupil.scale.set(eye.pupil,eye.pupil,eye.pupil*.34)
      }
    },
    dispose(){resources.forEach(x=>x.dispose())}
  }
}
