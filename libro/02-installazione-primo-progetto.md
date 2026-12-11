---
title: "Installazione e primo progetto"
book: "Laravel Rust Crash Course"
lang: it
---

# Installazione e primo progetto

Un progetto Laravel Rust include l'applicazione backend, la configurazione, le migrazioni del database e, a seconda dello starter kit, il frontend. Per svilupparlo in locale servono il compilatore Rust, Cargo e la CLI Laravel; Node.js serve se il progetto usa la pipeline frontend.

Il comando `laravel dev` avvia l'ambiente di sviluppo. Prima di eseguirlo occorre configurare il database e applicare le migrazioni.

---

## 2.1 Panoramica: i pezzi dello stack

Laravel Rust è un framework **full-stack** costruito su due fondamenta:

- **Axum** — il router HTTP (analogo a Starlette sotto FastAPI).
- **Tokio**: il runtime asincrono, analogo per ruolo ad `asyncio`, con uno scheduler che può usare più thread. Uvicorn è invece un server ASGI.

Sopra ci sono routing, middleware, sessioni, ORM, code, mail, test helper:
tutto ciò che in FastAPI assembli a mano (Alembic + pydantic-settings +
Celery + Jinja...), qui è già integrato e tipizzato.

```text
+-------------------------------+
| La tua app (src/, resources/) |
+-------------------------------+
| Laravel Rust (routing, ORM,   |
|  auth, queue, mail, cache...) |
+-------------------------------+
| Axum (HTTP) + Tokio (async)   |
+-------------------------------+
| Rust stabile + Node.js (Vite) |
+-------------------------------+
```

---

## 2.2 Prerequisiti: Rust, Node, Git, PostgreSQL

### Rust ≥ 1.99 via rustup

```bash
# macOS / Linux: installer ufficiale
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh

# Poi chiudi e riapri il terminale e verifica:
rustc --version # es. rustc 1.99.0
cargo --version # es. cargo 1.99.0

# Se hai già Rust ma datato:
rustup update
```

Su Windows scarica l'installer da `rustup.rs` (serve anche il
Build Tools di Visual Studio per il linker C, come per molti pacchetti Python).

### Node.js LTS + Git

```bash
node --version # es. v22.x (va bene qualsiasi LTS recente)
npm --version
git --version
```

Il frontend di default usa React + TypeScript + Tailwind + Vite Plus.
Non serve saperlo usare subito, ma Node deve esserci per `npm install`
che il CLI lancia durante `laravel new`.

### PostgreSQL (consigliato)

Le nuove app usano **PostgreSQL** di default e funziona anche in produzione
senza cambiare query. Opzioni comode in locale:

- **DBngin** (macOS/Windows): avvia Postgres con un click.
- **Postgres.app** (macOS): idem.
- **Docker:** `docker run -e POSTGRES_PASSWORD=password -p 5432:5432 postgres:16`
- Il Postgres del tuo sistema, se lo hai già.

```bash
# Verifica che risponda:
psql "postgres://postgres:password@localhost/postgres" -c "select version();"
# oppure con pg_isready:
pg_isready -h localhost
```

> Puoi sviluppare con **SQLite** per i primissimi esperimenti (vedi §2.6),
> ma punta a Postgres appena possibile: stesse query in dev e prod,
> niente sorprese con tipi e migrazioni.

---

## 2.3 Installare il CLI Laravel

```bash
# macOS / Linux
curl -fsSL https://laravel.com/install.sh | sh
```

```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy Bypass -c "irm https://laravel.com/install.ps1 | iex"
```

L'installer mette `laravel` in `~/.laravel/bin` e aggiunge la directory al `PATH`.
**Chiudi e riapri il terminale**, poi verifica:

```bash
laravel --version
# atteso: Laravel CLI ... (se vedi la versione del vecchio installer PHP,
# un altro `laravel` vince sul PATH: vedi box sotto)
```

### Box: conflitto PATH con Herd / installer PHP

Se hai già Laravel Herd o il vecchio `laravel/installer` di Composer,
anche loro forniscono un comando `laravel`. Diagnosi:

```bash
which -a laravel # macOS/Linux: mostra TUTTI i candidati in ordine
# Windows PowerShell:
Get-Command laravel -All
```

