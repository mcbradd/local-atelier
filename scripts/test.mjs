import {chromium} from 'playwright'
import {AxeBuilder} from '@axe-core/playwright'
import assert from 'node:assert/strict'
import {mkdir} from 'node:fs/promises'
const url=process.argv[2]||'http://127.0.0.1:4175/salt-circuit/'
const dir=process.env.EVIDENCE||'.impeccable/review'
await mkdir(dir,{recursive:true})
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
const errors=[]
try{
 for(const [name,width,height] of [['desktop',1440,896],['mobile',390,844],['tablet',820,1100],['narrow',320,720]]){
  const context=await browser.newContext({viewport:{width,height},hasTouch:width<900,isMobile:width<900,reducedMotion:'reduce'})
  const p=await context.newPage()
  p.setDefaultTimeout(25000)
  p.on('pageerror',e=>errors.push(String(e)))
  p.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())})
  p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,240))})
  await p.goto(url,{waitUntil:'load',timeout:60000})
  await p.evaluate(()=>document.fonts.ready)
  await p.screenshot({path:dir+'/'+name+'.png'})
  // The photo fills the section. Only the title and play control need an inset.
  const heroInset=await p.locator('.hero').evaluate(section=>{
   const bounds=section.getBoundingClientRect()
   return Math.min(...['h1','.reel'].map(selector=>{
    const rect=section.querySelector(selector).getBoundingClientRect()
    return Math.min(rect.left-bounds.left,bounds.right-rect.right,
     rect.top-bounds.top,bounds.bottom-rect.bottom)
   }))
  })
  assert(heroInset>=12,name+' hero text inset was '+heroInset+'px')
  // Mobile layout can widen innerWidth to fit overflowing content.
  assert(await p.evaluate(target=>document.documentElement.scrollWidth<=target,width),name+' overflow')
  assert(await p.locator('.wave').evaluateAll(waves=>waves.length===4&&waves.every(wave=>
   wave.querySelector('em').getBoundingClientRect().width>0 && wave.scrollWidth<=wave.clientWidth+1
  )),name+' waveforms must remain visible inside each seek control')
  console.log(name,'first screen')
  if(width===1440||width===390){
   const click=async selector=>{await p.locator(selector).click()}
   async function alternate(){
    const initial=await p.locator('dialog video').getAttribute('src')
    await click('#alternate')
    await p.waitForFunction(old=>{
     const video=document.querySelector('dialog video')
     return video?.getAttribute('src')!==old && video?.currentTime>0
    },initial)
    await click('#alternate')
    await p.waitForFunction(old=>{
     const video=document.querySelector('dialog video')
     return video?.getAttribute('src')===old && video.currentTime>0
    },initial)
   }
   if(width===1440){
    await click('nav [data-piece="reel"]')
    await p.waitForFunction(()=>document.querySelector('dialog video')?.currentTime>0)
    await p.keyboard.press('Escape')
    await p.waitForFunction(()=>!document.querySelector('dialog video'))
   }
   await click('.reel')
   await p.waitForFunction(()=>document.querySelector('dialog video')?.currentTime>0.05)
   await alternate()
   await p.keyboard.press('Escape')
   await p.waitForFunction(()=>!document.querySelector('dialog video'))
   await p.locator('.stage').scrollIntoViewIfNeeded()
   await p.waitForFunction(()=>document.querySelector('#status').innerText.includes('Drag'))
   await p.locator('.stage').screenshot({path:dir+'/'+name+'-model.png'})
   const canvas=p.locator('#viewer canvas')
   const before=await canvas.screenshot()
   await canvas.press('ArrowLeft')
   assert(!before.equals(await canvas.screenshot()))
   await click('#wire')
   assert.equal(await p.locator('#wire').getAttribute('aria-pressed'),'true')
   await click('[data-model="survey"]')
   await p.waitForFunction(()=>document.querySelector('#status').innerText.includes('Drag'))
   await click('#reset')
   assert.equal(await p.locator('#wire').getAttribute('aria-pressed'),'false')
   await p.locator('.material').scrollIntoViewIfNeeded()
   await p.waitForFunction(()=>document.querySelector('#mat-poster').hidden)
   await p.locator('.material').screenshot({path:dir+'/'+name+'-surface.png'})
   await click('[data-mat="salt"]')
   await p.waitForFunction(()=>document.getElementById('mat-poster').src.includes('salt-rig'))
   await p.locator('#light').press('ArrowRight')
   assert.equal(await p.locator('#angle').innerText(),'36°')
   await click('[data-piece="salt-normal"]')
   await p.waitForFunction(()=>document.querySelector('dialog img')?.naturalWidth>0)
   await click('#close')
   await click('[data-piece="refit"]')
   await p.locator('.compare input').press('ArrowRight')
   assert.equal(await p.locator('.compare input').inputValue(),'51')
   await click('#close')
   await click('.track:first-child button')
   await p.waitForFunction(()=>document.querySelector('.track.active input')?.valueAsNumber>0)
   await click('.track:nth-child(2) button')
   await p.waitForSelector('.track:nth-child(2).active')
   assert.equal(await p.locator('.track.active').count(),1)
   await click('.track.active button')
   assert.equal(await p.locator('#studies a').count(),4)
   assert.equal(await p.locator('nav a').first().getAttribute('href'),'../#films')
   for(const locator of await p.locator('.strip button,.fx,.annotation button').all()){
    await locator.click()
    await p.waitForFunction(()=>document.querySelector('dialog img')?.naturalWidth>0||document.querySelector('dialog video')?.currentTime>0)
    if((await locator.getAttribute('data-piece')).startsWith('rush-'))await alternate()
    else assert(await p.locator('#alternate').isHidden())
    await click('#close')
   }
   await p.evaluate(async()=>{await Promise.all([...document.images].map(i=>{i.loading='eager';return i.decode()}));scrollTo(0,0)})
   await p.screenshot({path:dir+'/'+name+'-full.png',fullPage:true})
   const axe=await new AxeBuilder({page:p}).withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa']).analyze()
   console.log(name,'axe',JSON.stringify(axe.violations.map(v=>[v.id,v.nodes.map(n=>n.target)])))
   if(axe.violations.length)errors.push(name+' axe violations')
  }
  await context.close()
 }
 assert.deepEqual(errors,[])
 console.log('PASS',url)
}finally{await browser.close()}
