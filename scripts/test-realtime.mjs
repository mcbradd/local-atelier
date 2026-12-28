// Audio-only browser evidence. Never read back the canvas or request a film video.
import {chromium} from 'playwright'
import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {mkdir, readFile, writeFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'

const site = process.env.SITE || 'http://127.0.0.1:4175/'
const output = resolve(process.env.EVIDENCE || '.local/realtime/player/' + Date.now())
const films = ['forest-delivery', 'last-orders', 'contour', 'still-water', 'salt-circuit']
const rate = 48000
const hash = bytes => createHash('sha256').update(bytes).digest('hex')
const samples = file => execFileSync('ffmpeg', [
  '-nostdin', '-v', 'error', '-i', file, '-map', '0:a:0', '-ar', '48000',
  '-ac', '2', '-f', 'f32le', 'pipe:1'
], {maxBuffer: 16 * 1024 * 1024})

// Detect individual stem events in 10 ms bins. A gap of at least 100 ms
// separates events. The -40 dB threshold is relative to each stem's peak
// bin, independent of player output. This cannot establish audibility in a mix.
async function intervals(film) {
  const salt = film === 'salt-circuit'
  const folder = 'films/' + film + '/'
  const stems = salt ? [
    ['wind', 'site/media/wind.mp3', 0, 4.8],
    ['servo', 'site/media/servo.mp3', 5.6, 3],
    ['engine', 'site/media/ignition.mp3', 9.55, 9.03]
  ] : [['cue', folder + 'cue.flac', JSON.parse(await readFile(folder + 'study.json')).cueAt, 5.9]]
  const events = []
  for (const [id, file, start, length] of stems) {
    const pcm = samples(file)
    const limit = Math.min(length, (salt ? 18.58 : 15) - start, pcm.length / 8 / rate)
    const levels = []
    for (let bin = 0; bin < Math.ceil(limit * 100); bin++) {
      let sum = 0
      for (let i = bin * 480; i < Math.min((bin + 1) * 480, Math.round(limit * rate)); i++) {
        const time = i / rate
        const fade = salt ? (id === 'wind' ? Math.min(1, (4.8 - time) / 1.8) : 1)
          : Math.min(1, time / .12, 5.9 - time)
        sum += (pcm.readFloatLE(i * 8) ** 2 + pcm.readFloatLE(i * 8 + 4) ** 2) * fade ** 2
      }
      levels.push(sum)
    }
    const threshold = Math.max(...levels) * .0001
    let event
    for (let i = 0; i < levels.length; i++) {
      if (levels[i] <= threshold) continue
      if (!event || i - event.end >= 10) {
        event = {id, first: i, end: i + 1}
        events.push(event)
      }
      event.end = i + 1
      event.sourceOnset = start + event.first / 100
      event.interval = Math.min(event.end / 100, limit) - event.first / 100
    }
  }
  return events
}

// The worklet sees samples actually scheduled by the browser. It compares
// every channel with the WebAudio buffer, including any unexpected silence.
const processor = `
class Monitor extends AudioWorkletProcessor {
  constructor() {
    super()
    this.port.onmessage = ({data}) => {
      if (data.pcm) this.pcm = data.pcm
      else if (data.stop !== undefined) this.stop = data.stop
      else {
        this.stop = Infinity
        this.start = data.start
        this.offset = data.offset
        this.count = 0
        this.errors = 0
        this.mismatch = undefined
        this.first = null
        this.end = null
        this.extra = 0
      }
    }
  }
  process(inputs, outputs) {
    if (!this.pcm || this.start === undefined) return true
    const input = inputs[0]
    if (input.length === 2) {
      outputs[0][0].set(input[0])
      outputs[0][1].set(input[1])
    }
    for (let i = 0; i < 128; i++) {
      const index = currentFrame + i - this.start + this.offset
      if (index < this.offset || currentFrame + i >= this.stop) continue
      const left = input[0]?.[i] || 0
      const right = input[1]?.[i] || 0
      if (index >= this.pcm[0].length) {
        if (left || right) this.extra++
        continue
      }
      if (left !== this.pcm[0][index] || right !== this.pcm[1][index]) {
        this.errors++
        this.mismatch ??= {index, left, right, expected: this.pcm[0][index],
          advancedOneBlock: left === this.pcm[0][index + 128] && right === this.pcm[1][index + 128]}
      }
      if (left || right) {
        this.first ??= currentFrame + i
        this.end = currentFrame + i + 1
      }
      this.count++
    }
    if (currentFrame % 2048 === 0) {
      this.port.postMessage({start:this.start, offset:this.offset, count:this.count,
        errors:this.errors, mismatch:this.mismatch, first:this.first, end:this.end, extra:this.extra, clock:currentFrame})
    }
    return true
  }
}
registerProcessor('monitor',Monitor)
`

async function monitor(code) {
  const create = AudioContext.prototype.createBufferSource
  const resume = AudioContext.prototype.resume
  const meter = window.meter = {starts: [], observations: [], graph: {}}
  AudioContext.prototype.resume = async function() {
    await resume.call(this)
    meter.context = this
    const url = URL.createObjectURL(new Blob([code], {type: 'text/javascript'}))
    await this.audioWorklet.addModule(url)
    URL.revokeObjectURL(url)
    meter.node = new AudioWorkletNode(this, 'monitor', {outputChannelCount: [2]})
    meter.node.connect(this.destination)
    meter.node.port.onmessage = ({data}) => { meter.graph[data.start] = data }
  }
  AudioContext.prototype.createBufferSource = function() {
    const source = create.call(this)
    const connect = source.connect.bind(source)
    source.connect = () => connect(meter.node)
    const start = source.start.bind(source)
    const stop = source.stop.bind(source)
    source.stop = () => {
      meter.node.port.postMessage({stop: Math.round(this.currentTime * this.sampleRate)})
      stop()
    }
    source.start = (when, offset) => {
      const buffer = source.buffer
      if (!meter.pcm) {
        const pcm = [buffer.getChannelData(0), buffer.getChannelData(1)]
        meter.node.port.postMessage({pcm})
        meter.pcm = pcm
      }
      const command = {start: Math.round(when * this.sampleRate), offset: Math.round(offset * buffer.sampleRate)}
      meter.starts.push(command)
      meter.node.port.postMessage(command)
      start(when, offset)
    }
    return source
  }
}

async function test(browser, film) {
  const salt = film === 'salt-circuit'
  const master = salt ? 'site/media/reel.mp4' : 'films/' + film + '/film.mp4'
  const count = salt ? 891840 : 720000
  const fps = salt ? 24 : 16
  const frames = salt ? 447 : 240
  const raw = samples(master)
  const reference = raw.subarray(0, count * 8)
  const url = new URL('realtime/audio/' + film + '.f32', site)
  const pcm = Buffer.from(await (await fetch(url)).arrayBuffer())
  assert.equal(pcm.length, count * 8)
  assert.ok(reference.equals(pcm), film + ' shipped audio mismatch')
  const page = await browser.newPage({viewport: {width: 1440, height: 896}, reducedMotion: 'reduce'})
  page.setDefaultTimeout(45000)
  await page.addInitScript(monitor, processor)
  await page.goto(new URL(film + '/', site).href)
  await page.click('[data-realtime]')
  await page.waitForFunction(() => window.atelierPlayer?.state.ready)
  const run = fn => page.evaluate(fn)
  assert.equal(await run(() => atelierPlayer.state.sound), false)
  await page.click('[data-action=sound]')
  await page.waitForFunction(() => atelierPlayer.state.sound)
  await run(() => {
    const output = document.querySelector('.atelier-live output')
    new MutationObserver(() => {
      const {frame, time, elapsed, playing} = atelierPlayer.state
      if (playing) meter.observations.push({frame, time, elapsed, offset: elapsed - time, wall: performance.now()})
    }).observe(output, {childList: true})
    atelierPlayer.play()
  })
  await page.waitForFunction(() => !atelierPlayer.state.playing)
  await page.waitForFunction(() => meter.graph[meter.starts[0].start]?.clock > meter.starts[0].start + meter.pcm[0].length)
  const {graph, observations, sampleRate, channels, samplesPerChannel, bufferHash, last} = await run(async () => {
    const pcm = new Float32Array(meter.pcm[0].length * 2)
    for (let i = 0; i < pcm.length; i++) pcm[i] = meter.pcm[i % 2][i >> 1]
    const digest = await crypto.subtle.digest('SHA-256', pcm)
    return {graph: meter.graph[meter.starts[0].start], observations: meter.observations,
      sampleRate: meter.context.sampleRate, channels: meter.pcm.length, samplesPerChannel: meter.pcm[0].length,
      bufferHash: Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2,'0')).join(''),
      last: atelierPlayer.state}
  })
  assert.equal(last.frame, frames - 1)
  assert.equal(last.elapsed, frames / fps)
  assert.equal(bufferHash, hash(reference))
  const first = reference.findIndex((byte, index) => {
    if (index % 8) return false
    return reference.readFloatLE(index) || reference.readFloatLE(index + 4)
  }) / 8
  const launch = (graph.first - graph.start - first) / rate
  const cues = (await intervals(film)).map(event => {
    const rows = observations.filter(row => row.time < event.sourceOnset + event.interval && row.time + 1 / fps > event.sourceOnset)
    const maxOffset = rows.length ? Math.max(...rows.map(row => Math.abs(row.offset))) : null
    return {...event, observedOnset: event.sourceOnset + launch, maxOffset,
      passed: maxOffset !== null && maxOffset < 1 / fps && maxOffset < event.interval * .05}
  })
  const transport = await run(async () => {
    const p = atelierPlayer
    const wait = ms => new Promise(resolve => setTimeout(resolve, ms))
    p.seek(44)
    p.play()
    await wait(180)
    p.seek(10)
    await wait(160)
    p.pause()
    const paused = p.state
    await wait(150)
    const held = p.state
    p.orbit(.3, .2)
    p.setLight(.4)
    p.setPass('mesh')
    p.reset()
    const reset = p.state
    p.play()
    await wait(160)
    p.pause()
    const starts = meter.starts.slice(1)
    const probes = starts.map(command => meter.graph[command.start])
    p.release()
    return {paused, held, reset, starts, probes}
  })
  assert.deepEqual(transport.paused, transport.held)
  assert.equal(transport.reset.frame, transport.held.frame)
  assert.equal(transport.reset.pass, 'final')
  assert.equal(transport.reset.light, 0)
  assert.equal(transport.reset.yaw, 0)
  await page.close()
  const submitted = new Set(observations.map(row => row.frame))
  const missing = Array.from({length: frames}, (_, frame) => frame).filter(frame => !submitted.has(frame))
  const maxOffset = Math.max(...observations.map(row => Math.abs(row.offset)))
  return {film, sampleRate, channels, samplesPerChannel, pcmIdentical: true, sha256: bufferHash,
    decoderPadding: raw.length / 8 - count, graph, launch, cues, observations, transport, maxOffset, missing,
    passed: sampleRate === rate && graph.errors === 0 && graph.count === count && graph.extra === 0 &&
      transport.probes.every(probe => probe?.errors === 0) && missing.length === 0 &&
      maxOffset < 1 / fps && cues.every(cue => cue.passed)}
}

await mkdir(output, {recursive: true})
const file = resolve(output, 'audio.json')
const browser = await chromium.launch({channel: 'chrome', args: ['--enable-unsafe-swiftshader']})
const evidence = {site, version: browser.version(), type: 'AudioWorklet and frame submission clock, not physical output',
  cueMethod: '10 ms RMS windows, -40 dB relative to each stem peak, gap >=100 ms separates events',
  cueWindowUncertainty: .01, films: []}
try {
  for (const film of films) {
    const result = await test(browser, film)
    evidence.films.push(result)
    await writeFile(file, JSON.stringify(evidence, null, 2))
    console.log(film, {passed: result.passed, missing: result.missing.length, errors: result.graph.errors,
      maxOffset: result.maxOffset, failedCues: result.cues.filter(cue => !cue.passed).length})
  }
} finally {
  await browser.close()
}
console.log(file)
if (evidence.films.some(film => !film.passed)) process.exitCode = 1
