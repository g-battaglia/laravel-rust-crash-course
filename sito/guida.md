---
title: Guida al sito e al libro
---

# Guida al sito e al libro

Questo sito è la versione online di **Laravel Rust Crash Course**, sintesi italiana dei [docs ufficiali di Laravel Rust](https://laravel.com/rust/docs) pensata per chi sviluppa in FastAPI e parte da zero con Rust.

## Come è organizzato

- **Fondamenta** (00–02): leggere le firme dei tipi, Rust minimo, primo progetto avviato.
- **Architettura e HTTP** (03–07): struttura, rotte, handler, validazione, middleware, sicurezza.
- **Dati e sicurezza** (08–10): database, ORM, autenticazione e autorizzazioni.
- **Prodotto e produzione** (11–12): frontend, mail, code, test, deploy.
- **Appendici** (13): cheat-sheet FastAPI ↔ Laravel, errori tipici, mini-progetto, comandi.

Ogni capitolo è autonomo ma dà per lette le idee dei capitoli 00 e 01.

## Versione EPUB

Il libro nasce come Markdown: ogni capitolo è un file in `libro/`. Per generare l'ebook:

```bash
pandoc libro/00-leggere-le-firme.md libro/0*.md libro/1*.md \
  -o laravel-rust-crash-course.epub --toc --toc-depth=3 -V lang=it
```

## Aggiornare i contenuti

I capitoli del sito sono copie dei file in `libro/`. Dopo aver modificato il libro, sincronizza con:

```bash
cd sito && npm run sync
```

## Contributi e avvertenze

Typo, esempio sbagliato o API cambiata (il framework è in beta 0.x)? Apri una issue o una PR sul [repository](https://github.com/g-battaglia/laravel-rust-crash-course). Quando il libro tace un dettaglio, la risposta sta nei [docs ufficiali](https://laravel.com/rust/docs).
