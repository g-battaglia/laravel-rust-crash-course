// .vitepress/config.mts — configurazione del sito (VitePress v2).
import { defineConfig } from 'vitepress'
import { initAccentScript } from './theme/accents.ts'
import { initReadingSizeScript } from './theme/reading-size.ts'

export default defineConfig({
  title: 'Laravel Rust Crash Course',
  description:
    'Guida italiana a Laravel Rust: sintassi, applicazioni web, database e produzione.',
  lang: 'it-IT',

  // Sottopercorso delle GitHub Pages di progetto.
  base: '/laravel-rust-crash-course/',
  cleanUrls: true,
  lastUpdated: true,
  // Seleziona l'accento prima del primo frame, non durante l'hydration.
  head: [
    ['script', { id: 'check-book-accent' }, initAccentScript],
    ['script', { id: 'check-reading-size' }, initReadingSizeScript],
  ],

  markdown: {
    lineNumbers: true,
    image: { lazyLoad: true },
    // Evidenziazione codice coordinata col tema: Catppuccin nei due modi.
    theme: { light: 'catppuccin-latte', dark: 'catppuccin-mocha' },
  },

  themeConfig: {
    // Marchio testuale compatto; il titolo completo resta nella home.
    siteTitle: 'Laravel Rust',
    sidebarMenuLabel: 'Capitoli',
    returnToTopLabel: 'Torna in alto',
    nav: [
      { text: 'Il libro', link: '/capitoli/00-leggere-le-firme', activeMatch: '/capitoli/' },
      { text: 'Guida', link: '/guida' },
    ],

    sidebar: {
      '/capitoli/': {
        base: '/capitoli/',
        items: [
          {
            text: 'Fondamenta',
            items: [
              { text: 'Leggere le firme dei tipi', link: '00-leggere-le-firme' },
              { text: 'Rust essenziale', link: '01-rust-per-pythonisti' },
              { text: 'Installazione e primo progetto', link: '02-installazione-primo-progetto' },
            ],
          },
          {
            text: 'Architettura e HTTP',
            items: [
              { text: 'Struttura e configurazione', link: '03-anatomia-config-lifecycle' },
              { text: 'Routing', link: '04-routing' },
              { text: 'Handler', link: '05-handler' },
              { text: 'Richieste e risposte', link: '06-request-validation-response' },
              { text: 'Middleware e sicurezza HTTP', link: '07-middleware-sicurezza-http' },
            ],
          },
          {
            text: 'Dati e sicurezza',
            items: [
              { text: 'Database e migrazioni', link: '08-database-migrazioni' },
              { text: 'Modelli e relazioni', link: '09-modelli-relazioni' },
              { text: 'Autenticazione e permessi', link: '10-auth-sicurezza' },
            ],
          },
          {
            text: 'Prodotto e produzione',
            items: [
              { text: 'Frontend e comunicazione', link: '11-frontend-comunicazione' },
              { text: 'Job, test e produzione', link: '12-lavoro-qualita-produzione' },
              { text: 'Appendici e cheat sheet', link: '13-appendici' },
            ],
          },
        ],
      },
    },

    search: {
      provider: 'local',
      options: {
        locales: {
          root: {
            translations: {
              button: { buttonText: 'Cerca', buttonAriaLabel: 'Cerca nel libro' },
              modal: {
                noResultsText: 'Nessun risultato per',
                resetButtonTitle: 'Annulla ricerca',
                footer: { selectText: 'vai', navigateText: 'naviga', closeText: 'chiudi' },
              },
            },
          },
        },
      },
    },

    socialLinks: [
      { icon: 'github', link: 'https://github.com/g-battaglia/laravel-rust-crash-course' },
    ],

    outline: { level: [2, 3], label: 'In questa pagina' },

    docFooter: { prev: 'Capitolo precedente', next: 'Capitolo successivo' },

    lastUpdated: { text: 'Aggiornato il' },

    footer: {
      message: 'Sintesi non ufficiale dei docs di Laravel Rust 0.x (beta).',
      copyright: 'Distribuito con licenza CC BY 4.0',
    },
  },
})
