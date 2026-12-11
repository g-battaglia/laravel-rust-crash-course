---
title: "Capitolo 03 — Anatomia del progetto: struttura, configurazione, lifecycle"
book: "Laravel Rust Crash Course"
lang: it
---

# Capitolo 03 — Anatomia del progetto: struttura, configurazione, lifecycle

> **Obiettivo:** sapere dove mettere ogni pezzo di codice e come la configurazione
> passa da `.env` al resto dell'app.
> **Alla fine saprai:** leggere la directory di un progetto, aggiungere sezioni di
> configurazione, descrivere il percorso di una richiesta e usare container e context.

Quando apri un progetto FastAPI scritto da altri, cerchi `main.py` per capire
dove nasce l'app e poi segui gli import. Qui fai lo stesso partendo da tre punti:
`src/app.rs` (dove l'app si assembla), `src/routes/` (cosa risponde) e `src/config/`
(con quali impostazioni gira).

---

## 3.1 La directory, letta come una mappa

```text
Cargo.toml               nome del progetto, dipendenze, feature del database
build.rs                 ricompila quando aggiungi migrazioni
.env / .env.example      impostazioni locali / modello con placeholder
src/app.rs               assemblaggio: routing, guard, middleware globali
src/routes/web.rs        rotte HTML (sessione e CSRF attivi)
src/routes/api.rs        rotte API (stateless, prefisso /api)
src/http/handlers/       un modulo per risorsa (users.rs, posts.rs...)
src/http/middleware/     i tuoi filtri prima degli handler
src/models/              un file per modello (User.rs, Post.rs...)
src/config/              impostazioni tipizzate lette da .env
database/migrations/     schema versionato, compilato nel binario
database/seeders/       dati iniziali e di test
resources/js/pages/      pagine Inertia (Welcome.tsx, Error.tsx...)
resources/views/         viste HTML, incluso il documento root app.html
public/                  file statici e bundle Vite in public/build/
storage/                 upload, log, file generati
bootstrap/ssr/           bundle SSR costruito con npm run build:ssr
tests/                   test di integrazione e unità
```

Confronto con un progetto FastAPI tipico:

| FastAPI | Laravel Rust | Cosa cambia |
|---|---|---|
| `main.py` | `src/app.rs` | la composizione è tipizzata e controllata in compilazione |
| `routers/` | `src/routes/` + `src/http/handlers/` | le rotte elencano URI, la logica sta negli handler |
| `models.py` | `src/models/` | un file per modello, campi controllati dal compilatore |
| `schemas.py` | struct con `#[laravel::input]` | validazione dichiarata sopra i campi |
| `alembic/` | `database/migrations/` | le migrazioni finiscono dentro il binario |
| `core/config.py` | `src/config/` + `.env` | un refuso nel nome di un'impostazione non compila |
| `templates/` | `resources/views/` + `resources/js/pages/` | viste classiche oppure pagine Inertia |

Due vincoli da ricordare. Il primo: la libreria si chiama sempre `app`
(`[lib] name = "app"` in `Cargo.toml`), quindi nei test e nei binari esterni
importi con `use app::models::User`, mentre dentro `src/` usi `crate::...`.
Il secondo: `target/`, `node_modules/`, `public/build/`, `bootstrap/ssr/` e `.env`
sono ignorati da git. Se mancano dopo un clone, li rigeneri con `npm install`,
`npm run build` e la copia di `.env.example`.

---

## 3.2 Aggiungere il tuo codice senza rompere la mappa

La convenzione è semplice: una risorsa nuova tocca tre posti, sempre gli stessi.

```bash
# Esempio: risorsa "projects"
touch src/http/handlers/projects.rs   # 1. la logica
touch src/models/project.rs           # 2. il modello (se serve persistenza)
touch database/migrations/xxxx_create_projects_table.rs  # via make:migration
```

```rust
// src/http/handlers/mod.rs: registra il modulo, altrimenti resta invisibile.
pub mod posts;
pub mod projects; // aggiungi questa riga
```

```rust
// src/models/mod.rs: stesso principio per i modelli.
pub mod post;
pub mod project; // aggiungi questa riga
```

```rust
// src/routes/web.rs oppure api.rs: esponi gli handler.
use crate::http::handlers::projects;

pub fn routes(route: &mut Router) {
    route.get("/projects", projects::index);
    route.post("/projects", projects::store);
}
```

Se dimentichi uno di questi tre passaggi, il compilatore segnala import
inutilizzati o moduli sconosciuti prima ancora di avviare l'app. In FastAPI
lo stesso errore emergeva al primo test che toccava quella rotta.

---

## 3.3 Il file `.env` e la configurazione tipizzata

Le impostazioni che cambiano tra macchina e server (credenziali del database,
chiavi dei servizi, mittente delle mail) stanno nelle variabili d'ambiente.
In locale il CLI le legge da `.env`; in produzione le imposti nel process
manager o nella piattaforma, e quelle vincono sul file.

```bash
# .env: valori reali, mai committati
APP_NAME="Gestionale Rossi"
APP_ENV=local
APP_DEBUG=true
APP_KEY=base64:AbCdEf...   # generata da `laravel new`, cifra cookie e sessioni
DATABASE_URL=postgres://app:s3cr$t@localhost/gestionale
MAIL_FROM_NAME="${APP_NAME} Support"
```

```bash
# .env.example: stessi nomi, valori fittizi. Questo sì va committato.
APP_NAME="My Application"
APP_ENV=local
APP_DEBUG=true
APP_KEY=
DATABASE_URL=postgres://laravel:password@localhost/laravel
```

Tre regole di sintassi che evitano gli errori più comuni:

1. Virgolette doppie se il valore contiene spazi.
2. `${NOME}` per riusare un'altra variabile.
3. Virgolette singole se il valore contiene `$` (password generate a caso),
   altrimenti il `$` viene interpretato come riferimento.

Quando un'impostazione richiede struttura (una seconda connessione al database,
una lista di host fidati), non resta una stringa in `.env`. Va in un file
sotto `src/config/`, dove ogni campo ha un tipo:

