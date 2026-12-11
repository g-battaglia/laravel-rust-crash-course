// Tema custom: DefaultTheme + Catppuccin Mocha (accento mauve) vendorizzato.
// Il CSS in questa cartella è copiato da https://github.com/catppuccin/vitepress
// (licenza MIT) per non dipendere dal pacchetto npm: vedi VENDORED.md.
// Gli altri 13 accenti stanno in public/accents e vengono caricati a richiesta
// dal componente AccentSwitch, montato nella barra di navigazione.
import { h } from 'vue'
import DefaultTheme from 'vitepress/theme'
import './catppuccin-mocha-mauve.css'
import './book.css'
import AccentSwitch from './components/AccentSwitch.vue'
import HomeIntro from './components/HomeIntro.vue'

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    app.component('HomeIntro', HomeIntro)
  },
  Layout() {
    return h(DefaultTheme.Layout, null, {
      'nav-bar-content-after': () => h(AccentSwitch),
    })
  },
}
