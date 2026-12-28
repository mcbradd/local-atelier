import {build} from 'esbuild'
import {mkdir,writeFile} from 'node:fs/promises'
import {execFileSync} from 'node:child_process'
await mkdir('site/js',{recursive:true})
await build({entryPoints:['src/view.js'],bundle:true,format:'esm',minify:true,target:'es2022',outdir:'site/js',legalComments:'linked'})
const peaks={}
for (const id of ['score','ignition','servo','wind']){
 const data=execFileSync('ffmpeg',['-loglevel','error','-i','site/media/'+id+'.mp3','-ar','8000','-ac','1','-f','s16le','-'])
 const bins=Array(58).fill(0)
 for(let i=0;i<data.length;i+=2){
   const ix=Math.floor(i*bins.length/data.length)
   bins[ix]=Math.max(bins[ix],Math.abs(data.readInt16LE(i)))
 }
 const max=Math.max(...bins)
 peaks[id]=bins.map(v=>Math.round(94*Math.pow(v/max,.62)))
}
await writeFile('site/js/waves.js','export default '+JSON.stringify(peaks)+'\n')
