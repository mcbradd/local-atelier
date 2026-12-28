const button = document.querySelector('[data-realtime]')
const label = button.textContent
let pending
function load() {
  if (!pending) {
    const style = document.createElement('link')
    style.rel = 'stylesheet'
    style.href = new URL('player.css', import.meta.url)
    const ready = new Promise((resolve, reject) => {
      style.onload = resolve
      style.onerror = reject
    })
    document.head.append(style)
    pending = Promise.all([ready, import('./player.js')]).catch(error => {
      style.remove()
      pending = undefined
      throw error
    })
  }
  return pending
}
button.onclick = async () => {
  button.disabled = true
  button.textContent = 'Loading 3D…'
  try {
    await load()
    button.disabled = false
    button.textContent = label
    await window.atelierPlayer.open()
  } catch {
    button.disabled = false
    button.textContent = 'Retry 3D'
  }
}
