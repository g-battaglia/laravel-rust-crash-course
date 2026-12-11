// Tema custom: DefaultTheme + Catppuccin Mocha (accento mauve) vendorizzato.
// Il CSS in questa cartella è copiato da https://github.com/catppuccin/vitepress
// (licenza MIT) per non dipendere dal pacchetto npm: vedi VENDORED.md.
// Le varianti degli accenti sono incluse nella stessa CSS iniziale, così
// il selettore non deve caricare altri fogli di stile dopo il primo paint.
import { h } from 'vue'
import DefaultTheme from 'vitepress/theme'
import './catppuccin-mocha-mauve.css'
import './catppuccin-accents.css'
import './book.css'
import AccentSwitch from './components/AccentSwitch.vue'
import HomeIntro from './components/HomeIntro.vue'
import ReadingSize from './components/ReadingSize.vue'

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    app.component('HomeIntro', HomeIntro)
  },
  Layout() {
    return h(DefaultTheme.Layout, null, {
      'nav-bar-content-after': () => [h(ReadingSize), h(AccentSwitch)],
    })
  },
}
