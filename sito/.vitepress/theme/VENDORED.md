# Tema vendorizzato

Il file `catppuccin-mocha-mauve.css` è copiato dal repository
[catppuccin/vitepress](https://github.com/catppuccin/vitepress) (licenza MIT),
flavour **mocha**, accento **mauve** (il default di Catppuccin).

Vendorizzato invece che installato via npm per tenere il sito senza dipendenze
extra: per cambiare accento di default, scarica un altro file dalla stessa cartella
(`theme/mocha/`) del repo upstream e aggiorna l'import in `index.ts`.

## Cambio accento dall'interfaccia

Gli altri 13 accenti mocha stanno in `sito/public/accents/` (copiati dallo
stesso repo) e vengono serviti così come sono. Il componente
`theme/components/AccentSwitch.vue`, montato nello slot `nav-bar-content-after`,
mostra i 14 pallini nella barra di navigazione: la scelta viene salvata in
`localStorage` e caricata come `<link>` solo se diversa da mauve, che resta nel
bundle per evitare flash di stile al primo caricamento.
