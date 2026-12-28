import {chromium} from 'playwright'
import {AxeBuilder} from '@axe-core/playwright'
import assert from 'node:assert/strict'
import {mkdir,readFile} from 'node:fs/promises'

const base=process.argv[2]||'http://127.0.0.1:4175/'
const dir=process.env.EVIDENCE||'.local/front'
await mkdir(dir,{recursive:true})
const browser=await chromium.launch({channel:'chrome'})
const errors=[]
const films=['forest-delivery','last-orders','contour','still-water']
try{
 for(const [name,width,height] of [['desktop',1440,896],['mobile',390,844],['tablet',820,1100],['narrow',320,720]]){
  const ctx=await browser.newContext({viewport:{width,height},reducedMotion:'reduce',isMobile:width<900,hasTouch:width<900,permissions:['clipboard-read','clipboard-write']})
  const p=await ctx.newPage()
  p.setDefaultTimeout(20000)
  p.on('pageerror',e=>errors.push(String(e)))
  p.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())})
  const fits=async(section)=>assert(await p.evaluate(w=>document.documentElement.scrollWidth<=w,width),name+' overflow '+section)
  for(const film of ['home',...films]){
   await p.goto(base+(film==='home'?'':film+'/'),{waitUntil:'load',timeout:60000})
   await p.evaluate(async()=>{
    await document.fonts.ready
    await Promise.all([...document.images].filter(i=>i.offsetWidth).map(i=>{i.loading='eager';return i.decode()}))
   })
   const file=dir+'/'+film+'-'+name
   await p.screenshot({path:file+'.png'})
   await p.screenshot({path:file+'-full.png',fullPage:true})
   await fits(film)
   assert.equal(await p.locator('h1').count(),1)
   if(name==='desktop'||name==='mobile'){
    const axe=await new AxeBuilder({page:p}).withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa']).analyze()
    for(const v of axe.violations)errors.push([name,film,v.id,v.nodes.map(n=>n.target)])
    await p.locator('.cover').click()
    await p.waitForFunction(()=>document.querySelector('.cinema video').currentTime>.12)
    const duration=await p.locator('.cinema video').evaluate(v=>{v.pause();return v.duration})
    assert(Math.abs(duration-15)<.05)
   }
   if(film==='home'){
    assert.deepEqual(await p.locator('.entry').evaluateAll(list=>list.map(a=>a.getAttribute('href'))),[...films,'salt-circuit'].map(f=>f+'/'))
    for(const button of await p.locator('.chooser button').all()){
     await button.click()
     const active=p.locator('.recipe:visible')
     assert.equal(await active.count(),1)
     if(await active.locator('details').count())await active.locator('summary').click()
     await active.locator('img').evaluate(i=>i.decode())
     await fits('recipe '+await button.innerText())
     if(name==='desktop'){
      await active.locator('.copy').first().click()
      assert.equal(await p.evaluate(()=>navigator.clipboard.readText()),await active.locator('code').first().textContent())
     }
    }
    for(const summary of await p.locator('#setup details:nth-of-type(n+2) summary').all())await summary.click()
    await fits('setup')
    await p.locator('.entry').last().click()
    await p.waitForURL(base+'salt-circuit/')
    await p.locator('nav a').first().click()
    await p.waitForURL(base+'#films')
   }else{
    for(const button of await p.locator('.timeline button').all()){
     await button.click()
     const take=p.locator('.take:visible')
     assert.equal(await take.count(),1)
     await take.locator('details').last().locator('summary').click()
     await fits(film+' panel')
     if(name==='desktop'){
      await take.locator('video').evaluate(v=>v.play())
      await p.waitForFunction(()=>document.querySelector('.take:not([hidden]) video').currentTime>.06)
     }
    }
    await p.locator('[data-image="03.webp"]').click()
    assert.equal(await p.locator('.after').getAttribute('src'),'03.webp')
    await p.locator('.wipe input').press('ArrowRight')
    assert.equal(await p.locator('.wipe input').inputValue(),'51')
    if(name==='desktop'||name==='mobile'){
     for(const audio of await p.locator('audio').all()){
      await audio.evaluate(a=>a.play())
      await p.waitForFunction(()=>[...document.querySelectorAll('audio')].some(a=>!a.paused&&a.currentTime>.08))
      assert.equal(await p.evaluate(()=>[...document.querySelectorAll('audio,video')].filter(m=>!m.paused).length),1)
     }
    }
    if(name==='desktop'){
     const promise=p.waitForEvent('download')
     await p.locator('#kit .action').click()
     const download=await promise
     assert.deepEqual(await readFile(await download.path()),await readFile('dist/'+film+'/'+film+'.zip'))
    }
    assert.equal(await p.locator('.next').getAttribute('href'),'../'+([...films,'salt-circuit'][films.indexOf(film)+1])+'/')
   }
   console.log(name,film,'checked')
  }
  await ctx.close()
 }
 assert.deepEqual(errors,[])
 console.log('PASS',base)
}finally{await browser.close()}
