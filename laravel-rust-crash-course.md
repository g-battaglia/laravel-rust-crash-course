---
title: "Laravel Rust Crash Course"
subtitle: "Da FastAPI a Laravel Rust in un pomeriggio — sintesi pratica in italiano"
author: "Sintesi di https://laravel.com/rust/docs per sviluppatori Python"
lang: it
toc: true
toc-depth: 3
numbersections: true
---

# Laravel Rust Crash Course

> **A chi è rivolto:** sviluppi in **FastAPI + Python**, non conosci Rust.
> **Obiettivo:** farti diventare produttivo in **Laravel Rust (0.x, beta)** in poche ore.
> **Metodo:** ogni capitolo parte da ciò che già sai in FastAPI, poi mostra la differenza in Rust/Laravel.
> **Fonte:** sintesi breve di [https://laravel.com/rust/docs](https://laravel.com/rust/docs). Per i dettagli completi, vai ai docs ufficiali.

**Come usare questo libro:**

1. Leggi il Capitolo 0 (Rust minimo) anche se hai fretta: senza ownership e `Result`, Laravel Rust sembra magia nera.
2. Poi segui i capitoli in ordine: ogni pezzo costruisce il precedente.
3. Copia gli esempi: sono minimali e commentati.
4. Alla fine trovi la **cheat-sheet FastAPI → Laravel Rust** da tenere aperta mentre codici.

**Convenzioni:**

- `src/...` = codice del tuo progetto (la libreria si chiama sempre `app`, quindi `use app::models::User`).
- `laravel dev` = comando da lanciare nella cartella progetto (compila + run + queue + Vite).
- Gli esempi omettono gli `use` ripetitivi dopo la prima volta.

---

# 0. Rust minimo indispensabile per pythonisti

Se vieni da Python, Rust ti punirà per tre abitudini: variabili mutabili ovunque, `None` dimenticato, eccezioni lanciate a caso. Rust le rende **errori di compilazione**, non bug di produzione.

## 0.1 Variabili, mutabilità, tipi

```rust
// In Python: x = 1; x = "ciao"  -> ok
// In Rust: ogni variabile ha UN tipo, e di default è IMMUTABILE.

let nome = "Ada";          // &str, immutabile, tipo inferito
// nome = "Grace";         // ERRORE: cannot assign twice
let mut contatore = 0;     // mut = posso riassegnare
contatore += 1;

let voto: f64 = 9.5;       // annotazione esplicita quando serve
let attivo: bool = true;
```

**Regola crash:** metti `mut` solo dove serve. Il compilatore ti avviserà se manca o è di troppo (warning).

## 0.2 Ownership, borrowing, clone — l'unico concetto davvero nuovo

Python ha il garbage collector. Rust no: **ogni valore ha un unico proprietario**, e quando il proprietario esce dallo scope, il valore viene liberato.

```rust
let s1 = String::from("ciao"); // s1 è proprietario della stringa
let s2 = s1;                   // MOVE: s1 non è più utilizzabile!
// println!("{}", s1);         // ERRORE: value borrowed after move

let s3 = String::from("ciao");
let s4 = &s3;                  // BORROW immutabile: leggo senza possedere
println!("{} {}", s3, s4);     // ok, entrambi vivi

let mut s5 = String::from("ciao");
let r = &mut s5;               // borrow MUTABILE: uno solo alla volta
r.push_str("!");
// Niente aliasing + mutazione insieme: niente data race a runtime.
```

In Laravel Rust lo vedi ovunque: gli handler prendono parametri **per valore o per riferimento**, e `next.run(request).await` *consuma* la request. Non è burocrazia: è così che Axum/Tokio servono migliaia di richieste con pochi thread.

**Trucco:** se il compilatore dice `borrowed value does not live long enough`, quasi sempre devi aggiungere `.clone()` o `Arc::new(...)`. Non aver paura di `clone()` all'inizio.

## 0.3 Option e Result al posto di None ed eccezioni

```rust
// Python: def trova(id) -> User | None
// Rust: Option<T> = Some(valore) | None  -- DEVI gestire entrambi i casi.

let forse_nome: Option<String> = Some("Ada".into());
match forse_nome {
    Some(n) => println!("ciao {}", n),
    None => println!("anonimo"),
}
// Scorciatoie:
let n = forse_nome.unwrap_or("anonimo".into()); // valore o default

// Python: try/except
// Rust: Result<T, E> = Ok(valore) | Err(errore) -- ritorno esplicito.

fn dividi(a: f64, b: f64) -> Result<f64, String> {
    if b == 0.0 { Err("divisione per zero".into()) } else { Ok(a / b) }
}

// L'operatore ? propaga l'errore (come `raise` automatico ma tipizzato):
async fn esempio() -> laravel::Result<()> {
    let x = dividi(1.0, 2.0)?; // se Err, esci subito con Err
    println!("{}", x);
    Ok(())
}
```

In Laravel gli handler ritornano `laravel::Result<T>`, così puoi usare `?` su DB, validazione, file. Se ritorni `Err`, Laravel renderizza la pagina di errore al posto tuo.

## 0.4 Struct, enum, impl — classi e Pydantic in versione Rust

```rust
use serde::{Deserialize, Serialize};

// Come un modello Pydantic, ma compilato:
#[derive(Debug, Serialize, Deserialize)]
struct NewPost {
    title: String,          // obbligatorio
    body: Option<String>,  // opzionale = Optional[] in Pydantic
}

// I metodi si definiscono con `impl`, non dentro la struct:
impl NewPost {
    fn slug(&self) -> String {
        // &self = borrow immutabile (come self in Python, ma esplicito)
        self.title.to_lowercase().replace(' ', "-")
    }
}

// Gli enum Rust sono molto più potenti: portano dati.
enum Stato {
    Bozza,
    Pubblicato { at: String },
    Errore(String),
}
```

Derive come `#[derive(Serialize)]`, `#[model]`, `#[middleware]` sono **macro**: generano codice per te. In Laravel li userai per modelli, input validati, middleware.

## 0.5 Trait e generics — le "interfacce" di Rust

```rust
// Un trait = un protocollo / ABC. Dice "cosa sai fare".
trait Saluta {
    fn saluta(&self) -> String;
}

impl Saluta for NewPost {
    fn saluta(&self) -> String { format!("Post: {}", self.title) }
}

// Generics: Json<T> funziona per QUALSIASI T serializzabile.
// Come TypeVar / Generic[T] in Python, ma controllato a compile time.
```

In Laravel: `Json<T>`, `Valid<T>`, `BelongsTo<User>` sono tutti generics. Non devi capirli a fondo: sappi che `Json<User>` = "risposta JSON che contiene uno User".

## 0.6 async/await e Tokio

FastAPI è già async: stesso modello mentale.

```rust
// Python: async def index(): users = await db.fetch(...)
// Rust: identico, ma devi dire chi è il runtime (Tokio, via Laravel/Axum).

pub async fn index() -> laravel::Result<Json<Vec<User>>> {
    let users = User::all().await?; // .await = sospendi senza bloccare il thread
    Ok(Json(users))
}
```

Regola: **quasi tutto in Laravel è `async`**. Se dimentichi `.await`, il compilatore ti dice `expected value, found future`. Aggiungi `.await?` e vai.

## 0.7 Cargo in 1 minuto (il pip + venv di Rust)

```bash
# Cargo.toml = requirements.txt + pyproject.toml
# Cargo.lock  = poetry.lock (non toccarlo a mano)

cargo run              # compila + esegui (debug)
cargo run --release    # build ottimizzata (produzione)
cargo test             # lancia i test
```

In Laravel Rust non lanci `cargo` direttamente ogni volta: usi il **CLI `laravel`** che compila per te (`laravel dev`, `laravel migrate`, `laravel route:list`...).

## 0.8 Il prelude: l'import magico

```rust
use laravel::prelude::*; // importa Router, Json, redirect!, Valid, ecc.
use crate::models::User; // `crate` = il tuo progetto (libreria `app`)
```

Se vedi un tipo non trovato, nel 90% dei casi manca un `use`. Copia dagli esempi dei docs.

---

# 1. Installazione e primo progetto

## 1.1 Cosa installare

Laravel Rust è costruito su **Axum + Tokio** (async solido: pochi thread, migliaia di connessioni concorrenti). Ti serve:

- **Rust ≥ 1.99** via [rustup](https://sh.rustup.rs): `curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh`
- **Node.js LTS** (frontend Inertia/React/Vue + Tailwind + Vite Plus)
- **Git**
- **PostgreSQL** per default (consigliato: stessa DB in dev e prod). Alternative: SQLite/MySQL cambiando feature in `Cargo.toml`.

## 1.2 CLI Laravel e scaffolding

```bash
# macOS/Linux
curl -fsSL https://laravel.com/install.sh | sh
# Windows (PowerShell)
# powershell -ExecutionPolicy Bypass -c "irm https://laravel.com/install.ps1 | iex"

# Chiudi e riapri il terminale, poi:
laravel --version        # deve dire "Laravel CLI"
laravel new example-app # scegli "Rust" (oppure --rust per gli script)
cd example-app
```

Cosa ottieni: app compilabile subito, con Inertia + React + TypeScript + Tailwind, chiave `APP_KEY` già generata in `.env`, frontend installato.

> Se hai anche Herd o il vecchio installer PHP, controlla `which -a laravel`: deve vincere `~/.laravel/bin/laravel`.

## 1.3 Database e migrazioni

Default: PostgreSQL `postgres://laravel:password@localhost/laravel`.

```bash
# .env
DB_CONNECTION=postgres
DATABASE_URL=postgres://laravel:password@localhost/laravel

laravel migrate   # crea tabelle users, sessions, jobs. Crea il DB se manca.
```

SQLite (prototipi veloci):

```toml
# Cargo.toml: sostituisci database-postgres con database-sqlite
# su laravel-rust
```

```bash
# .env
DB_CONNECTION=sqlite
DATABASE_URL=sqlite://storage/app/database.sqlite?mode=rwc
laravel migrate
```

## 1.4 Avvio e comandi quotidiani

```bash
laravel dev          # app + queue worker + Vite Plus (hot reload)
# -> http://127.0.0.1:8000

laravel route:list   # elenca le route
laravel list         # tutti i comandi dell'app
npm run check        # format + lint + tipi frontend
npm run build        # build frontend prod
cargo run --release  # run prod senza Vite
```

Il file `.env` **non si committa**. Tieni aggiornato `.env.example` con placeholder per il team.

---

# 2. Anatomia del progetto

## 2.1 Directory structure (mappa FastAPI → Laravel)

| FastAPI (tu) | Laravel Rust | Nota |
|---|---|---|
| `main.py` + `APIRouter` | `src/app.rs` + `src/routes/*.rs` | Registrazione centrale |
| `dependencies.py` / `Depends` | `src/http/handlers/` + estrattori | Argomenti = dipendenze |
| `models.py` (SQLAlchemy) | `src/models/` | Uno file per modello, `#[model]` |
| `schemas.py` (Pydantic) | struct `#[laravel::input]` | Validazione integrata |
| `alembic/` | `database/migrations/` | Compilate nel binario |
| `core/config.py` | `src/config/` + `.env` | Tipizzato, errore = compile error |
| `templates/` + `static/` | `resources/` + `public/` | Inertia o Blade-like |
| `tests/` | `tests/` | Helper HTTP integrati |

Albero essenziale:

```text
Cargo.toml               # nome progetto, feature DB (postgres/sqlite/mysql)
.env / .env.example      # segreti e URL (non committare .env)
src/app.rs               # bootstrap: routing, guard, middleware globali
src/routes/web.rs        # rotte HTML (sessione + CSRF)
src/routes/api.rs        # rotte API, prefisso /api automatico
src/http/handlers/       # un modulo per risorsa (users.rs, posts.rs...)
src/http/middleware/     # i tuoi middleware
src/models/              # User.rs, Post.rs...
src/config/              # config tipizzate
database/migrations/     # schema versionato
resources/js/pages/      # pagine Inertia (Welcome.tsx, Error.tsx...)
resources/views/         # viste HTML root (app.html...)
storage/ tests/ public/
```

Tieni `[lib] name = "app"`: tutto si importa come `app::models::User`.

## 2.2 Configuration: `.env` + `src/config/`

```bash
# .env
APP_NAME="La mia app"
APP_ENV=local              # local in dev, production sui server
APP_DEBUG=true             # in prod: false!
APP_KEY=base64:...         # generata da `laravel new`, cifra cookie/sessioni
MAIL_FROM_NAME="${APP_NAME} Support"
DATABASE_URL='postgres://app:secret@localhost/app'  # single quotes se c'è $
```

```rust
// src/config/*.rs = struct tipizzate. Se sbagli nome campo -> non compila.
// Leggi con helper config, non con std::env sparso.
```

Regole: variabili del server vincono su `.env`. In prod `APP_ENV=production`, `APP_DEBUG=false` (altrimenti gli errori mostrano stack trace a chiunque).

## 2.3 Request lifecycle, Container, Context (in 10 righe)

1. Request → **middleware globali** → gruppo `web`/`api` → route → middleware di route → **handler**.
2. L'handler chiede solo ciò che serve (modello, `Valid<Input>`, servizio): è **dependency injection tramite argomenti**, come `Depends` ma senza decoratori runtime — tutto risolto a compile time.
3. Ritorna `impl IntoResponse`: Laravel serializza (stringa, `Json`, `Redirect`, `Page` Inertia, file, stream).
4. Se ritorni `Err`, Laravel renderizza errore/pagina 404/validazione automaticamente.

**Container** = dove registri servizi/singleton. **Context** = dati scoped alla richiesta (utente, tenant). Non devi configurarli subito: sappi che esistono quando dovrai condividere un client HTTP o il tenant corrente.

---

# 3. Routing: l'indice del tuo sito

File: `src/routes/web.rs` (HTML) e `src/routes/api.rs` (API, prefisso `/api`).

```rust
use laravel::prelude::*;
use crate::http::handlers::users;

// Chiusura veloce per pagine semplici (come @app.get in FastAPI):
pub fn routes(route: &mut Router) {
    route.get("/greeting", async || "Hello World");

    // La maggior parte delle rotte punta a un handler dedicato:
    route.get("/users", users::index);
    route.get("/users/{user}", users::show); // {user} = model binding!
    route.post("/users", users::store);
}
```

Registrazione in `src/app.rs`:

```rust
Application::configure()
    .with_routing(|routing, _| {
        routing
            .web(routes::web::routes)   // sessione + cookie cifrati + CSRF
            .api(routes::api::routes)   // stateless, prefisso /api
            .health("/up");            // per load balancer / monitoring
    })
```

## 3.1 Parametri, vincoli, model binding

```rust
// /users/42 -> cerca User id=42, se manca 404 senza che l'handler giri:
pub async fn show(user: User) -> Page { /* ... */ }
route.get("/users/{user}", users::show);

// Parametri opzionali / vincoli si dichiarano sulla rotta (vedi docs routing).
// Per annidati: /users/{user}/posts/{post} -> Laravel verifica che post appartenga a user.
```

È l'equivalente di `user: User = Depends(get_user)` ma gratis e tipizzato.

## 3.2 Gruppi, prefissi, resource routes

```rust
// Prefisso + middleware su un gruppo:
route.prefix("/admin").middleware(auth).group(|route| {
    route.get("/stats", stats::index);
});

// CRUD convenzionale in una riga (come un router DRF/FastAPI generato):
// index, show, store, update, destroy...
route.resource("posts", posts::controller);
// Solo alcune azioni, o nested nel modulo padre, o "single" (profilo):
// route.resource("posts", ...).only(["index", "show"])
```

Comandi utili: `laravel route:list`, fallback route per 404 custom, redirect route per alias, `route!(posts::show, &post)?` per generare URL dall'handler (niente stringhe hardcodate).

---

# 4. Handler: dove vive la logica (il tuo `def` FastAPI)

Mettili in `src/http/handlers/<risorsa>.rs`, dichiara il modulo in `mod.rs`. **Ogni handler è `async fn`, prende estrattori e ritorna una risposta.**

```rust
// src/http/handlers/posts.rs
use laravel::inertia::{self, Page, props};
use laravel::model::create;
use laravel::prelude::*;
use crate::models::Post;

// Input validato: come Pydantic + Depends(Validate) in un colpo solo.
#[laravel::input(fills = Post)]
#[validate(authenticated)]          // richiede login, altrimenti redirect
pub struct NewPost {
    #[validate(required, max_length(255))]
    pub title: String,
    #[validate(required)]
    pub body: String,
}

pub async fn index() -> laravel::Result<Page> {
    let posts = Post::all().await?;
    Ok(inertia::render("Posts/Index", props! { posts }))
}

pub async fn show(post: Post) -> Page {
    inertia::render("Posts/Show", props! { post })
}

pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect> {
    let post = create!(Post { ..input }).await?;
    Ok(redirect!(show, &post)) // redirect alla show del post creato
}
```

Confronto mentale:

```python
# FastAPI
@app.post("/posts")
async def store(data: NewPost, user: User = Depends(get_current_user)):
    post = await Post.create(**data.dict())
    return RedirectResponse(post.url)
```

```rust
// Laravel Rust: tipi al posto di Depends, macro al posto di boilerplate
pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect>
```

Se la funzione **non** ha argomenti validi come estrattori, non è un handler (errore chiaro in compilazione). Se vuoi riusare logica, scrivi normali `async fn` helper e chiamale dagli handler.

---

# 5. Request, Validation, Response

## 5.1 Request: tutto arriva come argomento

Non esiste `request.form()` sparso: dichiari ciò che ti serve.

- `post: Post` → model binding da `{post}`.
- `Valid(input): Valid<NewPost>` → body validato (se invalido: back al form con errori, o 422 in API).
- `Json<T>`, query struct, `Request` grezza, header, file upload, servizi dal container.

## 5.2 Validation con attributi (addio validator manuali)

```rust
#[laravel::input(fills = Post)]
pub struct NewPost {
    #[validate(required, max_length(255))]
    pub title: String,
    #[validate(required, email)]   // email, min_length, confirmed, unique, ecc.
    pub email: String,
}
```

Regole comuni: `required`, `max_length`, `min_length`, `email`, `authenticated`, `confirmed`, `unique`. L'errore torna al form con `old input + errors`, o JSON 422 in API. Vedi docs Validation per la lista completa.

## 5.3 Response: ritorna quasi qualsiasi cosa

Ogni handler ritorna `impl IntoResponse`. Laravel pensa a status/headers/body.

```rust
route.get("/", async || "Hello World"); // text/plain

#[derive(Serialize)]
pub struct Health { pub status: &'static str, pub version: &'static str }

pub async fn health() -> Json<Health> {
    Json(Health { status: "ok", version: "1.0.0" })
}

// Redirect, Inertia Page, View HTML, file download, stream / SSE:
// Ok(redirect!(show, &post))
// Ok(inertia::render("Posts/Index", props!{ posts }))
// File::download(path), risposte streamed per SSE / JSON streaming
```

Status/headers/cookie custom con builder dedicati. Per API: `Json` + codici `(StatusCode::CREATED, Json(post))`. Per web: `Redirect` + flashed session data (`with("success", ...)`).

---

# 6. Middleware: i filtri prima dell'handler

Come i middleware Starlette/FastAPI, ma come `async fn` con attributo.

```rust
// src/http/middleware/ensure_token.rs
use laravel::http::{Next, Request, Response, middleware};

#[middleware]
pub async fn ensure_token_is_valid(request: Request, next: Next) -> laravel::Result<Response> {
    if request.header("x-api-token") != Some("my-secret-token") {
        laravel::abort!(403);
    }
    Ok(next.run(request).await) // passa al prossimo strato/handler
}
```

Registrazione:

```rust
// Globale (tutte le richieste), su gruppo (web/api), o su singole rotte/gruppi:
route.middleware(ensure_token_is_valid).group(|route| {
    route.get("/admin", admin::index);
});
```

Default inclusi: sessione, cookie cifrati, CSRF, trust proxy/hosts, security headers, body-size limit, timeout, rate limiting, cache headers. Puoi anche montare layer Tower. Gruppi `web` e `api` preconfigurati: `web` = sessione+CSRF, `api` = stateless.

---

# 7. Database: Query Builder, Schema, Migrazioni

## 7.1 Query Builder fluente e tipizzato

Stesse query su Postgres/MySQL/SQLite. I modelli usano lo stesso builder.

```rust
use laravel::db::{self, col};
use laravel::prelude::*;

#[derive(db::FromRow, Serialize)]
struct UserRow { id: i64, name: String, email: String }

pub async fn index() -> laravel::Result<Json<Vec<UserRow>>> {
    let users: Vec<UserRow> = db::table("users")
        .filter(col("active").eq(true) & col("votes").gt(100))
        .order_by(col("created_at").desc())
        .limit(10)
        .get()
        .await?;
    Ok(Json(users))
}
```

Select, where (`&` = AND, `|` = OR), `in_list`, range, subquery/`exists`, JSON columns, date, full-text, vector similarity, join, union, raw expressions, insert/upsert, update, delete, transazioni + locking pessimistico, `paginate()`, `chunk()`/streaming per tabelle enormi. Debug con `to_sql()` / query log.

## 7.2 Migrazioni: version control del DB

```bash
laravel make:migration create_posts_table      # deduce tabella da nome
laravel make:migration add_slug_to_posts_table # alter posts
# --create=posts / --table=posts per forzare
laravel migrate          # applica le mancanti (record in tabella migrations)
laravel migrate --help   # status, rebuild, connection, squash, fresh in dev
```

```rust
// database/migrations/xxxx_create_posts_table.rs — inferita da nome:
pub fn migration(schema: &mut Schema) {
    schema.create("posts", |table| {
        table.id();                 // bigint pk
        table.string("title", 255);
        table.text("body").nullable();
        table.timestamps();         // created_at / updated_at
    });
}
```

Le migrazioni **compilano nel binario**: il server prod le esegue senza sorgenti. Mai modificare una migrazione già eseguita in prod: creane una nuova. `squash` per compattare lo storico, seeders per dati iniziali/test.

---

# 8. Modelli: l'ORM (`#[model]`)

Ogni tabella → struct `#[model]` in `src/models/`. Campi = colonne, istanza = riga. Controllo nomi/tipi a compile time.

```rust
// src/models/post.rs
use laravel::model::{BelongsTo, model};
use laravel::time::Timestamp;
use crate::models::User;

#[model]
pub struct Post {
    pub id: i64,
    pub user_id: i64,
    pub title: String,
    pub body: Option<String>,
    #[default] pub votes: i64,
    #[default] pub views: i64,
    pub published_at: Option<Timestamp>,
    pub created_at: Timestamp,
    pub updated_at: Timestamp,

    #[belongs_to]
    pub user: BelongsTo<User>,
}
```

## 8.1 Leggere, creare, aggiornare, cancellare

```rust
let posts = Post::all().await?;
let top = Post::query()
    .filter(Post::votes.gt(100))
    .order_by(Post::created_at.desc())
    .limit(10).get().await?;
let page = Post::query().paginate(20).await?; // + links meta

let post = create!(Post { title: input.title, .. }).await?;
let post = create!(Post { ..input }).await?;   // da fill struct validata

update!(post => { title: "Nuovo" }).await?;
post.increment("views").await?;
post.reload().await?;
post.delete().await?;
```

`find_or_create`, `insert_many`, `replicate`, scopes riusabili, chunk/stream, hook (`before_save`...) ed eventi modello (mutabili/silenziabili in seed/test).

## 8.2 Relazioni

`BelongsTo`, `HasMany`, `HasOne`, `BelongsToMany` (pivot), `Morph*` per polimorfiche. Eager loading per evitare N+1, nested binding validato (`/users/{user}/posts/{post}` garantisce appartenenza).

---

# 9. Sicurezza: Auth, Sessioni, Cifratura

## 9.1 Authentication (session guard + provider)

Nuovo progetto: modello `User` + migration + session guard già registrati. A te restano login/register/logout (pagine e form tuoi).

```rust
// src/models/user.rs
use laravel::auth::{Authenticatable, RememberToken};
use laravel::hash::PasswordHash;

#[model]
#[derive(Authenticatable)] // legge id/password/remember_token
pub struct User {
    pub id: i64,
    pub name: String,
    pub email: String,
    pub email_verified_at: Option<Timestamp>,
    #[serde(skip)] pub password: PasswordHash,
    #[serde(skip)] pub remember_token: Option<RememberToken>,
    pub created_at: Timestamp,
    pub updated_at: Timestamp,
}
```

Login/logout essenziali:

```rust
// attempt(email, password): verifica hash + crea sessione + remember cookie
Auth::attempt(&email, &password).await?;
// Auth::user().await -> Option<User>; Auth::login(&user).await; Auth::logout().await;
```

Proteggi rotte con `#[validate(authenticated)]` o middleware `auth`, ospiti con `guest`. Throttling login, "remember me", logout altri dispositivi, cambio password, email verification, reset password, social login (Google/GitHub/Microsoft) nei docs dedicati. Per API token: request guard custom.

## 9.2 Authorization, Session, Cookie, CSRF, Hashing

- **Authorization:** policy/gate: `#[validate(can("update", post))]` o check in handler. Separa "chi sei" (auth) da "cosa puoi fare".
- **Session/Cookie:** gruppo `web` = sessione + cookie cifrati via `APP_KEY`. Flash data per messaggi dopo redirect. Mai mettere segreti in cookie non cifrati.
- **CSRF:** attivo su `web`. Form → token hidden; API stateless → nessun CSRF ma autenticazione via token.
- **Hashing/Encryption:** `PasswordHash` (argon/bcrypt) mai in chiaro, mai serializzato (`#[serde(skip)]`). Encrypted cast per colonne sensibili, rotazione `APP_KEY` con guida dedicata.

---

# 10. Frontend: Inertia, Views, Template

Default: **Inertia + React + TS + Tailwind + Vite Plus**. L'handler ritorna una `Page`, React renderizza senza API separata.

```rust
Ok(inertia::render("Posts/Index", props! { posts, user }))
```

```tsx
// resources/js/pages/Posts/Index.tsx
export default function Index({ posts }: { posts: Post[] }) { /* ... */ }
```

- `Error.tsx` = pagine errore. `app.html` = documento root.
- SSR: `INERTIA_SSR=true` + `npm run build:ssr` + `node bootstrap/ssr/app.js`.
- **Views/Templates:** per HTML senza SPA: viste in `resources/views`, layout/partial, head metadata per pagina/gruppo.

Regola crash: se fai **API pura**, usa `src/routes/api.rs` + `Json`. Se fai **prodotto web**, usa `web.rs` + Inertia e dimentica il doppio lavoro frontend/backend separati.

---

# 11. Digging deeper (sintesi operativa)

Tutto ciò che in FastAPI faresti con Celery/Redis/APScheduler, qui è integrato.

- **Cache:** `Cache::get/set/remember`, driver memory (dev) / Redis (prod). Cache headers HTTP su rotte.
- **Queue/Job:** dispatch async, retry/backoff, code multiple, worker incluso in `laravel dev`. Per email, resize immagini, webhook.
- **Eventi/Listener:** `event(new OrderPlaced(...))`, listener in `src/events`. Per disaccoppiare (notifica + fattura + analytics).
- **Console/Schedule:** comandi `make:command`, schedulati come cron in codice (`schedule每周...` → vedi docs Task Scheduling). `laravel list` li mostra.
- **Mail/Notifiche/Slack/SMS:** Mailable con template, code integrate, driver SMTP/log in dev. Notifiche multi-canale (mail + DB + Slack).
- **Storage:** `Storage::put/get/url`, driver locale/S3-compatibile. Upload validati come input.
- **HTTP Client:** client async con retry/timeout/pool per chiamare API esterne (come `httpx`).
- **Rate limiting:** per IP/utente/route, con headers `Retry-After`.
- **Broadcast/WebSocket:** eventi realtime verso frontend (come socket.io ma integrato), hosting gestito su Laravel Cloud.
- **Workflow/Task/Processi:** orchestrazione long-running, task concorrenti (`join!`-style), processi OS sandboxed.
- **Feature flag/Lottery/Date/String:** utility per rollout graduale, esperimenti, date (`Timestamp`) e stringhe.

Approfondisci solo quando serve: Cache + Queue + Mail coprono il 90% delle app reali.

---

# 12. Testing, Errori, Log

```rust
// tests/ — helper HTTP integrati, DB transazionale/fresh, fake per queue/mail:
#[tokio::test]
async fn crea_post() {
    let app = TestApp::new().await;
    let user = User::factory().create().await;
    let res = app.post("/posts", &json!({ "title": "Ciao", "body": "..." }))
        .acting_as(&user).await;
    res.assert_redirect();
    assert!(Post::query().filter(...).exists().await);
}
```

- Usa **factory + seeder** per dati test, **fake** per non spedire mail/job veri.
- **Error handling:** `laravel::Result`, `abort!(404)`, pagine errore custom in `Error.tsx`. Con `APP_DEBUG=true` vedi route + cause in browser (solo dev!).
- **Logging/Tracing:** log strutturati per livello, tracing distribuito per seguire una request tra handler → DB → queue.

---

# 13. Deploy in produzione

```bash
npm run build        # asset frontend
cargo run --release  # prova locale in release
```

Checklist pre-deploy:

1. `APP_ENV=production`, `APP_DEBUG=false`.
2. `DATABASE_URL` e segreti come env del server (non `.env` committato).
3. `laravel migrate` in release (o al boot del container).
4. Health check su `/up` (cambia path in `src/app.rs` se serve).
5. Log + monitoring + backup DB.

**Laravel Cloud** (consigliata dai docs): deploy da git, autoscaling + scale-to-zero, preview per PR, MySQL/Postgres/Valkey gestiti, code worker e WebSocket gestiti, object storage. Alternative: qualsiasi VPS/container con binario Rust + `DATABASE_URL` + reverse proxy.

---

# Appendice A — Cheat-sheet FastAPI → Laravel Rust

| Voglio... | FastAPI | Laravel Rust |
|---|---|---|
| Rotta GET | `@app.get("/x")` | `route.get("/x", handler)` in `src/routes/*.rs` |
| Body validato | `data: Schema (Pydantic)` | `Valid(input): Valid<Schema>` + `#[validate(...)]` |
| Dipendenza/utente | `Depends(get_user)` | argomento `user: User` / `#[validate(authenticated)]` |
| JSON | `return {...}` | `Ok(Json(valore))` |
| 404 se manca | `HTTPException(404)` | model binding automatico o `abort!(404)` |
| DB | SQLAlchemy / SQLModel | `db::table()` o `Model::query()` + `create!/update!` |
| Migrazioni | Alembic | `laravel make:migration` + `laravel migrate` |
| Auth | OAuth2/JWT manuale | session guard + `Auth::attempt` / request guard per API |
| Background | Celery | Queue/Job integrati (`laravel dev` include worker) |
| Schedulati | APScheduler/cron | Task Scheduling integrato |
| Test API | TestClient | `TestApp` + `assert_*` |
| Config | `pydantic-settings` | `.env` + `src/config/` tipizzato |

---

# Appendice B — Errori tipici del pythonista (e fix in 1 riga)

1. **`cannot borrow as mutable`** → manca `mut` sulla variabile. Aggiungi `let mut`.
2. **`value moved here`** → hai passato ownership. Usa `&valore` o `.clone()`.
3. **`expected Future, found value`** → manca `.await`. Aggiungi `.await?`.
4. **`? cannot be used`** → la funzione non ritorna `Result`. Cambia in `-> laravel::Result<T>`.
5. **Tipo non trovato** → manca `use laravel::prelude::*;` o `use crate::models::X;`.
6. **Handler non registrato** → dimenticato `pub mod xxx;` in `handlers/mod.rs` o rotta in `routes/*.rs`.
7. **422/redirect a sorpresa** → validazione fallita: controlla `#[validate(...)]` e old input.
8. **CSRF 419 su form** → manca token CSRF, o rotta API messa in `web.rs`.
9. **Migrazione non gira** → hai modificato file già eseguito: creane una nuova, non editare.

---

# Cosa studiare dopo (ordine consigliato)

1. Routing → Handler → Validation → Response (cuore quotidiano).
2. Query Builder → Migrazioni → Modelli/Relazioni.
3. Auth → Session/Cookie/CSRF.
4. Queue → Mail → Cache → Schedule.
5. Testing → Deploy.

> Docs ufficiali (inglese, completi): [https://laravel.com/rust/docs](https://laravel.com/rust/docs) — versione 0.x beta, possibili breaking change prima di 1.0.
