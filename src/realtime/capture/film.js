import { makeEyes } from './eyes.js'
import { extendWoodland } from './woodland-set.js'
/** Load closed, painted world-space surfaces and their calibrated camera and skeletal motion. */
async function fetchData(url, kind) {
  const response = await fetch(url)
  if (!response.ok) throw new Error(`Failed to load ${url} (${response.status})`)
  return response[kind]()
}

function bracket(times, t) {
  if (t <= times[0]) return [0, 0, 0]
  const last = times.length - 1
  if (t >= times[last]) return [last, last, 0]
  let a = 0, b = last
  while (b - a > 1) {
    const mid = (a + b) >> 1
    if (times[mid] > t) b = mid
    else a = mid
  }
  return [a, b, (t - times[a]) / (times[b] - times[a])]
}

async function loadShot({ THREE: T, assetURL }, slug, key) {
  const path = name => assetURL(`data/${slug}/${key}/${name}`)
  const [spec, buffer] = await Promise.all([
    fetchData(path('shot.json'), 'json'), fetchData(path('mesh.bin'), 'arrayBuffer')
  ])
  const view = (Type, [offset, count]) => new Type(buffer, offset, count)
  const root = new T.Group()
  const objects = []
  const loader = new T.TextureLoader()
  const scratch = new T.Quaternion()
  const resources = new Set()
  const ready = await Promise.allSettled(spec.objects.map(async (part, index) => {
    const map = await loader.loadAsync(path(part.albedo))
    resources.add(map)
    map.colorSpace = T.SRGBColorSpace
    map.flipY = false
    map.anisotropy = 4
    const geometry = new T.BufferGeometry()
    resources.add(geometry)
    geometry.setAttribute('position', new T.BufferAttribute(view(Float32Array, part.vertices), 3))
    geometry.setAttribute('uv', new T.BufferAttribute(view(Uint16Array, part.uv), 2, true))
    geometry.setIndex(new T.BufferAttribute(view(Uint32Array, part.triangles), 1))
    geometry.computeVertexNormals()
    const materials = {
      final: new T.MeshPhysicalMaterial({ map, roughness: part.roughness, metalness: part.metalness, specularIntensity: part.specular ?? .035 }),
      clay: new T.MeshStandardMaterial({ color: 0xaaaaaa, roughness: .84 }),
      mesh: new T.MeshBasicMaterial({ color: 0x82c5b7, wireframe: true }),
      ids: new T.MeshBasicMaterial({ color: new T.Color().setHSL((index*.61803)%1, .72, .49), toneMapped: false }),
      effects: new T.MeshBasicMaterial({ color: 0 })
    }
    Object.values(materials).forEach(material => resources.add(material))
    if (part.groups) {
      const finishes = [], regions = []
      part.groups.forEach((group, i) => {
        geometry.addGroup(group.start,group.count,i)
        const finish=materials.final.clone()
        finish.name=group.name
        const id=materials.ids.clone()
        id.name=group.name
        id.color.setHSL(((index+i*.127)*.61803)%1,.72,.49)
        resources.add(finish);resources.add(id)
        finishes.push(finish);regions.push(id)
      })
      materials.final=finishes;materials.ids=regions
    }
    const skin = part.skin
    let mesh, animate
    if (skin) {
      mesh = new T.SkinnedMesh(geometry, materials.final)
      const nodes = view(Float32Array, skin.nodes)
      const indices = view(Uint8Array, skin.near)
      const weights = view(Uint8Array, skin.weights)
      const poses = view(Float32Array, skin.poses)
      const count = geometry.getAttribute('position').count
      const influence = new Uint16Array(count * 4)
      const weight = new Float32Array(count * 4)
      for (let i = 0; i < count; i++) {
        for (let j = 0; j < skin.stride; j++) {
          influence[i*4+j] = indices[i*skin.stride+j]
          weight[i*4+j] = weights[i*skin.stride+j] / 255
        }
      }
      geometry.setAttribute('skinIndex', new T.Uint16BufferAttribute(influence, 4))
      geometry.setAttribute('skinWeight', new T.Float32BufferAttribute(weight, 4))
      mesh.normalizeSkinWeights()
      const bones = []
      for (let n = 0; n < nodes.length; n += 3) {
        const bone = new T.Bone()
        bone.position.fromArray(nodes, n)
        bone.name = `${part.name}-joint-${n/3}`
        mesh.add(bone)
        bones.push(bone)
      }
      mesh.updateMatrixWorld(true)
      const skeleton = new T.Skeleton(bones)
      mesh.bind(skeleton)
      resources.add(skeleton)
      animate = frame => {
        const [a,b,mix] = bracket(skin.times, frame)
        for (let n = 0; n < bones.length; n++) {
          const bone = bones[n]
          const i = 7*(a*bones.length+n), j = 7*(b*bones.length+n)
          bone.position.set(
            nodes[n*3]+poses[i]+(poses[j]-poses[i])*mix,
            nodes[n*3+1]+poses[i+1]+(poses[j+1]-poses[i+1])*mix,
            nodes[n*3+2]+poses[i+2]+(poses[j+2]-poses[i+2])*mix
          )
          bone.quaternion.fromArray(poses, i+3).slerp(scratch.fromArray(poses,j+3), mix)
        }
      }
    } else {
      mesh = new T.Mesh(geometry, materials.final)
    }
    if (part.morph) {
      geometry.morphTargetsRelative = true
      geometry.morphAttributes.position = [new T.BufferAttribute(view(Float32Array, part.morph.offset), 3)]
      mesh.updateMorphTargets()
      const move = animate
      const keys = part.morph.keys
      const times = keys.map(k => k[0])
      animate = frame => {
        move?.(frame)
        const [a,b,alpha] = bracket(times, frame)
        mesh.morphTargetInfluences[0] = keys[a][1] + (keys[b][1]-keys[a][1])*alpha
      }
    }
    mesh.castShadow=part.kind==="registered"
    mesh.receiveShadow=part.name==="moss-covered-log"
    mesh.name = part.name
    mesh.userData.componentID = index+1
    mesh.userData.surface = part.kind
    mesh.userData.components = part.groups?.map(g=>g.name) || [part.name]
    mesh.frustumCulled = false
    root.add(mesh)
    objects.push({ mesh, materials, animate })
  }))
  const failed = ready.find(result => result.status === 'rejected')
  if (failed) {
    resources.forEach(resource => resource.dispose())
    throw failed.reason
  }
  const dressing = spec.dressing ? await extendWoodland(T,root,spec,path) : null
  const ocular=makeEyes(T,root,spec.eyes)
  const cameraTimes = spec.cameras.map(p => p[0])
  const pos = new T.Vector3()
  return {
    root, background: dressing?.background, woodland: !!spec.dressing, fov: spec.fov, target: new T.Vector3(...spec.target),
    pose(camera, frame, pass) {
      dressing?.pass(pass)
      ocular.update(frame,pass)
      const [a,b,mix] = bracket(cameraTimes, frame)
      const left = spec.cameras[a], right = spec.cameras[b]
      camera.position.fromArray(left,1).lerp(pos.fromArray(right,1),mix)
      camera.quaternion.fromArray(left,4).slerp(scratch.fromArray(right,4),mix)
      for (const object of objects) {
        object.mesh.material = object.materials[pass] || object.materials.final
        object.animate?.(frame)
      }
    },
    dispose() { ocular.dispose(); dressing?.dispose(); resources.forEach(resource => resource.dispose()) }
  }
}