```rust
// src/config/database.rs (forma semplificata a scopo illustrativo)
pub struct DatabaseConfig {
    pub url: String, // letto da DATABASE_URL
    pub max_connections: u32, // default se la variabile manca
}
```

Il vantaggio rispetto a `os.getenv` sparso nel codice: un nome sbagliato
non compila, e tutti i punti che leggono la stessa impostazione vedono lo
stesso tipo. Leggi i valori dai punti di accesso della configurazione invece
di rileggere `std::env` in ogni modulo.

`APP_ENV` merita un paragrafo a parte. Vale `local` sulla tua macchina e
`production` sui server; se manca, l'app si comporta come in produzione.
In produzione imposta sempre `APP_DEBUG=false`: con il debug attivo le pagine
di errore mostrano rotta, cause e frammenti di richiesta a chiunque le apra.

---

## 3.4 Smontiamo `.with_routing(|routing, _| {`

Questa riga compare in `src/app.rs` e assembla metà applicazione, ma al primo
incontro sembra un geroglifico. Smontiamola pezzo per pezzo: sono quattro idee
comuni, scritte in modo compatto.

```rust
// src/app.rs: il punto dove l'app viene assemblata.
Application::configure() // 1. crea un assemblatore vuoto (builder)
    .with_service(HttpClient::with_pool(20)) // 2. registra un servizio condiviso
    .with_middleware(|m| { // 3. configura i middleware globali
        m.trust_proxies(["10.0.0.0/8"]);
    })
    .with_routing(|routing, _| { // 4. dichiara le rotte
        routing
            .web(routes::web::routes) // pagine e form del browser
            .api(routes::api::routes) // endpoint JSON, prefisso /api
            .health("/up"); // rotta di servizio per il monitoraggio
    })
```

**Primo pezzo: il builder.** `Application::configure()` crea un oggetto
incompleto e ogni metodo `with_*` aggiunge un tassello, restituendo
l'assemblatore per la chiamata successiva. È lo stesso schema di quando in
Python configuri un'app riga dopo riga:

```python
# FastAPI: prima crei l'app, poi attacchi pezzi.
app = FastAPI()
app.include_router(web_router)
app.add_middleware(SessionMiddleware, secret_key=...)
```

