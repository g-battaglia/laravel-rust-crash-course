# Tema vendorizzato

Il file `catppuccin-mocha-mauve.css` è copiato dal repository
[catppuccin/vitepress](https://github.com/catppuccin/vitepress) (licenza MIT),
flavour **mocha**, accento **mauve** (il default di Catppuccin).

Vendorizzato invece che installato via npm per tenere il sito senza dipendenze
extra: per cambiare accento di default, scarica un altro file dalla stessa cartella
(`theme/mocha/`) del repo upstream e aggiorna l'import in `index.ts`.

## Cambio accento dall'interfaccia

Gli altri 13 accenti mocha sono conservati in `sito/public/accents/` come sorgenti vendorizzate. I loro quattro valori specifici (brand 1–3 e sfondo dei badge), nelle varianti Latte e Mocha, sono raccolti in `theme/catppuccin-accents.css` e inclusi nella CSS iniziale.

`theme/accents.ts` definisce le scelte valide e lo script eseguito nell'`head` che legge `localStorage` prima del primo rendering. Il componente `theme/components/AccentSwitch.vue` cambia il solo attributo `data-ctp-accent` di `<html>`. Nessuna richiesta CSS aggiuntiva, né applicazione tardiva al mount.