Soluzione: sposta la riga `export PATH="$HOME/.laravel/bin:$PATH"` (o
l'equivalente nel tuo `~/.zshrc` / `~/.bashrc`) **sotto** le righe di Herd/Composer,
oppure disinstalla l'installer che non usi:

```bash
composer global remove laravel/installer
```

Riapri il terminale e ricontrolla `laravel --version`.

---

## 2.4 Creare l'applicazione

```bash
laravel new example-app
# Quando chiede il linguaggio: scegli Rust.
# Per gli script non interattivi:
laravel new example-app --rust

cd example-app
```

Cosa fa il CLI durante lo scaffolding:

1. Scarica il template Rust (`Cargo.toml`, `src/`, `database/`, `resources/`...).
2. Copia `.env.example` in `.env` e genera `APP_KEY` (cifra cookie/sessioni).
3. Lancia `npm install` per il frontend.
4. Compila il progetto (`cargo build`; la prima compilazione richiede minuti perché costruisce tutte le dipendenze).

```bash
# Struttura appena creata (estratto):
ls -la
# Cargo.toml  .env  .env.example  build.rs
# database/   resources/  src/  tests/  public/  storage/
```

### Il nome della libreria resta `app`

```toml
# Cargo.toml (estratto)
[package]
name = "example-app" # puoi rinominarlo liberamente

[lib]
name = "app" # NON rinominarlo: il codice si importa come app::...
```

Quindi ovunque vedrai:

```rust
use app::models::User; // nei test e nei binari
use crate::models::User; // dentro src/ (crate = libreria corrente)
```

---

## 2.5 Configurare il database

Il default punta a un Postgres locale:

```bash
# .env (estratto)
DB_CONNECTION=postgres
DATABASE_URL=postgres://laravel:password@localhost/laravel
```

Adatta utente/password al tuo Postgres. Poi lancia le migrazioni:

```bash
laravel migrate
# - crea le tabelle users, sessions, jobs, ...
# - se il database `laravel` non esiste, propone di crearlo: rispondi sì
```

Verifica:

```bash
# Elenca le migrazioni eseguite (vedi `laravel migrate --help` per i dettagli):
laravel migrate:status 2>/dev/null || laravel migrate --help
```

### Il file `.env` (e perché non si committa)

```bash
# .env.example è il TEMPLATE con placeholder: SI committa, tienilo aggiornato.
# .env contiene SEGRETI reali (APP_KEY, password DB, chiavi API): MAI committato.

# Regole di sintassi:
APP_NAME="La mia app" # virgolette se ci sono spazi
MAIL_FROM_NAME="${APP_NAME} Support" # ${VAR} per riusare variabili
DATABASE_URL='postgres://app:s3cr$t@localhost/app' # single quotes se c'è $
```

Le variabili impostate dal server / process manager **vincono** su `.env`:
in produzione le imposti lì, non nel file.

---

## 2.6 Variante SQLite (prototipi veloci)

Se non hai Postgres sottomano, puoi partire con SQLite:

```toml
# Cargo.toml: nella sezione features di laravel-rust,
# sostituisci database-postgres con database-sqlite
```

```bash
# .env
DB_CONNECTION=sqlite
DATABASE_URL=sqlite://storage/app/database.sqlite?mode=rwc
# ?mode=rwc = crea il file alla prima connessione se manca

laravel migrate
```

Le migrazioni funzionano identiche sugli altri driver. Quando passi a
Postgres/MySQL cambi solo feature + `DATABASE_URL` e rilanci `migrate`.

---

## 2.7 Avviare l'app: `laravel dev`

```bash
laravel dev
# Avvia INSIEME:
#  1. l'app Rust (rebuild + restart automatico a ogni modifica di src/ o .env)
#  2. un queue worker (esegue i job in background in dev)
#  3. Vite Plus (hot reload del frontend, refresh a ogni edit di resources/views/)
```

Apri `http://127.0.0.1:8000`: dovresti vedere la welcome page.

Prova il ciclo di modifica:

1. Cambia una stringa in una rotta o un handler.
2. Salva: il terminale ricompila e riavvia da solo.
3. Il browser si aggiorna (o ricarica la pagina).

```bash
# In un altro terminale, esplora i comandi dell'app:
laravel list # tutti i comandi disponibili
laravel route:list # elenca le rotte registrate
```

### Frontend check

```bash
npm run check # formattazione + lint + tipi del frontend
npm run check:fix # applica i fix automatici
```

---

## 2.8 Eseguire in produzione (prova locale)

Quando vuoi vedere come gira "vera":

```bash
npm run build # asset frontend ottimizzati in public/build/
cargo run --release # binario ottimizzato (compilazione lunga, esecuzione veloce)
```

Se usi il rendering server-side di Inertia:

```bash
INERTIA_SSR=true npm run build:ssr
node bootstrap/ssr/app.js # accanto all'app Rust
```

Prima di esporre l'app:

```bash
# .env di produzione (o env del server):
APP_ENV=production
APP_DEBUG=false # con debug attivo, gli errori mostrano stack trace a chiunque!
```

Dettagli completi nel Capitolo 12 (deploy) e nella guida Deployment dei docs.

---

## 2.9 Health check `/up`

L'app risponde a `/up` con `200` quando è pronta. Lo usano load balancer
e monitoring per capire se il deploy è sano.

```rust
// src/app.rs (estratto)
Application::configure()
    .with_routing(|routing, _| {
        routing
            .web(routes::web::routes)
            .api(routes::api::routes)
            .health("/up"); // cambia path qui se serve
    })
```

Punta il tuo uptime monitor a `https://tuo-dominio/up`.

---

## 2.10 Deploy su Laravel Cloud (panoramica)

Laravel Cloud è la piattaforma gestita del team Laravel:

- autoscaling sul traffico + scale-to-zero quando idle,
- preview environment per ogni PR,
- MySQL/Postgres/Valkey gestiti, code worker gestiti,
- object storage e WebSocket gestiti.

Per i primi deploy è la strada più breve (`laravel new` è già predisposto).
Per VPS/docker tradizionali vedi Capitolo 12.

---

## 2.11 Prossimi passi consigliati dai docs

Dopo la welcome page, i docs suggeriscono quest'ordine:

1. Development, Configuration, Directory structure (come è fatta l'app).
2. Request lifecycle (come viaggia una richiesta).
3. Routing, Validation, Database, Models, Inertia, Testing (costruire).

È lo stesso ordine dei capitoli di questo libro.

---

## 2.12 Risoluzione problemi comuni

```bash
# "rustc non trovato" dopo installazione:
source "$HOME/.cargo/env" # poi riapri il terminale

# Compilazione lentissima / RAM piena:
cargo run # usa debug (più veloce da compilare di --release)

# Porta 8000 occupata:
PORT=8001 laravel dev # o libera la porta con lsof -ti:8000 | xargs kill

# Database irraggiungibile:
pg_isready -h localhost # deve rispondere "accepting connections"
# Controlla DATABASE_URL, firewall, password con caratteri speciali (usa single quotes)

# Frontend bianco / asset mancanti:
npm install && npm run dev # in un terminale separato se `laravel dev` non basta
```

---



> Nel prossimo capitolo apriamo il cofano: struttura directory, configurazione
> tipizzata, lifecycle della request, container e context.