```rust
// Laravel Rust: la stessa sequenza, scritta come catena.
// Il punto a inizio riga dice "sull'oggetto di prima, chiama quest'altro metodo".
Application::configure()
    .with_service(HttpClient::with_pool(20))
    .with_routing(|routing, _| { /* ... */ })
```

**Secondo pezzo: la closure.** `|routing, _| { ... }` è una funzione anonima
scritta sul posto, come una `lambda` o una `def` passata come argomento. Il
framework la chiamerà più tardi, consegnandole due valori: l'oggetto su cui
registrare le rotte e un secondo parametro che a noi non serve.

```python
# Python: funzione passata a un configuratore.
# `routing` lo riempie il framework, il corpo lo scrivi tu.
def mie_rotte(routing, _extra=None):
    routing.web(web_routes)
    routing.api(api_routes)
```

```rust
// Rust: identico, in forma anonima tra |...| e le graffe.
.with_routing(|routing, _| {
    routing
        .web(routes::web::routes)
        .api(routes::api::routes);
})
```

**Terzo pezzo: il trattino basso.** Il framework chiama la tua closure con DUE
argomenti, quindi devi dichiararne due: con uno solo non compila, perché il
numero non torna. `_` occupa il secondo posto e dice "esiste ma lo ignoro di
proposito", senza far scattare l'avviso di parametro inutilizzato. Lo ritroverai
ovunque: valori scartati con `let _ = ...`, secondi elementi di coppie che non
servono.

Quel secondo valore non è riempitivo: è la configurazione dell'app (le
impostazioni lette da `.env` e `src/config/`). Finché registri le rotte sempre
uguali, `_` basta. Il giorno in cui la registrazione dipende dall'ambiente, dai
un nome al parametro e usalo:

```rust
.with_routing(|routing, config| {
    routing.web(routes::web::routes).api(routes::api::routes);
    if config.app.debug {
        routing.routes(routes::debug::routes); // rotte di debug solo in locale
    }
})
```

Lo stesso schema vale per gli altri `with_*`: anche `.with_middleware` riceve
la configurazione come secondo argomento, per attivare middleware solo in certi
ambienti con un semplice `if`.

**Quarto pezzo: la funzione passata senza parentesi.** `routes::web::routes`
è scritta senza `()` perché non la stiamo chiamando: stiamo consegnando la
funzione stessa al metodo `.web()`, che la chiamerà al momento giusto con il
`Router` pronto. In Python faresti la stessa cosa passando `web_routes`
senza parentesi a `include_router`.

Mettendo tutto insieme, la riga dice: "configura l'app; per le rotte, prendi
questo oggetto `routing` e registra su di lui le rotte web, quelle api e
l'health check". Una volta letta così, ogni altro `with_*` si legge da solo:
`with_service` registra costruzioni, `with_middleware` registra filtri, sempre
con lo stesso schema oggetto-più-funzione.

## 3.5 Il viaggio di una richiesta, passo per passo

Prendi `POST /posts` con un form valido e un utente loggato. Succede questo:

```text
1. Tokio accetta la connessione (un thread tra pochi gestisce migliaia di richieste)
2. Middleware globali (trust proxy, security headers, limiti di body e timeout)
3. Gruppo web o api (sessione e CSRF per web, niente stato per api)
4. Router Axum: cerca il metodo + URI corrispondente
5. Middleware della rotta (es. auth: senza login, redirect prima dell'handler)
6. Risoluzione degli argomenti: model binding, input validato, servizi
7. L'handler gira e ritorna qualcosa che implementa IntoResponse
8. La risposta risale i middleware (cookie cifrati, header di cache)
9. Log e tracing registrano durata, rotta ed esito
```

Se un passaggio fallisce, i successivi non girano. La validazione fallita
rimanda al form con errori e input precedente, il model binding mancante
produce 404, l'handler che ritorna `Err` produce la pagina di errore.
Niente di tutto questo richiede `try/except` negli handler: il tipo
`laravel::Result` trasporta l'errore e il framework lo rende da solo.

Il parallelo FastAPI aiuta a fissare le differenze:

