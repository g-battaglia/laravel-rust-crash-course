# Laravel Rust Crash Course — Indice

Sintesi in italiano di <https://laravel.com/rust/docs>, scritta per chi sviluppa
in FastAPI e Python e parte da zero con Rust. Ogni capitolo è un file a sé;
l'ordine di lettura è quello dei numeri.

| File | Capitolo | Contenuto |
|---|---|---|
| `00-leggere-le-firme.md` | 00 | Come leggere `laravel::Result<Json<Vec<User>>>` con paragoni Python |
| `01-rust-per-pythonisti.md` | 01 | Rust minimo: ownership, Option, Result, struct, async, Cargo |
| `02-installazione-primo-progetto.md` | 02 | CLI, scaffolding, database, `laravel dev`, produzione locale |
| `03-anatomia-config-lifecycle.md` | 03 | Struttura, configurazione, lifecycle, container, context |
| `04-routing.md` | 04 | Rotte web/api, parametri, gruppi, risorse, URL dagli handler |
| `05-handler.md` | 05 | Handler, estrattori, model binding, collegamento con le rotte |
| `06-request-validation-response.md` | 06 | Input, validazione, JSON, redirect, file, stream |
| `07-middleware-sicurezza-http.md` | 07 | Middleware, sessione, cookie, CSRF, limiti di traffico |
| `08-database-migrazioni.md` | 08 | Query builder, schema, migrazioni, seeder, transazioni |
| `09-modelli-relazioni.md` | 09 | ORM, CRUD tipizzato, relazioni, hook ed eventi |
| `10-auth-sicurezza.md` | 10 | Login, policy, verifica email, hashing, segreti |
| `11-frontend-comunicazione.md` | 11 | Inertia, viste, mail, notifiche, storage, HTTP client |
| `12-lavoro-qualita-produzione.md` | 12 | Cache, code, eventi, schedule, realtime, test, deploy |
| `13-appendici.md` | A–N | Cheat-sheet FastAPI/Laravel ed errori tipici con correzioni |

Conversione in EPUB: i file sono Markdown con frontmatter (titolo, libro, lingua).
Lo script `scripts/generate_epub.py` genera un EPUB già ottimizzato per KOBO
(nessun colore di testo/sfondo forzato, così il tema scuro resta leggibile;
blocchi di codice, codice inline, link e tabelle vanno sempre a capo):

```bash
python3 scripts/generate_epub.py  # scrive laravel-rust-crash-course.epub
```

In alternativa, un comando tipico con pandoc:

```bash
pandoc libro/0*.md libro/1*.md \
  -o laravel-rust-crash-course.epub --toc --toc-depth=3 -V lang=it
```
