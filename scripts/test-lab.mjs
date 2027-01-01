import assert from 'node:assert/strict'
import {chromium} from 'playwright'
import {AxeBuilder} from '@axe-core/playwright'
import {execFileSync} from 'node:child_process'
const url=process.argv[2]||'http://127.0.0.1:4175/lab/'
const b=await chromium.launch({channel:'chrome'})
const errors=[]
const checkPixels=async (p,selector,file,frame)=>{
 const raw=execFileSync('ffmpeg',['-loglevel','error','-i',file,'-vf','select=eq(n\\,'+frame+')','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'],{maxBuffer:8e6})
 const ref=[]
 for(let k=0;k<raw.length;k+=291)ref.push(...raw.subarray(k,k+3))
 const pix=await p.locator(selector).evaluate(el=>{
  const c=document.createElement('canvas');c.width=el.videoWidth||el.width;c.height=el.videoHeight||el.height
  const ctx=c.getContext('2d');ctx.drawImage(el,0,0)
  const data=ctx.getImageData(0,0,c.width,c.height).data,out=[]
  for(let k=0;k<data.length;k+=388)out.push(...data.subarray(k,k+3))
  return out
 })
 assert.equal(pix.length,ref.length)
 const err=pix.reduce((v,n,i)=>v+Math.abs(n-ref[i]),0)/pix.length
 console.log(file,frame,err);assert(err<5,selector+' pixel mean error '+err)
}
try{
 for(const width of [1440,390,768,320]){
 const ctx=await b.newContext({viewport:{width,height:850},hasTouch:width<=390,isMobile:width<=390})
 const p=await ctx.newPage();p.setDefaultTimeout(14000)
 p.on('pageerror',e=>errors.push(e.message))
 p.on('response',r=>{if(r.status()>=400)errors.push([r.url(),r.status()])})
 await p.goto(url)
 await p.waitForSelector('.note b')
 const click=async s=>p.locator(s).click()
 const move=async(s,value)=>p.locator(s).evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('input'))},value)
 const seek=async(n)=>p.waitForFunction(n=>{const v=document.querySelector('video');return v?.readyState>=2&&!v.seeking&&Math.floor(v.currentTime*16)===n},n)
 for(let i=0;i<6;i++){
  if(i)await p.locator('nav a').nth(i).click()
  await p.waitForFunction(i=>document.querySelector('nav a[aria-current]')===document.querySelectorAll('nav a')[i],i)
  await p.evaluate(()=>document.fonts.ready)
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  if(!i){
   await p.locator('#split').press('ArrowRight')
   assert.equal(await p.locator('#split').inputValue(),'49')
   if(width<=390){const r=await p.locator('.stage').boundingBox();await p.touchscreen.tap(r.x+r.width*.7,r.y+r.height*.5);assert(+await p.locator('#split').inputValue()>60)}
   const scores=[
    ['99.28%','99.29%','98.56%','98.60%','99.26%','99.30%'],
    ['99.11%','99.09%','98.51%','98.41%','99.12%','99.10%'],
    ['99.15%','99.19%','98.87%','98.77%','99.15%','99.20%']
   ]
   await p.waitForSelector('#benchmark td.active')
   for(let j=0;j<3;j++){
    await p.locator('#angle button').nth(j).click()
    await p.waitForSelector('#benchmark td.active')
    assert.deepEqual(await p.locator('#benchmark td').allTextContents(),scores[j])
   }
   await click('#bg button:first-child')
   assert.equal(await p.locator('#benchmark td.active').innerText(),'99.15%')
   await click('#pass button:last-child')
   await click('#display button:last-child')
   assert.match(await p.locator('#errorCount').innerText(),/1,107 extra pixels and 9 missed/)
   await click('#detail')
   assert.equal(await p.locator('#detail').innerText(),'Full frame')
   await click('#display button:nth-child(2)')
   await click('#detail')
   await click('#mode button:last-child')
   for(let j=0;j<12;j++){
    await p.locator('#shots button').nth(j).click()
    await p.waitForFunction(j=>document.querySelector('.note').textContent.includes('Shot '+(j%3+1)+'. Orange'),j)
   }
   await click('#size button:last-child')
   await p.locator('#shots button').nth(5).click()
   await p.waitForFunction(()=>document.querySelector('.note').textContent.includes('90.37%'))
   await click('#mode button:nth-child(2)')
   await p.waitForFunction(()=>document.querySelector('.labels span:last-child').textContent.includes('Matte'))
  }
  if(i===1){
   await seek(25)
   if(width===1440)await checkPixels(p,'video','site/media/pilot.mp4',25)
   await click('#gap')
   assert.equal(await p.locator('.labels span:last-child').innerText(),'NO SIGNAL')
   await p.selectOption('select','3');await seek(117)
   assert.match(await p.locator('.note').innerText(),/7 of 240/)
  }
  if(i===2){
   await seek(160)
   if(width===1440)await checkPixels(p,'video','dist/still-water/film.mp4',160)
   await click('#options button:last-child');assert.match(await p.locator('.note').innerText(),/1 of 2/)
   await click('#options button:first-child');assert.match(await p.locator('.note').innerText(),/1 extra/)
   for(let j=0;j<4;j++){
    await p.selectOption('select',String(j));await seek(160)
    await click('#prev');await seek(159)
   }
  }
  if(i===3||i===4){
   const before=await p.locator('.stage svg').innerHTML()
   await move('#yaw',141)
   assert.notEqual(await p.locator('.stage svg').innerHTML(),before)
   if(i===3){await click('#tilt button:last-child');assert.equal(await p.locator('polygon').count(),24)}
   if(i===4)assert.equal(await p.locator('.stage circle').count(),154)
   await click('#reset')
   assert.equal(await p.locator('.stage svg').innerHTML(),before)
  }
  if([1,2,4].includes(i)){
   const start=await p.locator('#frame').inputValue()
   await click('#play');await p.waitForFunction(a=>document.querySelector('#frame').value!==a,start);await click('#play')
   assert.equal(await p.locator('#play').innerText(),'Play')
  }
  if(i===5){
   await p.waitForFunction(()=>[...document.querySelectorAll('canvas')].every(c=>c.width>300))
   if(width===1440){
    await checkPixels(p,'canvas:first-child','dist/lab/first.mp4',33)
    await checkPixels(p,'canvas:nth-child(2)','dist/lab/second.mp4',47)
   }
   await click('#matched');assert.equal(await p.locator('output').innerText(),'0.0 ms')
   await click('#worst');assert.equal(await p.locator('output').innerText(),'104.2 ms')
  }
  if(width===1440||width===390){
   const issues=(await new AxeBuilder({page:p}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations
   for(const issue of issues)errors.push([width,i,issue.id,issue.nodes.slice(0,2).map(n=>n.target)])
  }
 }
 console.log(width,'six trials checked')
 await ctx.close()
 }
 assert.deepEqual(errors,[])
 console.log('PASS',url)
}finally{await b.close()}