```python
# FastAPI: l'ordine è decoratorico e si legge dal basso verso l'alto
@app.post("/posts")                        # 4. rotta
async def store(
    data: NewPost,                         # 6. body validato da Pydantic
    user: User = Depends(require_login),   # 5. dipendenza = auth
):
    ...
```

```rust
// Laravel Rust: la rotta elenca l'handler, l'handler dichiara il resto
route.post("/posts", posts::store); // 4. rotta in src/routes/web.rs

#[validate(authenticated)] // 5. auth dichiarata sopra l'input
pub struct NewPost { /* ... */ } // 6. campi con regole di validazione

pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect> {
    // 7. solo la logica: tutto il resto è già risolto
}
```

---

## 3.6 Service container: dove vivono i servizi condivisi

Il container registra come costruire i servizi che l'app riusa: client HTTP
con pool di connessioni, client di storage, gateway di pagamento, orologio
per i test. Lo popoli in `src/app.rs` durante la configurazione e poi gli
handler lo ricevono come argomento, senza globali e senza import circolari.

```rust
// src/app.rs (forma semplificata)
Application::configure()
    .with_service(HttpClient::with_pool(20)) // registrato una volta...
    .with_routing(|routing, _| {
        routing.web(routes::web::routes).api(routes::api::routes);
    })
```

```rust
// ...e ricevuto dove serve, come parametro:
pub async fn sync(client: HttpClient) -> laravel::Result<Json<Report>> {
    let report = client.get("https://partner.example.com/status").await?;
    Ok(Json(report))
}
```

Se hai usato `Depends` con `lru_cache` o `yield` in FastAPI, l'idea è la
stessa: un posto solo costruisce la risorsa, ogni endpoint la dichiara.
La differenza è che qui la risoluzione avviene a compile time, quindi un
servizio registrato male blocca la build invece di fallire alla prima chiamata.

---

## 3.7 Il context: dati legati alla singola richiesta

Il container contiene servizi che vivono quanto l'app. Il context contiene dati
che vivono quanto **una** richiesta: utente autenticato, tenant corrente,
id di correlazione per i log, lingua preferita.

```rust
// Lettura tipica dentro un handler (forma semplificata):
pub async fn dashboard(ctx: Context) -> laravel::Result<Page> {
    let user = ctx.user().await?; // caricato una volta per richiesta, riusato ovunque
    let tenant = ctx.tenant()?; // impostato da un middleware a monte
    Ok(inertia::render("Dashboard", props! { user, tenant }))
}
```

Il middleware che risolve il tenant da dominio o header scrive nel context;
handler, policy di autorizzazione e query lo leggono senza passarlo a mano
di funzione in funzione. È l'equivalente di `request.state` in Starlette,
ma tipizzato: se provi a leggere un tenant dove non è stato impostato, lo
scopri compilando, non leggendo i log di produzione.

---

## 3.8 Il prelude e le macro: il vocabolario condiviso

```rust
use laravel::prelude::*; // Router, Json, Valid, redirect!, props!, Serialize...
```

Il prelude raccoglie i nomi che compaiono in quasi ogni file. Senza di esso
ogni handler inizierebbe con cinque righe di import; con esso, i nomi comuni
sono disponibili ovunque. Quando il compilatore dice `cannot find type X`,
la prima cosa da controllare resta un `use` mancante per il nome specifico
(`crate::models::...`, `laravel::inertia::...`).

Le voci con `#[...]` sopra struct e funzioni e quelle con `!` (`create!`,
`update!`, `abort!`, `route!`) sono macro: generano codice ripetitivo al tuo
posto. Non serve saperle scrivere. Serve riconoscere tre famiglie:

1. `#[model]`, `#[laravel::input]` — descrivono dati (colonne, campi validati).
2. `#[validate(...)]`, `#[middleware]` — dichiarano comportamento (regole, filtri).
3. `create!`, `update!`, `redirect!`, `props!` — costruiscono valori in una riga.

---



> Il capitolo successivo apre le rotte nel dettaglio: metodi, parametri,
> gruppi, risorse convenzionali e generazione degli URL senza stringhe scritte a mano.
