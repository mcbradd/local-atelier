import {build} from 'esbuild'
import {execFileSync} from 'node:child_process'
import {mkdir, readdir, unlink, writeFile} from 'node:fs/promises'
import {resolve} from 'node:path'

const root = 'portfolio/realtime'
const shorts = ['forest-delivery', 'last-orders', 'contour', 'still-water']
const films = [...shorts, 'salt-circuit']
const entries = films.map(slug => {
  const file = resolve('src/realtime/scenes', slug + '.js')
  return JSON.stringify(slug) + ': () => import(' + JSON.stringify(file) + ')'
})
const result = await build({
  stdin: {
    contents: 'import {install} from "./src/realtime/player.js"; install({' + entries.join(',') + '})',
    resolveDir: process.cwd()
  },
  bundle: true, splitting: true, minify: true, format: 'esm', target: 'es2022',
  outdir: root, entryNames: 'player', chunkNames: 'chunks/[name]-[hash]',
  legalComments: 'linked', write: false
})
const audio = []
for (const slug of films) {
  const salt = slug === 'salt-circuit'
  const samples = salt ? 891840 : 720000
  const file = salt ? 'site/media/reel.mp4' : 'films/' + slug + '/film.mp4'
  const pcm = execFileSync('ffmpeg', [
    '-nostdin', '-v', 'error', '-i', file, '-map', '0:a:0',
    '-af', 'atrim=end_sample=' + samples, '-f', 'f32le', 'pipe:1'
  ], {maxBuffer: 8 * 1024 * 1024})
  if (pcm.length !== samples * 8) throw Error('Incorrect PCM length for ' + slug)
  audio.push({path: resolve(root, 'audio', slug + '.f32'), contents: pcm})
}
await mkdir(root + '/audio', {recursive: true})
await mkdir(root + '/chunks', {recursive: true})
const outputs = [...result.outputFiles, ...audio]
for (const file of outputs) await writeFile(file.path, file.contents)
for (const name of await readdir(root + '/chunks')) {
  const path = resolve(root, 'chunks', name)
  if (!outputs.some(file => file.path === path)) await unlink(path)
}
