// All project data and downloads are static. Only playback and inspection run here.
const one=(selector,scope=document)=>scope.querySelector(selector)
const all=(selector,scope=document)=>[...scope.querySelectorAll(selector)]

for(const group of all('[data-picker]')){
  const choices=all('button',group)
  function select(choice){
    for(const button of choices){
      const panel=document.getElementById(button.getAttribute('aria-controls'))
      button.setAttribute('aria-pressed',String(button===choice))
      panel.hidden=button!==choice
      if(panel.hidden) one('video',panel)?.pause()
    }
  }
  choices.forEach((button,index)=>{
    button.onclick=()=>select(button)
    button.onkeydown=event=>{
      if(!['ArrowRight','ArrowLeft'].includes(event.key))return
      event.preventDefault()
      const delta=event.key==='ArrowRight'?1:-1
      const next=choices[(index+delta+choices.length)%choices.length]
      select(next)
      next.focus()
    }
  })
  select(choices[0])
}

for(const media of all('video,audio')){
  media.addEventListener('play',()=>{
    for(const other of all('video,audio'))if(media!==other)other.pause()
  })
}
for(const button of all('.cover')){
  const video=one('video',button.parentElement)
  const reveal=()=>{
    button.hidden=true
    video.tabIndex=0
  }
  video.tabIndex=-1
  button.onclick=()=>{
    reveal()
    video.focus({preventScroll:true})
    video.play().catch(()=>{video.controls=true})
  }
  video.onended=()=>{
    button.hidden=false
    video.tabIndex=-1
    if(document.activeElement===video)button.focus({preventScroll:true})
  }
}
for(const button of all('.copy')){
  button.onclick=async()=>{
    const code=one('code',button.parentElement)
    try{
      await navigator.clipboard.writeText(code.textContent)
      button.textContent='Copied'
    }catch{
      const range=document.createRange()
      range.selectNodeContents(code)
      const selection=window.getSelection()
      selection.removeAllRanges()
      selection.addRange(range)
      button.textContent='Selected'
    }
    setTimeout(()=>{button.textContent='Copy'},1800)
  }
}
const wipe=one('.wipe')
if(wipe){
  const slide=one('input',wipe)
  const image=one('.after',wipe)
  const initial=image.alt
  slide.oninput=()=>wipe.style.setProperty('--amount',slide.value+'%')
  for(const button of all('[data-image]')){
    button.onclick=()=>{
      for(const item of all('[data-image]'))item.setAttribute('aria-pressed',String(button===item))
      image.src=button.dataset.image
      image.alt=image.src.endsWith('03.webp')?image.dataset.last:initial
      if(slide.valueAsNumber>90){slide.value=50;slide.oninput()}
    }
  }
}
document.documentElement.classList.add('ready')
