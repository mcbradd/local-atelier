import * as THREE from 'three'

const passes = ['final', 'clay', 'mesh', 'ids', 'effects']
const clamp = (value, low, high) => Math.min(high, Math.max(low, value))
const assetURL = path => new URL(path, import.meta.url).href

function edit(slug) {
  if (slug === 'salt-circuit') return {
    width: 1280, height: 720, fps: 24, frames: 447, samples: 891840,
    cuts: [0, 66, 138, 215, 253, 339],
    fade: frame => Math.min(1, frame / (24 * .22), 18.55 - frame / 24)
  }
  return {
    width: slug === 'still-water' ? 960 : 912,
    height: slug === 'still-water' ? 544 : 608,
    fps: 16, frames: 240, samples: 720000, cuts: [0, 80, 160],
    fade: frame => Math.min(1, frame / 5, (240 - frame) / 14)
  }
}

// Blend black into the rendered display codes, including diagnostic captures.
function fadeLayer() {
  const scene = new THREE.Scene()
  const camera = new THREE.Camera()
  const geometry = new THREE.PlaneGeometry(2, 2)
  const material = new THREE.MeshBasicMaterial({
    color: 0, transparent: true, depthTest: false, depthWrite: false, toneMapped: false
  })
  const plane = new THREE.Mesh(geometry, material)
  plane.frustumCulled = false
  scene.add(plane)
  return {
    draw(renderer, amount) {
      if (amount <= 0) return
      material.opacity = amount
      const clear = renderer.autoClear
      renderer.autoClear = false
      renderer.render(scene, camera)
      renderer.autoClear = clear
    },
    dispose() {
      geometry.dispose()
      material.dispose()
    }
  }
}

function rotate(film, yaw, pitch) {
  if (!yaw && !pitch) return
  const camera = film.camera
  const pivot = film.orbitTarget ?? camera.getWorldDirection(new THREE.Vector3()).add(camera.position)
  const offset = camera.position.clone().sub(pivot)
  const up = new THREE.Vector3(0, 1, 0).applyQuaternion(camera.quaternion)
  const right = new THREE.Vector3(1, 0, 0).applyQuaternion(camera.quaternion)
  const turn = new THREE.Quaternion().setFromAxisAngle(up, yaw)
  turn.multiply(new THREE.Quaternion().setFromAxisAngle(right, pitch))
  camera.position.copy(offset.applyQuaternion(turn).add(pivot))
  camera.quaternion.premultiply(turn)
  camera.updateMatrixWorld()
}

async function loadMix(context, slug, samples, signal) {
  const response = await fetch(assetURL('audio/' + slug + '.f32'), {signal})
  if (!response.ok) throw Error('Mix download failed')
  const data = new DataView(await response.arrayBuffer())
  if (data.byteLength !== samples * 8) throw Error('Incorrect mix duration')
  const mix = context.createBuffer(2, samples, 48000)
  for (let channel = 0; channel < 2; channel++) {
    const output = mix.getChannelData(channel)
    for (let i = 0; i < samples; i++) output[i] = data.getFloat32(i * 8 + channel * 4, true)
  }
  return mix
}

function controls(title, cut) {
  const labels = cut.cuts.length === 6
    ? ['Salt flats', 'Pilot', 'Field scout', 'Discharge', 'Rover', 'Pursuit']
    : Array.from(document.querySelectorAll('.timeline button span'), span => span.lastChild.textContent)
  const dialog = document.createElement('dialog')
  dialog.className = 'atelier-live'
  dialog.setAttribute('aria-labelledby', 'live-title')
  dialog.innerHTML = `
    <div class="live-head">
      <h2 id="live-title"></h2>
      <button data-action="full">Fullscreen</button>
      <button data-action="close" autofocus>Close</button>
    </div>
    <div class="live-view">
      <canvas tabindex="0" aria-label="3D view. Drag or use arrow keys to orbit. Home resets the view."></canvas>
      <div class="live-status"><span role="status"></span><button data-action="retry" hidden>Retry</button></div>
    </div>
    <fieldset disabled>
      <div class="live-cuts" aria-label="Jump to shot" role="group">
        ${cut.cuts.map((frame, shot) => '<button data-frame="' + (frame + 8) + '"><b>0' + (shot + 1) + '</b><span></span></button>').join('')}
      </div>
      <div class="live-time">
        <output aria-live="off"></output>
        <input type="range" aria-label="Frame" min="0" max="${cut.frames - 1}" value="0">
        <span class="live-fps">${cut.fps} fps</span>
      </div>
      <div class="live-tools">
      <div class="live-transport">
        <button data-action="play">Play</button>
        <button data-action="prev" aria-label="Previous frame">−1</button>
        <button data-action="next" aria-label="Next frame">+1</button>
        <button data-action="replay">Replay</button>
        <button data-action="sound" aria-pressed="false">Sound</button>
        <button data-action="reset">Reset</button>
      </div>
        <label>View <select>
          ${passes.map(pass => '<option value="' + pass + '">' + (pass === 'ids' ? 'IDs' : pass[0].toUpperCase() + pass.slice(1)) + '</option>').join('')}
        </select></label>
        <label>Light <input type="range" min="-180" max="180" value="0"></label>
        <span>Drag or use arrows to orbit</span>
      </div>
    </fieldset>`
  dialog.querySelector('h2').textContent = title
  for (const [shot, control] of dialog.querySelectorAll('[data-frame]').entries()) {
    const name = labels[shot] ?? ''
    control.setAttribute('aria-label', ('Shot ' + (shot + 1) + ' ' + name).trim())
    control.querySelector('span').textContent = name
  }
  document.body.append(dialog)
  return dialog
}

