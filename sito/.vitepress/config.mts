// .vitepress/config.mts — configurazione del sito (VitePress v2).
import { defineConfig } from 'vitepress'

export default defineConfig({
  title: 'Laravel Rust Crash Course',
  description:
    'Da FastAPI a Laravel Rust in un pomeriggio: sintesi italiana dei docs ufficiali per chi sviluppa in Python.',
  lang: 'it-IT',

  // Sottopercorso delle GitHub Pages di progetto.
  base: '/laravel-rust-crash-course/',
  cleanUrls: true,
  lastUpdated: true,

  markdown: {
    lineNumbers: true,
    image: { lazyLoad: true },
    // Evidenziazione codice coordinata col tema: Catppuccin nei due modi.
    theme: { light: 'catppuccin-latte', dark: 'catppuccin-mocha' },
  },

  themeConfig: {
    // Niente titolo testuale a sinistra: la home parla da sola.
    siteTitle: false,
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
              { text: 'Rust minimo per pythonisti', link: '01-rust-per-pythonisti' },
              { text: 'Installazione e primo progetto', link: '02-installazione-primo-progetto' },
            ],
          },
          {
            text: 'Architettura e HTTP',
            items: [
              { text: 'Anatomia, config, lifecycle', link: '03-anatomia-config-lifecycle' },
              { text: 'Routing', link: '04-routing' },
              { text: 'Handler', link: '05-handler' },
              { text: 'Request, validazione, response', link: '06-request-validation-response' },
              { text: 'Middleware e sicurezza HTTP', link: '07-middleware-sicurezza-http' },
            ],
          },
          {
            text: 'Dati e sicurezza',
            items: [
              { text: 'Database e migrazioni', link: '08-database-migrazioni' },
              { text: 'Modelli e relazioni', link: '09-modelli-relazioni' },
              { text: 'Auth e sicurezza', link: '10-auth-sicurezza' },
            ],
          },
          {
            text: 'Prodotto e produzione',
            items: [
              { text: 'Frontend e comunicazione', link: '11-frontend-comunicazione' },
              { text: 'Lavoro, qualità, produzione', link: '12-lavoro-qualita-produzione' },
              { text: 'Appendici e cheat-sheet', link: '13-appendici' },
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
