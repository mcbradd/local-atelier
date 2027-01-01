const $=s=>document.querySelector(s)
const main=$('main')
const names=['Forest Delivery','Last Orders','Contour','Still Water']
const films=['forest-delivery','last-orders','contour','still-water']
const pages=['cutout','face','cuts','texture','rig','playback']
const titles=['Cutouts','Face tracking','Scene cuts','Texturing','Rig export','Playback']
const icons=['M4 4h6v16H4zM14 4h6v3m0 3v4m0 3v3h-6','M3 9V4h5m8 0h5v5M3 15v5h5m8 0h5v-5M9 9v1m6-1v1m-6 4q3 4 6 0','M3 5h7v14H3zM14 5h7v14h-7zM6 8h1m10 8h1','M12 2 2 7v10l10 5 10-5V7L12 2Zm0 20V12L2 7m10 5 10-5','M12 7a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5ZM3 9l9 2 9-2M12 7v8l-5 7m5-7 5 7','M4 4v16M9 4l12 8-12 8z']
const svg=(d,w=22)=>'<svg aria-hidden="true" width="'+w+'" height="'+w+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linejoin="round" stroke-linecap="round"><path d="'+d+'"/></svg>'
const nav=$('nav')
nav.innerHTML=pages.map((p,i)=>`<a href="#${p}">${svg(icons[i])}${titles[i]}</a>`).join('')
const json=name=>fetch(name+'.json').then(r=>{if(!r.ok)throw Error(name);return r.json()})
let data,pilot,rig,box4,box6,timing,idx=0
const repo='https://github.com/FurkanGozukara/'
const items=[
 ['Cutout Studio','Drag the divider across the frog’s toes, then switch to the rainy shot. BiRefNet keeps a piece of the fern with the courier.','0.74 s','1024 · 12 images','1.39 s','1536 · 12 images','Where it works','At 1024 the courier keeps the strawberry stem and the model peaks at 1.63 GiB. Select Difference, then Atelier to compare the two tools.','Where it slips','The 1536 pass took nearly twice as long and peaked at 3.08 GiB. See how the background changes accuracy in the <a href="#benchmark">robot test ↓</a>.','BiRefNet','10ff26378046978699497bafed06bfc2214b6ec1'],
 ['Face tracking','Watch the pilot’s eyelids, then try the woodcut. A tracker can report a face even when there’s no person in the shot.','75 / 81','Pilot frames tracked','7 / 240','Woodcut detections','A useful cue','Both blink channels peak at frame 25 in the side view. Use that signal to find the moment for an animator to inspect.','A false positive','The crane landscape triggers seven detections, including frame 117. Verify the signal against the frame before using it to drive a face rig.','BiRefNet','10ff26378046978699497bafed06bfc2214b6ec1'],
 ['Scene cuts','Each film has two known edits. Change the threshold and see which cuts Video Captioner Pro finds, misses or adds.','8 / 8','Edits at threshold 27','0','Extra cuts at 27','Reliable on hard cuts','At T 27, the default threshold, the content detector landed on frames 80 and 160 in all four films. It can save time indexing finished shots.','Sensitive to fades','At 18 it calls two fade-outs edits. At 38 it misses the second cut in Still Water. This measures scene splitting only. Caption quality remains untested.','SECourses_Video_Captioner_Pro','1c590e099ea325219ecaa511603ec8158e1efd02'],
 ['Texture coverage','Four horizontal cameras leave two surfaces unseen. Turn the box and compare the same TRELLIS 2 projection with two extra views.','8 / 12','Centers with 4 views','12 / 12','Centers with 6 views','More views help','The overhead and underside inputs filled all four gray samples. Each triangle here uses the color measured at its center after GLB export.','Protect the mesh','Default projection grew the width from 0.800 to 0.854 and flipped the vertical UV axis. Transferring a vertically flipped color map back to the original mesh preserved all 12 center colors in a separate revision test.','Trellis_2_3D_Generator','ed01d05c10a037136b06c8a8e35c49a3394254e0'],
 ['Rig export','Compare the source joints with the centers of the skinned markers after exporting to GLB and reopening in Blender 5.2.','77','Joints per frame','13','Frames compared','Positions held','The largest coordinate difference was under 0.000001 scene units across 1,001 comparisons. Orbit the measurement plot and scrub to inspect the overlap.','What this leaves open','This procedural test gives each joint one rigid marker. It checks animation transfer. It cannot establish capture accuracy, soft skin deformation or hand contact.','BiRefNet','10ff26378046978699497bafed06bfc2214b6ec1'],
 ['Playback sync','Two players can show nearly identical clocks while presenting different frames. Inspect the recorded timing gap between two encodes.','0.1 ms','Clock gap at pause','104.2 ms','Largest sampled gap','Good for a quick look','Video Comparison Slider started and paused both files together. The paused clocks read 4.0762 and 4.0761 seconds.','Check the frames','The progress control measured zero pixels high in this Chrome run. For exact comparisons use decoded frames at matching timestamps. The differences here include frame cadence and browser scheduling.','Video_Comparison_Slider','e838f00ab135d40f17cab4c8691a98df35ea8730']
]
function bind(sel,fn){document.querySelectorAll(sel).forEach((b,i)=>b.onclick=()=>fn(i,b))}
function group(id,list,on,fn){
 const el=$('#'+id)
 el.innerHTML=list.map((s,i)=>`<button aria-pressed="${i===on}">${s}</button>`).join('')
 bind('#'+id+' button',i=>{[...el.children].forEach((b,j)=>b.setAttribute('aria-pressed',i===j));fn(i)})
}
function panel(markup){$('figure').innerHTML=markup}
const labels=(a,b)=>`<div class="labels"><span>${a}</span><span>${b}</span></div>`
const slider=(id,label,max,v)=>`<input type="range" id="${id}" aria-label="${label}" min="0" max="${max}" value="${v}">`
const split=labels('Source','Cutout')+'<div class="handle"><b>'+svg('M8 7l-5 5 5 5m8-10 5 5-5 5',24)+'</b></div>'+slider('split','Reveal source image',100,48)
function wipe(){
 const bar=$('#split'),move=()=>{bar.parentElement.style.setProperty('--x',bar.value+'%');bar.setAttribute('aria-valuetext',bar.value+'% left image');$('.labels span').style.visibility=+bar.value<22?'hidden':'visible';$('.labels span:last-child').style.visibility=+bar.value>78?'hidden':'visible'}
 bar.oninput=move;move()
}
const desc=[
 'The legs and the strawberry stem stay distinct from the moss. Look under the back foot for a small piece of ground.',
 'The fern stays attached to the pack in both passes. A clean character layer would need a separate holdout.',
 'The frog, the two berries and the snail travel together. A single matte cannot separate the exchange.',
 'The building and water read as one complete miniature. Inspect the pale ripples at the far corner.',
 'Fine rain extends outside the roof silhouette. Those streaks will move with the cutout.',
 'Switch resolutions. The plate survives at 1024. At 1536 it disappears and the plant returns.',
 'The ring separates from dark stone. Inspect the setting where black metal meets black rock.',
 'The ring survives while the hand disappears. This works for a product insert and fails as a hand matte.',
 'The lower edge of the photo and the fine flowers break apart. Compare the two edge treatments.',
 'The output keeps almost the entire print. It does not isolate the bird.',
 'Ink and paper form a single subject. Inspect the space under the wings in the matte.',
 'Even with the bird far away, the rectangular paper edge dominates the result.'
]
function cutout(){
 const path=i=>'../'+films[Math.floor(i/3)]+'/0'+(1+i%3)+'.webp'
 panel(`<div class="stage"><canvas></canvas><canvas></canvas>${split}</div>
 <div class="row"><div class="seg" id="mode"></div><div class="seg" id="size"></div></div>
 <div id="shots" class="rail" aria-label="Test images"></div><p class="note" aria-live="polite"></p>`)
 let current=0,res=1024,mode=0,rev=0
 const [left,right]=document.querySelectorAll('canvas')
 const read=async src=>{const im=new Image();im.src=src;await im.decode();return im}
 async function paint(){
  const i=current,ver=++rev,key=films[Math.floor(i/3)]+(i%3+1)
  const [im,m1,m2,m3]=await Promise.all([read(path(i)),read(key+'-1024.png'),read(key+'-1536.png'),read(key+'-Atelier.png')])
  if(ver!==rev||!left.isConnected)return
  const w=im.width,h=im.height
  $('.stage').style.aspectRatio=w+'/'+h
  for(const c of [left,right]){c.width=w;c.height=h}
  left.getContext('2d').drawImage(im,0,0)
  const cx=right.getContext('2d',{willReadFrequently:true})
  function pixels(m){cx.drawImage(m,0,0);return cx.getImageData(0,0,w,h)}
  const a=pixels(m1).data,other=res===1536?1536:"Atelier",b=pixels(res===1536?m2:m3).data,img=pixels(im),v=img.data
  let changed=0,union=0
  for(let k=0;k<v.length;k+=4){
   const alpha=(res===1024?a:b)[k]/255
   if(a[k]>127||b[k]>127)union++
   if((a[k]>127)!==(b[k]>127))changed++
   for(let j=0;j<3;j++)v[k+j]=mode===1?alpha*255:mode===2?(a[k]>127&&b[k]<=127?[251,88,38][j]:a[k]<=127&&b[k]>127?[68,203,237][j]:v[k+j]*.23):v[k+j]*alpha+[188,215,203][j]*(1-alpha)
  }
  cx.putImageData(img,0,0)
  $('.labels span:last-child').textContent=mode===2?'Difference':(mode?'Matte ':'Cutout ')+res
  $('.note').innerHTML='<b>'+names[Math.floor(i/3)]+' · Shot '+(i%3+1)+'.</b> '+(mode===2?'Orange marks pixels kept only at 1024. Blue marks pixels kept only by '+other+'. At a 50% cutoff, their foreground overlap (IoU) is '+(100*(1-changed/union)).toFixed(2)+'%.':desc[i])
  $('.stage').setAttribute('aria-label',desc[i])
 }
 group('mode',['Cutout','Matte','Difference'],0,i=>{mode=i;if(mode===2&&res===1024)$('#size button:nth-child(2)').click();$('#size button').hidden=mode===2;paint()})
 group('size',['1024','1536','Atelier'],0,i=>{res=[1024,1536,'Atelier'][i];paint()})
 group('shots',desc.map((d,i)=>`<img alt="${names[Math.floor(i/3)]}, shot ${i%3+1}" src="${path(i)}">`),0,i=>{current=i;paint()})
 wipe();paint();benchmark()
}
function graph(n,at,marks){
 const x=i=>5+990*i/(n-1)
 const v=marks.map(([i,y,color,width=4,base=68])=>`<path stroke="${color}" stroke-width="${width}" d="M${x(i)} ${base}V${y}"/>`).join('')
 $('.track').innerHTML=v+`<path stroke="#152326" stroke-width="3" d="M${x(at)} 0V76"/><circle fill="#152326" cx="${x(at)}" cy="6" r="6"/>`
}
const chart='<svg aria-hidden="true" class="track" viewBox="0 0 1000 76" preserveAspectRatio="none"></svg>'
const seek=(n,v)=>`<div class="control"><button id="prev" aria-label="Previous frame">−1</button>${slider('frame','Frame number',n-1,v)}<button id="next" aria-label="Next frame">+1</button><output for="frame"></output></div>`
let halt=()=>{}
function animateFrames(fps){
 const el=$('#frame'),button=document.createElement('button')
 button.id='play';button.textContent='Play'
 el.parentNode.prepend(button)
 let tick
 halt=()=>{clearInterval(tick);tick=null;button.textContent='Play'}
 button.onclick=()=>{
  if(tick){halt();return}
  button.textContent='Pause'
  if(+el.value===+el.max)el.value=0
  tick=setInterval(()=>{
   el.value=(+el.value+1)%(+el.max+1)
   el.oninput()
  },1000/fps)
 }
 for(const event of ['pointerdown','keydown'])$('figure').addEventListener(event,e=>{if(e.target!==button)halt()})
}
function controls(draw){
 const el=$('#frame')
 function go(x){el.value=x;draw(+el.value)}
 $('#prev').onclick=()=>go(+el.value-1)
 $('#next').onclick=()=>go(+el.value+1)
 el.oninput=()=>draw(+el.value)
 if($('.track'))$('.track').onclick=e=>go(Math.round((e.offsetX/e.currentTarget.clientWidth)*el.max))
 go(el.value)
}
let dispose=()=>{}
async function loadClip(v,url,ready){
 const id=Symbol()
 v.key=id
 const response=await fetch(url)
 if(!response.ok)throw Error(url)
 const blob=await response.blob()
 if(v.key!==id)return
 if(v.src)URL.revokeObjectURL(v.src)
 v.onloadedmetadata=ready
 v.src=URL.createObjectURL(blob)
}
function unload(v){v.key=null;v.pause();URL.revokeObjectURL(v.src);v.removeAttribute('src');v.load()}
function film(face){
 let selected=face?-1:3,threshold=27
 panel(`<div class="stage" style="aspect-ratio:16/9"><video muted playsinline preload="auto" aria-label="Selected film frame"></video>${labels('','')}</div>
 <div class="row"><select aria-label="Film">${(face?'<option value="-1">Salt Circuit · Pilot</option>':'')+names.map((s,i)=>`<option value="${i}">${s}</option>`).join('')}</select><div id="options" class="seg"></div></div>
 ${chart}${seek(240,0)}<p class="note" aria-live="polite"></p>`)
 const video=$('video'),select=$('select'),bar=$('#frame')
 select.value=selected
 function draw(i){
  const title=selected<0?'Pilot':names[selected],r=data[films[selected]],n=selected<0?81:240
  if(video.readyState>=1)video.currentTime=(i+.25)/16
  $('output').textContent='F '+String(i).padStart(3,'0')
  $('.labels span').textContent=title
  const tag=$('.labels span:last-child'),note=$('.note')
  if(face){
   const vals=selected<0?pilot.eyeBlinkLeft.map((a,k)=>a===null?null:(a+pilot.eyeBlinkRight[k])/2):Array.from({length:n},(_,k)=>r.face.includes(k)?1:null)
   const hits=vals.filter(x=>x!==null).length
   tag.textContent=vals[i]===null?'No signal':'Signal returned'
   graph(n,i,vals.map((v,k)=>[k,v===null?62:Math.max(6,57-v*(selected<0?115:46)),v===null?'#899390':'#007367',selected<0?9:3]))
   note.innerHTML=`<b>${hits} of ${n} frames returned data.</b> `+(selected<0?'Teal bars show the mean of both blink channels. Gray ticks mark gaps. At this frame the mean is '+(vals[i]===null?'unavailable':vals[i].toFixed(3))+'.':'Teal marks frames with a signal. Gray marks gaps. Look for a face in the frame before using any coefficient.')
  }else{
   const found=r[threshold],truth=[80,160],hits=found.filter(k=>truth.includes(k)).length
   tag.textContent=truth.includes(i)?found.includes(i)?'Matched cut':'Missed cut':found.includes(i)?'Extra cut':'Between edits'
   graph(n,i,[...truth.map(k=>[k,5,'#007367',8,33]),...found.map(k=>[k,42,'#e04419',8,71])])
   note.innerHTML=`<b>${hits} of 2 cuts found · ${found.length-hits} extra.</b> Teal marks the known edits at 80 and 160. Orange marks detections at ${found.join(', ')}. Click the strip or step through the edit.`
  }
 }
 function load(){
  const i=selected<0?25:face?(data[films[selected]].face[0]??0):160
  bar.max=selected<0?80:239;bar.value=i
  const ready=()=>{if(!video.isConnected)return;video.parentElement.style.aspectRatio=video.videoWidth+'/'+video.videoHeight;draw(+bar.value)}
  loadClip(video,selected<0?'../salt-circuit/media/pilot.mp4':'../'+films[selected]+'/film.mp4',ready)
  draw(i)
 }
 select.onchange=()=>{halt();selected=+select.value;load()}
 if(face){
  $('#options').innerHTML='<button id="hit">Next signal</button><button id="gap">Next gap</button>'
  bind('#options button',j=>{for(let t=1;t<=+bar.max;t++){
   const k=(+bar.value+t)%(+bar.max+1)
   if((selected<0?pilot.eyeBlinkLeft[k]!==null:data[films[selected]].face.includes(k))===!j){bar.value=k;draw(k);break}
  }})
 }else group('options',['18','27','38'].map(v=>'T '+v),1,j=>{threshold=[18,27,38][j];draw(+bar.value)})
 dispose=()=>unload(video);controls(draw);load();animateFrames(16)
}
function model(isRig){
 const mark=isRig?['Source joints','Blender markers']:['4 views','6 views']
 panel(`<div class="stage"><svg viewBox="0 0 840 560" role="img" aria-label="${mark.join(' compared with ')}"></svg>${labels(...mark)}</div>
 <div class="control"><label for="yaw">Orbit</label>${slider('yaw','Orbit in degrees',360,32)}<button id="reset">Reset camera</button></div>
 ${isRig?seek(13,8):'<div class="seg" id="tilt"></div>'}<p class="note"></p>`)
 let frame=8,pitch=isRig?6:25
 const canvas=$('.stage svg')
 function draw(){
  const angle=+$('#yaw').value*Math.PI/180,p=pitch*Math.PI/180,C=Math.cos,S=Math.sin
  function project([x,y,z]){
   const u=x*C(angle)+z*S(angle),v=z*C(angle)-x*S(angle)
   return [u,y*C(p)-v*S(p),v*C(p)+y*S(p)]
  }
  let art='<path stroke="#b5c0b9" d="M420 0V560"/>'
  for(let j=0;j<2;j++){
   const mid=210+j*420
   if(isRig){
    const pts=(j?rig.result:rig.source)[frame].map(([x,y,z])=>project([x-.08,y-.95,z-.2])).map(([x,y,z])=>[mid+185*x,296-185*y,z])
    const color=j?'#b73413':'#15695a'
    pts.forEach(([x,y],k)=>{if(k){const [u,v]=pts[rig.parent[k]];art+=`<path stroke="#243a3a" stroke-width="4" stroke-linecap="round" d="M${x} ${y}L${u} ${v}"/>`}})
    pts.forEach(([x,y])=>art+=`<circle cx="${x}" cy="${y}" r="4.2" fill="${color}" stroke="white"/>`)
   }else{
    const obj=j?box6:box4,pts=obj.v.map(project)
    const tris=obj.f.map((face,k)=>({p:face.map(i=>pts[i]),color:obj.c[k]}))
    const z=t=>t.p.reduce((a,b)=>a+b[2],0)
    tris.sort((a,b)=>z(a)-z(b)).forEach(t=>art+=`<polygon points="${t.p.map(([x,y])=>[mid+350*x,294-350*y].join(',')).join(' ')}" fill="rgb(${t.color.join(',')})" stroke="#152326" stroke-width="1.2"/>`)
   }
  }
  canvas.innerHTML=art
  if(isRig)$('output').textContent='Frame '+frame
  $('.note').innerHTML=isRig?'<b>Paired positions.</b> The teal skeleton uses the original animation. The orange skeleton connects marker centers measured in Blender. Both use the same camera.':'<b>Gray means uncovered.</b> Each flat triangle shows one measured sample. Use the underside view to check the second blind spot. This test starts with an existing box and does not measure shape generation.'
 }
 $('#yaw').oninput=draw
 $('#reset').onclick=()=>{$('#yaw').value=32;pitch=isRig?6:25;if(!isRig)$('#tilt button').click();draw()}
 if(isRig){controls(i=>{frame=i;draw()});animateFrames(24)}
 else group('tilt',['Above','Side','Underside'],0,i=>{pitch=[25,0,-32][i];draw()})
 draw()
}
function playback(){
 const samples=timing.samples,peak=samples.findIndex(s=>s[1]===104.2)
 panel(`<div class="stage" style="aspect-ratio:3/2"><canvas></canvas><canvas></canvas>${split}</div>
 ${chart}${seek(samples.length,peak)}<div class="row"><button id="worst">Largest gap</button><button id="matched">Matched time</button></div><p class="note"></p>`)
 wipe()
 const vids=[0,1].map(()=>{const v=document.createElement('video');v.muted=true;v.playsInline=true;return v})
 const canvases=[...document.querySelectorAll('canvas')]
 dispose=()=>vids.forEach(unload)
 vids.forEach((v,i)=>{v.onseeked=()=>{const c=canvases[i];c.width=v.videoWidth;c.height=v.videoHeight;c.getContext('2d').drawImage(v,0,0)}})
 function draw(k){
  const [ms,gap]=samples[k],times=[ms,ms-gap]
  const sourceFrames=[Math.round(ms*16/1000),Math.round(times[1]*24/1000)]
  vids.forEach((v,i)=>{if(v.readyState>=1)v.currentTime=(sourceFrames[i]+.25)/(i?24:16)})
  document.querySelectorAll('.labels span').forEach((el,i)=>el.textContent=(i?'24':'16')+' fps · '+times[i].toFixed(1)+' ms')
  $('output').textContent=gap.toFixed(1)+' ms'
  graph(samples.length,k,samples.map(([,g],i)=>[i,56-.45*g,g>0?'#c83a15':'#007367',12,56]))
  $('.note').innerHTML='<b>Sample '+(k+1)+' of '+samples.length+'.</b> The bars show 16 fps time minus the most recent 24 fps time reported for display. The divider shows the corresponding frames from the two test files. The second encode duplicated frames. Missed browser callbacks can inflate gaps.'
 }
 controls(draw)
 vids.forEach((v,i)=>loadClip(v,i?'second.mp4':'first.mp4',()=>draw(+$('#frame').value)))
 $('#worst').onclick=()=>{$('#frame').value=peak;draw(peak)}
 $('#matched').onclick=()=>{const k=samples.findIndex(s=>s[1]===0);$('#frame').value=k;draw(k)}
}
function route(){
 const hash=location.hash.slice(1)
 if(hash==='methods'||hash==='trial'||(hash==='benchmark'&&$('#benchmark')))return
 halt();dispose();dispose=()=>{};$('#benchmark')?.remove()
 idx=Math.max(0,pages.indexOf(hash))
 nav.querySelectorAll('a').forEach((a,i)=>{if(i===idx)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')})
 const [title,lead,num1,unit1,num2,unit2,h1,p1,h2,p2,src,sha]=items[idx],next=(idx+1)%6
 document.title=title+' · Local Atelier trials'
 main.innerHTML=`<aside><div class="intro"><div class="eyebrow">Test 0${idx+1} / 06</div><h1>${title}</h1><p class="lead">${lead}</p></div>
 <div class="findings"><div class="measure"><div><strong>${num1}</strong><small>${unit1}</small></div><div><strong>${num2}</strong><small>${unit2}</small></div></div>
 <h3>${h1}</h3><p>${p1}</p><h3>${h2}</h3><p>${p2}</p>
 <a class="source" href="${repo+src}/tree/${sha}">Source · ${sha.slice(0,7)} ↗</a>
 <div class="pager"><a href="#${pages[(idx+5)%6]}">← Previous</a><a href="#${pages[next]}">${titles[next]} →</a></div></div></aside>
 <figure aria-label="${title} comparison"></figure>`
 ;[cutout,()=>film(true),()=>film(false),()=>model(false),()=>model(true),playback][idx]()
}
Promise.all(['results','pilot','rig','box4','box6','timing'].map(json)).then(values=>{
 ;[data,pilot,rig,box4,box6,timing]=values
 $('.methods').onclick=e=>{e.preventDefault();$('#methods').scrollIntoView();$('#methods summary').focus({preventScroll:true})}
 $('#toplink').onclick=e=>{e.preventDefault();scrollTo(0,0);$('nav a[aria-current]').focus({preventScroll:true})}
 const initial=location.hash
 if(initial==='#methods'||initial==='#trial')history.replaceState(null,'',location.pathname)
 route()
 if(initial==='#methods')location.hash='methods'
 if(initial==='#benchmark')$('#benchmark').scrollIntoView()
 addEventListener('hashchange',()=>{route();if(pages.includes(location.hash.slice(1)))scrollTo(0,0)})
}).catch(e=>{console.error(e);main.textContent='The measurements could not load. Reload this page to retry.'})
function benchmark(){
 const section=document.createElement('section')
 section.id='benchmark'
 section.innerHTML=`<div><div class="eyebrow">Accuracy check</div><h2>Same robot.<br>Different background.</h2>
 <p>We rendered the <a href="../salt-circuit/">Salt Circuit</a> robot twice with a fixed camera. The renderer’s transparent pass gives us the exact silhouette. How much of it can each tool recover?</p>
 <table><caption>Foreground overlap with the render</caption><thead><tr><th scope="col">Pass</th><th scope="col">Plain</th><th scope="col">Forest</th></tr></thead><tbody></tbody></table>
 <p class="note">At a 50% opacity cutoff, we divide shared foreground pixels by the total area marked by either mask. A higher percentage means closer agreement. One object cannot predict performance on hair or motion blur.</p></div>
 <div><div class="row"><div id="bg" class="seg"></div><div class="seg" id="pass"></div></div>
 <canvas width="960" height="640" aria-label="Survey robot segmentation errors"></canvas>
 <div id="display" class="seg"></div><p class="note" id="errorCount" aria-live="polite"></p></div>`
 main.after(section)
 let bg=1,pass=0,mode=2
 const methods=['1024','1536','Atelier']
 const canvas=section.querySelector('canvas'),ctx=canvas.getContext('2d',{willReadFrequently:true})
 const images={}
 const pixels=im=>{ctx.drawImage(im,0,0);return ctx.getImageData(0,0,960,640)}
 const results=[]
 function draw(){
  if(!results.length)return
  const current=results[pass][bg]
  ctx.putImageData([current.image,current.cutout,current.diff][mode],0,0)
  section.querySelectorAll('td').forEach((cell,i)=>cell.classList.toggle('active',i===pass*2+bg))
  section.querySelector('#errorCount').innerHTML='<b>'+current.score+' overlap.</b> Orange marks '+current.extra.toLocaleString('en-US')+' extra pixels. Blue marks '+current.lost.toLocaleString('en-US')+' missed pixels. '+(mode===2?'':'Choose Errors to see both.')
 }
 group('bg',['Plain','Forest'],1,i=>{bg=i;draw()})
 group('pass',methods,0,i=>{pass=i;draw()})
 group('display',['Source','Extracted','Errors'],2,i=>{mode=i;draw()})
 Promise.all(['target','robot0','robot1',...methods.flatMap(m=>['robot0-'+m,'robot1-'+m])].map(async key=>{
  const img=new Image();img.src=key+'.png';await img.decode();images[key]=img
 })).then(()=>{
  if(!section.isConnected)return
  const gold=pixels(images.target).data
  for(const method of methods){
   const row=[0,1].map(i=>{
    const key='robot'+i,image=pixels(images[key]),cutout=pixels(images[key]),diff=pixels(images[key]),mask=pixels(images[key+'-'+method]).data
    let lost=0,extra=0,overlap=0
    for(let k=0;k<gold.length;k+=4){
     const a=gold[k]>127,b=mask[k]>127
     if(a&&b)overlap++
     if(a&&!b)lost++
     if(!a&&b)extra++
     const luma=(image.data[k]*.25+image.data[k+1]*.65+image.data[k+2]*.1)
     for(let j=0;j<3;j++){
      cutout.data[k+j]=image.data[k+j]*mask[k]/255+[188,215,203][j]*(1-mask[k]/255)
      diff.data[k+j]=a===b?luma*(a ? .98 : .42):a?[39,180,255][j]:[255,84,10][j]
     }
    }
    return {image,cutout,diff,extra,lost,score:(100*overlap/(overlap+lost+extra)).toFixed(2)+'%'}
   })
   results.push(row)
   section.querySelector('tbody').insertAdjacentHTML('beforeend','<tr><th scope="row">'+method+'</th><td>'+row[0].score+'</td><td>'+row[1].score+'</td></tr>')
  }
  draw()
 })
}
