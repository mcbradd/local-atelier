/** Capture a visible, native-size player canvas without requesting reference footage.
 * node scripts/quality/capture.mjs BASE FRESH_DIR FILM REVISION INDICES
 * INDICES is "all" or a path to a JSON array. Use one fresh directory per film/run.
 */
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {mkdir, readFile, writeFile} from 'node:fs/promises'
import {resolve, join} from 'node:path'
import {chromium} from 'playwright'

const [base, target, film, revision, selection] = process.argv.slice(2)
const cuts = {'forest-delivery':[912,608,240,16], 'last-orders':[912,608,240,16],
  contour:[912,608,240,16], 'still-water':[960,544,240,16], 'salt-circuit':[1280,720,447,24]}
assert(base && target && Object.hasOwn(cuts, film) && /^[a-f0-9]{40}$/.test(revision) && selection,
  'Expected BASE FRESH_DIR FILM FULL_REVISION all|indices.json')
const [width,height,count,fps] = cuts[film]
const indices = selection === 'all' ? Array.from({length:count}, (_, i) => i) : JSON.parse(await readFile(selection))
assert(indices.length && indices.every((n, i) => Number.isInteger(n) && n >= 0 && n < count && (!i || n > indices[i-1])),
  'Indices must be unique and strictly increasing')
const url = new URL(base.endsWith('/') ? base : base+'/')
const revisionResponse = await fetch(new URL('revision.txt', url), {cache:'no-store'})
assert(revisionResponse.ok && (await revisionResponse.text()).trim() === revision, 'Served revision differs')
await mkdir(resolve(target, '..'), {recursive:true})
await mkdir(target)
const digest = bytes => createHash('sha256').update(bytes).digest('hex')
const browser = await chromium.launch({channel:'chrome'})
const manifest = {schema:1, film, revision, page:new URL(film+'/',url).href, browser:browser.version(),
  width,height,fps,frames:[], assets:{}, errors:[], started:new Date().toISOString()}
const pending = []
try {
  const context = await browser.newContext({viewport:{width:width+240,height:height+320},deviceScaleFactor:1, serviceWorkers:'block'})
  const page = await context.newPage()
  await page.route(/\.(?:mp4|webm|mov)(?:\?|$)/i, route => route.abort())
  page.on('pageerror', e => manifest.errors.push(String(e)))
  page.on('console', msg => {
    if (msg.type() === 'error' || /shader error|invalid_operation|framebuffer incomplete/i.test(msg.text())) manifest.errors.push(msg.text())
  })
  page.on('response', response => {
    const name = response.url()
    if (!name.startsWith(url.href)) return
    if (!response.ok() && response.status() !== 304) manifest.errors.push(response.status()+' '+name)
    if (!/\/realtime\/|\.glb(?:\?|$)|\/revision\.txt(?:\?|$)/.test(name)) return
    pending.push(response.body().then(bytes => {manifest.assets[name] = digest(bytes)}).catch(e => manifest.errors.push(String(e))))
  })
  await page.goto(manifest.page, {waitUntil:'load'})
  await page.locator('[data-realtime]').click()
  await page.waitForFunction(() => window.atelierPlayer?.state.ready, undefined, {timeout:90000})
  await page.evaluate(({width,height}) => {
    const {canvas} = window.atelierPlayer
    // Remove CSS resampling. Drawing buffer, camera and model are untouched.
    canvas.style.width = width+'px'
    canvas.style.height = height+'px'
    canvas.style.alignSelf = 'start'
    canvas.blur()
    window.atelierPlayer.pause()
    window.atelierPlayer.reset()
  }, {width,height})
  const canvas = page.locator('.atelier-live canvas')
  manifest.renderer = await canvas.evaluate(node => {
    const gl=node.getContext('webgl2'), info=gl.getExtension('WEBGL_debug_renderer_info')
    return info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)
  })
  for (const frame of indices) {
    const snapshot = await page.evaluate(async frame => {
      const player = window.atelierPlayer
      player.seek(frame)
      await new Promise(requestAnimationFrame)
      const {canvas,state} = player
      return {state, drawing:[canvas.width,canvas.height], css:[canvas.clientWidth,canvas.clientHeight]}
    },frame)
    assert.deepEqual(snapshot.drawing,[width,height])
    assert.deepEqual(snapshot.css,[width,height])
    assert(snapshot.state.frame === frame && !snapshot.state.playing && snapshot.state.ready)
    const file=String(frame).padStart(4,'0')+'.png'
    const pixels=await canvas.screenshot({path:join(target,file),animations:'disabled'})
    manifest.frames.push({frame,file,sha256:digest(pixels),time:snapshot.state.time, shot:snapshot.state.shot,
      localFrame:snapshot.state.localFrame, light:snapshot.state.light, yaw:snapshot.state.yaw, pitch:snapshot.state.pitch, pass:snapshot.state.pass})
  }
  await Promise.all(pending)
  assert(Object.keys(manifest.assets).some(name => name.includes('/realtime/player.js')), 'Player response not observed')
  assert.deepEqual(manifest.errors,[])
  manifest.complete=true
} finally {
  await writeFile(join(target,'capture.json'),JSON.stringify(manifest,null,2)+'\n')
  await browser.close()
}
