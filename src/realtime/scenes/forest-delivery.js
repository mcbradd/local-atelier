import { createCapturedFilm } from '../capture/film.js'
import { woodlandWeather } from '../capture/woodland-weather.js'

export async function createFilm(context) {
  const film = await createCapturedFilm(context, 'forest-delivery', [20, 90, 180])
  const weather = woodlandWeather(context.THREE,film.scene)
  return {
    ...film,
    update(pose) { film.update(pose); weather.update(pose) },
    dispose() { weather.dispose(); film.dispose() }
  }
}