export async function createCapturedFilm(context, slug, keys) {
  const { THREE: T } = context
  const loaded = await Promise.allSettled(keys.map(key => loadShot(context, slug, key)))
  const shots = loaded.filter(r => r.status === 'fulfilled').map(r => r.value)
  const error = loaded.find(r => r.status === 'rejected')
  if (error) { shots.forEach(s => s.dispose()); throw error.reason }
  const scene = new T.Scene()
  scene.background = new T.Color(0x27352b)
  const camera = new T.PerspectiveCamera(shots[0].fov, 1.5, .025, 130)
  const orbitTarget = new T.Vector3()
  const viewPos = new T.Vector3()
  let clearance = null
  let active = shots[0]
  const ambient = new T.AmbientLight(0xffffff, Math.PI*.68)
  const keyLight = new T.DirectionalLight(0xffffff, Math.PI*.48)
  const lightAxis = new T.Vector3(0,1,0)
  scene.add(ambient, keyLight, keyLight.target)
  for (const shot of shots) { shot.root.visible = false; scene.add(shot.root) }
  function update({ frame, shot, pass='final', light=0 }) {
    const current = shots[shot]
    if (!current) throw new Error(`Invalid capture shot ${shot}`)
    shots.forEach(s => { s.root.visible = s === current })
    camera.fov = current.fov
    camera.updateProjectionMatrix()
    active=current
    current.pose(camera,frame,pass)
    clearance=current.woodland ? -.9 : null
    orbitTarget.copy(current.target)
    keyLight.position.set(-.33,.59,.74).applyAxisAngle(lightAxis, light)
    keyLight.target.position.set(0,0,0)
  }
  update({frame:0,shot:0})
  function render() {
    if(clearance!==null && camera.position.y<clearance){
      // Slide along the permitted world floor, retaining the inspection radius and yaw.
      viewPos.copy(camera.position).sub(orbitTarget)
      const radius=viewPos.length(), height=clearance-orbitTarget.y
      viewPos.y=0
      viewPos.setLength(Math.sqrt(Math.max(0,radius*radius-height*height)))
      camera.position.copy(orbitTarget).add(viewPos);camera.position.y=clearance
      camera.lookAt(orbitTarget)
    }
    if(active.background)scene.background=active.background(context.renderer,camera)
    context.renderer.render(scene,camera)
  }
  return { scene, camera, orbitTarget, update, render, dispose() { shots.forEach(s => s.dispose()) } }
}
