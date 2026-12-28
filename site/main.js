import peaks from './js/waves.js'
const $=id=>document.getElementById(id)
const base='https://github.com/mcbradd/local-atelier/blob/main/'
const pieces={
 reel:['Salt Circuit','A cut of local Wan motion, a Blender turntable and a simulated impact. Original instrumental score with wind, mechanical clicks and a passing engine.','scripts/reel.py'],
 'rush-navigator':['The navigator','Watch the sun move across the visor as the pilot turns. The closer portrait in the reel uses a different helmet and a tighter crop.','rush-navigator'],
 'rush-rover':['Dust trail','Tire tracks and a plume of sand reveal the speed of the truck. Compare the lower camera in the second take.','rush-rover'],
 'rush-scout':['Field scout','A motion test for a many-legged scout. The alternate design in the turntable is a textured mesh rendered in Blender.','rush-scout'],
 'rush-station':['The sprint','A sprint across the dunes tests foot contact and stride timing. The relay station shot takes a much wider view of the desert.','rush-station'],
 pursuit:['Rear pursuit','A chase camera follows the truck into the sunset. This shot used the verified Wan 2.2 checkpoints.','pursuit'],
 pilot:['Visor study','The visor holds a reflection while the pilot blinks. A single generated portrait guides 81 frames of Wan 2.2 video.','pilot-motion'],
 rover:['Low tracking shot','The tracking camera holds the cab in place. Look at the rotating wheels and the cloud coming off the rear tire.','rover-motion'],
 orbit:['Survey unit','A camera orbit in Blender Cycles. The geometry, texture and silhouette come from the Pixal3D reconstruction.','scripts/studio.py'],
 salt:['Relay station','A small figure sets the scale of the station. Water and dust move while the towers hold their painted edges.','salt-motion'],
 discharge:['Ground strike','A three-second impact study. A 3D simulation drives the sparks and their reflections. The blue ring intersects the ground plane.','scripts/discharge.py'],
 refit:['Survey unit · paint test','Drag the divider to compare the original orange shell with the turquoise Qwen edit. Look for small changes in the wear, edge of the claw and lens.','edit','compare'],
 cutout:['Survey unit · cutout','BiRefNet separates the claws and feet from the white floor and removes the cast shadow.','cutout','image'],
 crab:['Survey unit · concept','The original Z-Image Turbo frame. The white sweep makes the silhouette easy to separate before reconstruction.','crab8197','image'],
 canopy:['Forest delivery','A stop-motion look from a knitted sweater, speckled clay and shallow focus. The strawberry acts as a scale cue.','canopy','image'],
 quay:['Last orders','An isometric environment study. Warm shop lights separate the small building from its slab of blue water.','quay','image'],
 crystal:['Contour','A jewelry lighting study. Reflections describe the carving while the stone stays almost black.','crystal','image'],
 shrine:['Still water','A graphic print study with a single red accent. The direction of the cuts separates water, trees and feathers.','shrine','image']
}
const icon=name=>'<svg aria-hidden="true"><use href="#'+name+'"/></svg>'
for(const [key,slug] of Object.entries({canopy:'forest-delivery',quay:'last-orders',crystal:'contour',shrine:'still-water'})){
 $('studies').insertAdjacentHTML('beforeend','<a href="../'+slug+'/"><span><img fetchpriority="low" src="media/'+key+'-sm.webp" alt=""></span>'+pieces[key][0]+icon('arrow')+'</a>')
}
const alternates=new Map()
for(const [a,b] of [['reel','pursuit'],['rush-navigator','pilot'],['rush-rover','rover'],['rush-scout','orbit'],['rush-station','salt']]){
 alternates.set(a,b)
 alternates.set(b,a)
}
const screen=$('screen')
function show(key){
 const [title,note,url,type]=pieces[key]
 $('piece-title').textContent=title
 $('notes').textContent=note
 $('recipe').href=base+(url.endsWith('.py')?url:'workflows/'+url+'.json')
 const media=document.createElement(type==='compare'?'div':type==='image'?'img':'video')
 if(type==='compare'){
   media.className='compare'
   media.innerHTML='<img src="media/crab.webp" alt="Orange original"><img class="after" src="media/refit.webp" alt="Turquoise repaint"><div aria-hidden="true"></div><input type="range" aria-label="Compare original and turquoise repaint" min="0" max="100" value="50">'
   media.querySelector('input').oninput=e=>media.style.setProperty('--cut',e.target.value+'%')
 }else if(type==='image'){
   media.alt=title
   if(key==='cutout')media.style.background='repeating-conic-gradient(#314041 0% 25%, #253536 0% 50%) 50% / 36px 36px'
   media.src='media/'+key+'.webp'
 }else{
   media.controls=true
   media.playsInline=true
   media.loop=key!=='reel'
   media.src='media/'+key+'.mp4'
 }
 const next=alternates.get(key)
 $('alternate').hidden=!next
 if(next){
  $('alternate').dataset.piece=next
  $('alternate').textContent='Play '+pieces[next][0]
 }else delete $('alternate').dataset.piece
 $('player').querySelector('video')?.pause()
 $('player').replaceChildren(media)
 playing?.pause()
 if(!screen.open)screen.showModal()
 if(media.play)media.play().catch(()=>{})
}
document.addEventListener('click',e=>{
 const key=e.target.closest('[data-piece]')?.dataset.piece
 if(key)show(key)
})
$('close').onclick=()=>screen.close()
screen.onclick=e=>{if(e.target===screen)screen.close()}
screen.addEventListener('close',()=>{$('player').querySelector('video')?.pause();$('player').replaceChildren()})
function mark(group,target){
 for(const button of $(group).querySelectorAll('button'))button.setAttribute('aria-pressed',button===target)
}
let model,modelName='pixal',generation=0
async function loadModel(){
 const token=++generation
 $('status').textContent=' · Loading mesh…'
 $('launch').disabled=true
 try{
   const lib=await import('./js/view.js')
   model??=lib.model()
   await model.load(modelName)
   if(token!==generation)return
   $('launch').hidden=$('fallback').hidden=true
   $('viewer').hidden=false
   $('status').textContent=' · Drag to orbit'
   $('wire').disabled=$('reset').disabled=false
 }catch{
   if(token!==generation)return
   $('status').textContent=' · 3D unavailable. Try the GLB download.'
   $('fallback').hidden=false
   $('viewer').hidden=true
   $('launch').hidden=false
   $('launch').textContent='Retry 3D'
   $('wire').disabled=$('reset').disabled=true
 }finally{if(token===generation)$('launch').disabled=false}
}
$('launch').onclick=loadModel
for(const b of document.querySelectorAll('[data-model]'))b.onclick=()=>{
 modelName=b.dataset.model
 mark('models',b)
 $('fallback').src='media/'+modelName+'.webp'
 $('glb').href='media/'+modelName+'.glb'
 $('count').textContent=(modelName==='pixal'?'41,998':'55,000')+' triangles'
 loadModel()
}
$('wire').onclick=()=>{
 const on=$('wire').getAttribute('aria-pressed')!=='true'
 $('wire').setAttribute('aria-pressed',on)
 model.wire(on)
}
$('reset').onclick=()=>{
 model.reset()
 model.wire(false)
 $('wire').setAttribute('aria-pressed',false)
}
if(!navigator.connection?.saveData)new IntersectionObserver(([entry],observer)=>{
 if(entry.isIntersecting){observer.disconnect();loadModel()}
},{rootMargin:'260px'}).observe($('model-space'))
let sphere,coating='enamel',started=false
const descriptions={enamel:$('mat-copy').textContent,salt:'A warped cell pattern breaks the dry lakebed into plates. Chalky deposits catch light along their raised edges, with darker clay in the deepest cracks.'}
function maps(){
 $('maps').replaceChildren()
 for(const [name,label] of Object.entries({color:'Color',normal:'Normal',orm:'ORM',height:'Height'})){
  const key=coating+'-'+name
  const title=label==='ORM'?'Occlusion, roughness, metallic':label
  pieces[key]=[title,coating==='enamel'?'Worn enamel · 1K preview of a periodic 2K material.':'Mineral crust · 1K preview of a periodic 2K material.','scripts/material.py','image']
  $('maps').insertAdjacentHTML('beforeend','<button data-piece="'+key+'"><img fetchpriority="low" src="media/'+key+'.webp" alt="">'+label+'</button>')
 }
}
async function material(){
 if(!$('maps').childElementCount)maps()
 started=true
 const key=coating
 $('mat-poster').src='media/'+key+'-rig.webp'
 $('mat-poster').alt=key+' finish on a sphere'
 $('mat-copy').textContent=descriptions[key]
 try{
   const lib=await import('./js/view.js')
   sphere??=lib.material()
   await sphere.load(key)
   if(key!==coating)return
   sphere.light(Number($('light').value))
   $('mat-poster').hidden=true
   $('material').hidden=false
   $('light').disabled=false
   $('angle').textContent=$('light').value+'°'
 }catch{
   $('material').hidden=true
   $('mat-poster').hidden=false
   $('light').disabled=true
   $('angle').textContent='Static preview'
 }
}
for(const b of document.querySelectorAll('[data-mat]'))b.onclick=()=>{
 coating=b.dataset.mat
 mark('coatings',b)
 maps()
 material()
}
$('light').oninput=e=>{
 if(!started)material()
 $('angle').textContent=e.target.value+'°'
 sphere?.light(Number(e.target.value))
}
new IntersectionObserver(([e],o)=>{if(e.isIntersecting){o.disconnect();material()}},{rootMargin:'120px'}).observe($('material'))
let playing
function clock(t){return Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0')}
for(const [id,label] of Object.entries({score:'Score',ignition:'Engine',servo:'Pincers',wind:'Salt wind'})){
 const row=document.createElement('div')
 row.className='track'
 row.innerHTML='<button aria-label="Play '+label+'">'+icon('play')+'</button><b>'+label+'</b><div class="wave">'+peaks[id].map(h=>'<em style="height:'+h+'%"></em>').join('')+'<input aria-label="Seek '+label+'" type="range" min="0" max="1000" value="0"></div><small></small>'
 const button=row.querySelector('button'),seek=row.querySelector('input'),time=row.querySelector('small'),bars=row.querySelectorAll('em')
 const audio=new Audio()
 audio.preload='none'
 new IntersectionObserver(([entry],observer)=>{
  if(!entry.isIntersecting)return
  observer.disconnect()
  if(audio.readyState===0 && audio.paused)audio.preload='metadata'
 },{rootMargin:'250px'}).observe(row)
 audio.src='media/'+id+'.mp3'
 audio.onloadedmetadata=()=>{time.textContent=clock(Math.round(audio.duration))}
 button.onclick=()=>{if(audio.paused){playing?.pause();playing=audio;audio.play().catch(()=>{time.textContent='Retry'})}else audio.pause()}
 function state(){
  row.classList.toggle('active',!audio.paused)
  button.setAttribute('aria-label',(audio.paused?'Play ':'Pause ')+label)
  button.innerHTML=icon(audio.paused?'play':'pause')
 }
 audio.onplay=audio.onpause=state
 audio.onended=()=>{audio.currentTime=0;state()}
 audio.ontimeupdate=()=>{
  if(!Number.isFinite(audio.duration))return
  const progress=audio.currentTime/audio.duration
  seek.value=progress*1000
  seek.setAttribute('aria-valuetext',clock(audio.currentTime)+' of '+clock(audio.duration))
  time.textContent=audio.currentTime?clock(audio.currentTime):clock(Math.round(audio.duration))
  bars.forEach((bar,i)=>bar.classList.toggle('lit',i<progress*bars.length))
 }
 seek.oninput=()=>{if(Number.isFinite(audio.duration))audio.currentTime=audio.duration*seek.value/1000}
 $('tracks').append(row)
}
