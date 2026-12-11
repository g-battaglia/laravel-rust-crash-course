# Laravel Rust Crash Course 🇮🇹

> Da FastAPI a Laravel Rust in un pomeriggio. Sintesi in italiano dei [docs ufficiali](https://laravel.com/rust/docs), scritta per chi sviluppa in Python e non ha mai toccato Rust.

[![Markdown](https://img.shields.io/badge/formato-Markdown-000000?logo=markdown)](./libro/)
[![EPUB ready](https://img.shields.io/badge/EPUB-ready-orange?logo=bookstack)](./libro/README.md)
[![Lingua](https://img.shields.io/badge/lingua-italiano-green)](./libro/)
[![Licenza](https://img.shields.io/badge/licenza-CC--BY--4.0-blue)](./LICENSE)

## Leggilo online

Il libro è pubblicato anche come sito statico (VitePress): **https://g-battaglia.github.io/laravel-rust-crash-course/**

```bash
cd sito && npm install && npm run sync && npm run docs:dev  # anteprima locale
```

I capitoli del sito sono sincronizzati da `libro/` con `npm run sync`. Il deploy su GitHub Pages è automatico a ogni push su `main` (workflow `.github/workflows/deploy.yml`).

## Perché questo libro

Laravel Rust (0.x, beta) condensa routing, ORM, code, auth, mail e testing in un unico framework tipizzato sopra Axum e Tokio. La documentazione ufficiale è completa ma solo in inglese e pensata per chi Rust lo conosce già.

Questo crash course fa il percorso inverso: **parte da ciò che sai già** (FastAPI, Pydantic, SQLAlchemy, Celery) e ti porta a leggere e scrivere Laravel Rust senza prima studiare Rust da zero.

## Cosa trovi dentro

14 file Markdown in [`libro/`](./libro/), leggibili su GitHub o convertibili in EPUB con pandoc (istruzioni in [`libro/README.md`](./libro/README.md)):

| # | Capitolo | In breve |
|---|----------|----------|
| 00 | [Leggere le firme](libro/00-leggere-le-firme.md) | `Result<Json<Vec<User>>>` spiegato pezzo per pezzo, con paragoni Python |
| 01 | [Rust minimo](libro/01-rust-per-pythonisti.md) | ownership, `Option`/`Result`, struct, async, Cargo |
| 02 | [Primo progetto](libro/02-installazione-primo-progetto.md) | CLI, database, `laravel dev`, produzione locale |
| 03 | [Anatomia del progetto](libro/03-anatomia-config-lifecycle.md) | struttura, config, lifecycle, container |
| 04 | [Routing](libro/04-routing.md) | rotte web/api, parametri, gruppi, risorse |
| 05 | [Handler](libro/05-handler.md) | estrattori, model binding, firme che sostituiscono `Depends` |
| 06 | [Request, validazione, response](libro/06-request-validation-response.md) | input tipizzato, JSON, redirect, file, stream |
| 07 | [Middleware e sicurezza HTTP](libro/07-middleware-sicurezza-http.md) | sessione, cookie, CSRF, rate limiting |
| 08 | [Database](libro/08-database-migrazioni.md) | query builder, schema, migrazioni, seeder |
| 09 | [Modelli ORM](libro/09-modelli-relazioni.md) | relazioni, hook, eventi, niente N+1 |
| 10 | [Auth e sicurezza](libro/10-auth-sicurezza.md) | login, policy, hashing, segreti |
| 11 | [Frontend e comunicazione](libro/11-frontend-comunicazione.md) | Inertia, mail, notifiche, storage |
| 12 | [Qualità e produzione](libro/12-lavoro-qualita-produzione.md) | cache, code, eventi, test, deploy |
| A–N | [Appendici](libro/13-appendici.md) | cheat-sheet FastAPI ↔ Laravel, errori tipici, comandi |

Niente esercizi, niente compiti: solo spiegazioni con codice commentato e paragoni Python accanto a ogni concetto nuovo.

## Per chi è

- ✅ Sviluppi in **FastAPI/Django/Flask** e vuoi valutare o usare Laravel Rust
- ✅ Non conosci Rust e vuoi il minimo indispensabile per essere produttivo
- ❌ Cerchi la reference completa: quella resta sui [docs ufficiali](https://laravel.com/rust/docs)

## Convertirlo in EPUB

```bash
pandoc libro/00-leggere-le-firme.md libro/0*.md libro/1*.md \
  -o laravel-rust-crash-course.epub --toc --toc-depth=3 -V lang=it
```

## Nota onesta

Sintesi non ufficiale dei docs di Laravel Rust 0.x (beta): le API possono cambiare prima della 1.0. Quando questo libro tace un dettaglio, la risposta sta nei [docs ufficiali](https://laravel.com/rust/docs).

## Contributi

Typo, esempio sbagliato, API cambiata? Apri una issue o una PR: il libro è Markdown puro, ogni capitolo un file.