export function install(scenes) {
  const trigger = document.querySelector('[data-realtime]')
  const slug = trigger.dataset.realtime
  const cut = edit(slug)
  const duration = cut.frames / cut.fps
  const dialog = controls(document.querySelector('h1').innerText.replace(/\s+/g, ' '), cut)
  const find = selector => dialog.querySelector(selector)
  const button = name => find('[data-action="' + name + '"]')
  const frameInput = find('input')
  const lightInput = find('label input')
  const canvas = find('canvas')
  const initial = {frame: 0, shot: 0, localFrame: 0, time: 0, localTime: 0,
    yaw: 0, pitch: 0, light: 0, pass: 'final', playing: false, sound: false, ready: false}
  const state = {...initial}
  let renderer, layer, film, pending, session, audio, mix, source, loading
  let offset = 0, start = 0, raf = 0, preview = false
  let priorTick, interval = 1000 / 60, renderTime = 0
  let timer = 0, generation = 0
  const deadlines = new MessageChannel()
  let audioAnchor, wallAnchor
  deadlines.port1.onmessage = ({data}) => {
    if (data === generation && state.playing) tick()
  }

  function status(message = '', retry = false) {
    find('[role=status]').textContent = message
    button('retry').hidden = !retry
    find('.live-status').hidden = !message
  }

  function refresh() {
    const {frame, shot, time, playing, sound, ready} = state
    find('fieldset').disabled = !ready
    find('output').textContent = time.toFixed(3) + ' s  ·  Frame ' + frame + ' / ' + (cut.frames - 1)
    frameInput.value = frame
    frameInput.style.setProperty('--progress', (frame * 100 / (cut.frames - 1)) + '%')
    lightInput.value = Math.round(state.light * 180 / Math.PI)
    find('select').value = state.pass
    button('play').textContent = playing ? 'Pause' : 'Play'
    button('sound').setAttribute('aria-pressed', sound)
    button('prev').disabled = frame === 0
    button('next').disabled = frame === cut.frames - 1
    for (const [index, control] of dialog.querySelectorAll('[data-frame]').entries()) {
      control.setAttribute('aria-pressed', shot === index)
    }
  }

  function draw(frame) {
    if (!state.ready) return
    const begin = performance.now()
    const shot = cut.cuts.findLastIndex(cutFrame => cutFrame <= frame)
    const localFrame = frame - cut.cuts[shot]
    const pose = {frame, shot, localFrame, time: frame / cut.fps, localTime: localFrame / cut.fps,
      light: state.light, pass: state.pass}
    Object.assign(state, pose)
    try {
      film.update(pose)
      rotate(film, state.yaw, state.pitch)
      if (film.render) film.render(pose)
      else renderer.render(film.scene, film.camera)
      layer.draw(renderer, 1 - clamp(cut.fade(frame), 0, 1))
      refresh()
      renderTime = .75 * renderTime + .25 * (performance.now() - begin)
    } catch (error) {
      fail(error)
    }
  }

  function clock() {
    if (!source) return performance.now() / 1000
    const now = performance.now()
    if (audioAnchor !== undefined && now - wallAnchor < 8) {
      return audioAnchor + (now - wallAnchor) / 1000
    }
    const stamp = audio.getOutputTimestamp?.()
    if (!stamp?.performanceTime) {
      return audio.currentTime - (audio.outputLatency || 0) - (audio.baseLatency || 0)
    }
    audioAnchor = Math.min(audio.currentTime, stamp.contextTime + (now - stamp.performanceTime) / 1000)
    wallAnchor = now
    return audioAnchor
  }

  function elapsed() {
    return clamp(offset + Math.max(0, clock() - start), 0, duration)
  }

  function presentationTime() {
    // Choose the closest display opportunity to each presentation boundary.
    // A delayed frame must not move the playback origin or stretch the edit.
    const lead = Math.min(1000 / cut.fps, renderTime + interval / 2)
    return clamp(offset + Math.max(0, clock() - start + lead / 1000), 0, duration)
  }

  function stop() {
    generation++
    clearTimeout(timer)
    cancelAnimationFrame(raf)
    state.playing = false
    source?.stop()
    source?.disconnect()
    source = undefined
    audioAnchor = undefined
  }

  function pause() {
    if (!state.playing) return
    offset = Math.max(elapsed(), state.frame / cut.fps)
    stop()
    draw(Math.min(cut.frames - 1, Math.floor(offset * cut.fps)))
  }

  function tick(stamp) {
    if (priorTick !== undefined && stamp > priorTick) {
      const delta = stamp - priorTick
      if (delta <= 50) interval = .8 * interval + .2 * delta
    }
    if (stamp !== undefined) priorTick = stamp
    const time = elapsed()
    const target = source ? time + renderTime / 1000 : presentationTime()
    const frame = Math.min(cut.frames - 1, Math.floor(target * cut.fps))
    if (frame !== state.frame) draw(frame)
    if (time >= duration) {
      offset = duration
      stop()
      refresh()
    }
    if (!state.playing) return
    if (!source) {
      raf = requestAnimationFrame(tick)
      return
    }
    // The decoded mix is the epoch. A short timer covers most of each frame,
    // then message tasks cover the sub-frame remainder without a busy loop.
    const next = Math.min(duration, (state.frame + 1) / cut.fps)
    const delay = (next - elapsed()) * 1000 - (next === duration ? 0 : renderTime)
    if (delay > 3) timer = setTimeout(tick, delay - 2)
    else deadlines.port2.postMessage(generation)
  }

  function play() {
    if (!state.ready || state.playing || document.hidden) return
    if (preview || offset >= duration) seek(0)
    if (!state.ready) return
    for (const media of document.querySelectorAll('audio,video')) media.pause()
    if (state.sound && mix && audio.state === 'running') {
      source = audio.createBufferSource()
      source.buffer = mix
      source.connect(audio.destination)
      // Give the audio thread time to schedule the first sample in a future block.
      start = (Math.round(audio.currentTime * audio.sampleRate) + 1280) / audio.sampleRate
      source.start(start, Math.min(mix.duration, offset))
    } else {
      start = performance.now() / 1000
    }
    state.playing = true
    priorTick = undefined
    refresh()
    if (source) tick()
    else raf = requestAnimationFrame(tick)
  }

  function seek(frame) {
    if (!state.ready || !Number.isFinite(frame)) return
    const resume = state.playing
    stop()
    preview = false
    frame = clamp(Math.round(frame), 0, cut.frames - 1)
    offset = frame / cut.fps
    draw(frame)
    if (resume) play()
  }

  function step(delta) {
    pause()
    seek(state.frame + delta)
  }

  function reset() {
    if (!state.ready) return
    pause()
    Object.assign(state, {yaw: 0, pitch: 0, light: 0, pass: 'final'})
    draw(state.frame)
  }

  function orbit(yaw, pitch) {
    state.yaw = clamp(yaw, -Math.PI / 3, Math.PI / 3)
    state.pitch = clamp(pitch, -Math.PI / 4, Math.PI / 4)
    draw(state.frame)
  }

  function setLight(angle) {
    state.light = clamp(angle, -Math.PI, Math.PI)
    draw(state.frame)
  }

  function setPass(pass) {
    if (!passes.includes(pass)) throw RangeError('Unknown view')
    state.pass = pass
    draw(state.frame)
  }

  function capture(frame) {
    pause()
    seek(frame)
    if (!state.ready) throw Error('Scene unavailable')
    return canvas.toDataURL('image/png')
  }

  function releaseResources() {
    stop()
    session?.abort()
    session = pending = loading = undefined
    audio?.close()
    audio = mix = undefined
    film?.dispose()
    layer?.dispose()
    renderer?.dispose()
    film = renderer = layer = undefined
    Object.assign(state, initial)
    offset = 0
    renderTime = 0
    interval = 1000 / 60
    button('sound').textContent = 'Sound'
    refresh()
  }

  function release() {
    if (document.fullscreenElement === dialog) document.exitFullscreen()
    releaseResources()
    dialog.close()
  }

  function fail(error) {
    console.error(error)
    releaseResources()
    status('3D unavailable. Retry or close to watch the film.', true)
  }

  async function startScene(signal) {
    try {
      const context = canvas.getContext('webgl2', {antialias: true, alpha: false, preserveDrawingBuffer: true})
      if (!context || context.isContextLost()) throw Error('WebGL 2 unavailable')
      const view = new THREE.WebGLRenderer({canvas, context, antialias: true})
      renderer = view
      view.setSize(cut.width, cut.height, false)
      layer = fadeLayer()
      const module = await scenes[slug]()
      if (signal.aborted) return
      const instance = await module.createFilm({THREE, renderer: view, assetURL})
      if (signal.aborted) {
        instance.dispose()
        return
      }
      film = instance
      await film.ready
      if (signal.aborted) return
      // Prepare visible materials before the first timed playback. The film
      // supplies every directed pose, including the opening preview.
      for (const [shot, frame] of cut.cuts.entries()) {
        film.update({frame, shot, localFrame: 0, time: frame / cut.fps, localTime: 0, light: 0, pass: 'final'})
        view.compile(film.scene, film.camera)
      }
      state.ready = true
      status()
      seek(8)
      preview = true
    } catch (error) {
      if (!signal.aborted) fail(error)
    }
  }

  function open() {
    if (pending) return pending
    for (const media of document.querySelectorAll('audio,video')) media.pause()
    if (!dialog.open) dialog.showModal()
    status('Loading 3D…')
    session = new AbortController()
    pending = startScene(session.signal)
    return pending
  }

  async function sound() {
    if (loading || !state.ready) return
    const signal = session.signal
    if (state.sound) {
      const resume = state.playing
      pause()
      state.sound = false
      if (resume) play()
      refresh()
      return
    }
    loading = true
    button('sound').textContent = 'Loading…'
    try {
      audio ??= new AudioContext({sampleRate: 48000})
      await audio.resume()
      if (signal.aborted) return
      const buffer = mix ?? await loadMix(audio, slug, cut.samples, signal)
      if (signal.aborted) return
      mix = buffer
      const resume = state.playing
      pause()
      state.sound = true
      if (resume) play()
      refresh()
    } catch {
      if (!signal.aborted) button('sound').textContent = 'Retry sound'
    } finally {
      if (!signal.aborted) {
        loading = false
        if (state.sound) button('sound').textContent = 'Sound'
      }
    }
  }

  button('play').onclick = () => state.playing ? pause() : play()
  button('prev').onclick = () => step(-1)
  button('next').onclick = () => step(1)
  button('replay').onclick = () => { seek(0); play() }
  for (const control of dialog.querySelectorAll('[data-frame]')) {
    control.onclick = () => {
      pause()
      seek(Number(control.dataset.frame))
    }
  }
  button('reset').onclick = reset
  button('sound').onclick = sound
  button('retry').onclick = open
  button('close').onclick = release
  button('full').hidden = !document.fullscreenEnabled
  button('full').onclick = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen()
      else await dialog.requestFullscreen()
    } catch {
      button('full').textContent = 'Retry fullscreen'
    }
  }
  document.addEventListener('fullscreenchange', () => {
    button('full').textContent = document.fullscreenElement ? 'Exit fullscreen' : 'Fullscreen'
  })
  frameInput.oninput = () => seek(Number(frameInput.value))
  lightInput.oninput = () => setLight(Number(lightInput.value) * Math.PI / 180)
  find('select').onchange = event => setPass(event.target.value)
  canvas.onkeydown = event => {
    const keys = {
      ArrowLeft: () => orbit(state.yaw - .08, state.pitch),
      ArrowRight: () => orbit(state.yaw + .08, state.pitch),
      ArrowUp: () => orbit(state.yaw, state.pitch + .08),
      ArrowDown: () => orbit(state.yaw, state.pitch - .08),
      Home: () => orbit(0, 0),
      ' ': button('play').onclick
    }
    if (state.ready && Object.hasOwn(keys, event.key)) {
      event.preventDefault()
      keys[event.key]()
    }
  }
  let drag
  canvas.onpointerdown = event => {
    if (!state.ready || !event.isPrimary) return
    canvas.setPointerCapture(event.pointerId)
    drag = {id: event.pointerId, x: event.clientX, y: event.clientY, yaw: state.yaw, pitch: state.pitch}
  }
  canvas.onpointermove = event => {
    if (drag?.id !== event.pointerId || !state.ready) return
    orbit(drag.yaw + (event.clientX - drag.x) * .006, drag.pitch + (drag.y - event.clientY) * .006)
  }
  canvas.onlostpointercapture = () => { drag = undefined }
  canvas.addEventListener('webglcontextlost', event => {
    event.preventDefault()
    if (dialog.open) fail(Error('WebGL context lost'))
  })
  dialog.oncancel = release
  dialog.onclose = () => { if (!dialog.open && session) releaseResources() }
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause() })
  document.addEventListener('play', pause, true)
  window.addEventListener('pagehide', release)
  window.atelierPlayer = {open, seek, play, pause, step, reset, orbit, setLight, setPass, capture, release, canvas,
    get state() { return {...state, elapsed: state.playing ? elapsed() : offset, interval, renderTime} }}
}
