---
title: "Capitolo 04 — Routing: l'indice dell'applicazione"
book: "Laravel Rust Crash Course"
lang: it
---

# Capitolo 04 — Routing: l'indice dell'applicazione

> **Obiettivo:** esporre pagine ed endpoint con rotte leggibili, parametri tipizzati
> e URL generati dagli handler invece che scritti a mano.
> **Alla fine saprai:** usare i due file di rotte, parametri e model binding, gruppi,
> risorse convenzionali, redirect, fallback e health check.

Un file di rotte è una funzione che riceve un `Router` e dichiara coppie
metodo più URI più codice da eseguire. Tenerlo corto è una scelta di leggibilità:
l'elenco degli indirizzi resta in un posto, la logica sta negli handler.

---

## 4.1 Le due famiglie di rotte: `web` e `api`

```rust
// src/app.rs: qui decidi quali file esistono e come si comportano.
// La sintassi smontata pezzo per pezzo sta nel §3.4: builder, closure,
// trattino basso e funzioni passate senza parentesi.
Application::configure()
    .with_routing(|routing, _| {
        routing
            .web(routes::web::routes) // HTML: sessione, cookie cifrati, CSRF
            .api(routes::api::routes) // API: stateless, prefisso /api automatico
            .health("/up"); // 200 per load balancer e monitoring
    })
```

```rust
// src/routes/web.rs: pagine e form del browser.
use laravel::prelude::*;
use crate::http::handlers::{pages, posts};

pub fn routes(route: &mut Router) {
    route.get("/", pages::home);
    route.get("/posts", posts::index);
    route.get("/posts/{post}", posts::show);
    route.post("/posts", posts::store);
}
```

```rust
// src/routes/api.rs: endpoint per client, script e servizi esterni.
// "/users" qui sotto risponde su /api/users, senza scriverlo.
use laravel::prelude::*;
use crate::http::handlers::api_users;

pub fn routes(route: &mut Router) {
    route.get("/users", api_users::index);
    route.post("/users", api_users::store);
}
```

Il prefisso si cambia in un punto solo:

```rust
routing.api(routes::api::routes).api_prefix("/api/v1");
```

E per i casi fuori dalle due famiglie (webhook di Stripe, endpoint di un
partner con firma propria) esiste la registrazione neutra, senza gruppo,
senza sessione e senza prefisso: scegli tu ogni middleware.

```rust
// src/app.rs
.with_routing(|routing, _| {
    routing
        .web(routes::web::routes)
        .api(routes::api::routes)
        .routes(routes::webhooks::routes); // gruppo neutro
})
```

```rust
// src/routes/webhooks.rs
use laravel::prelude::*;
use crate::http::handlers::webhooks;
use crate::http::middleware::verify_stripe_signature;

pub fn routes(route: &mut Router) {
    route.middleware(verify_stripe_signature).group(|route| {
        route.post("/stripe", webhooks::stripe);
    });
}
```

---

## 4.2 Chiusure per le pagine semplici, handler per il resto

```rust
pub fn routes(route: &mut Router) {
    // Una riga per una pagina statica: la chiusura basta.
    route.get("/greeting", async || "Hello World");

    // Appena la pagina tocca il database o un form, punta a un handler.
    route.get("/posts", posts::index);
    route.post("/posts", posts::store);
}
```

La chiusura che prende argomenti riceve estrattori come un handler. Questo
esempio cerca lo user con id 1 su `/users/1` e risponde 404 se non esiste,
senza che tu scriva la query:

```rust
use crate::models::User;

pub fn routes(route: &mut Router) {
    route.get("/users/{user}", async |user: User| user.name);
}
```

Convenzione pratica: chiusure per salute del servizio, redirect e pagine
senza logica; handler per tutto ciò che legge input, interroga il database
o decide risposte diverse.

---

## 4.3 Metodi disponibili e redirect

```rust
route.get("/posts", posts::index); // lettura
route.post("/posts", posts::store); // creazione
route.put("/posts/{post}", posts::update); // sostituzione intera
route.patch("/posts/{post}", posts::patch); // modifica parziale
route.delete("/posts/{post}", posts::destroy); // eliminazione
route.any("/ping", ping::handle); // qualsiasi metodo, per sonde particolari
```

I form HTML conoscono solo GET e POST. Per inviare PUT, PATCH o DELETE da un
form, il campo nascosto `_method` dichiara l'intento e il framework lo rispetta:

```html
<form method="POST" action="/posts/42">
  <input type="hidden" name="_method" value="DELETE" />
  <button>Elimina</button>
</form>
```

I redirect dichiarativi coprono alias e vecchi indirizzi senza handler:

```rust
route.redirect("/vecchio-blog", "/posts"); // 302 di default
route.permanent_redirect("/blog-2019", "/posts"); // 301 per SEO e bookmark
```

---

## 4.4 Parametri: dal segmento di URI al valore pronto

I segmenti tra graffe sono parametri. Il nome nel percorso e il nome
nell'handler devono corrispondere.

```rust
// /posts/42 -> post con id 42; se manca, 404 prima che l'handler giri.
pub async fn show(post: Post) -> Page { /* ... */ }
route.get("/posts/{post}", posts::show);
```

### Parametri opzionali

```rust
// /archive e /archive/2024 funzionano entrambi.
route.get("/archive/{year?}", archive::index);

pub async fn index(year: Option<i64>) -> Page {
    let year = year.unwrap_or(2024);
    // ...
}
```

### Vincoli sul formato

```rust
// Solo anni di quattro cifre: /archive/ciao non matcha e passa oltre.
route.get("/archive/{year}", archive::show).where_number("year");
// Esistono vincoli per numeri, slug, uuid e espressioni personalizzate.
```

### Model binding annidato

```rust
// /users/7/posts/42: il framework verifica che il post 42 appartenga
// allo user 7, altrimenti 404. Niente controlli manuali di appartenenza.
pub async fn show(user: User, post: Post) -> Page { /* ... */ }
route.get("/users/{user}/posts/{post}", posts::show);
```

La chiave di ricerca di default è l'id. Se le URL devono mostrare lo slug
(`/posts/come-cucinare`), il modello dichiara la chiave alternativa in un
punto solo e tutte le rotte la usano.

---

## 4.5 Link senza stringhe: genera gli URL dagli handler

Scrivere `/posts/42` a mano nei template e nei redirect funziona finché non
rinomini una rotta. Il generatore di URL prende l'handler e i parametri e
restituisce l'indirizzo corrente:

```rust
// Nell'handler store, dopo aver creato il post:
Ok(redirect!(show, &post))
// produce /posts/42 (o /posts/come-cucinare se usi gli slug)
```

```rust
// Nei test e nei job, stessa funzione con percorso completo:
let url = route!(posts::show, &post)?; // http://example.com/posts/42
```

Quando cambi URI in `src/routes/`, questi riferimenti restano validi perché
puntano al nome della funzione, non alla stringa. Cerca nel progetto le
stringhe con `/posts/` scritte a mano: sono i punti che si romperanno al
prossimo refactoring.

---

## 4.6 Gruppi: prefisso, middleware e dominio in un punto solo

```rust
// Tutte le rotte admin sotto /admin e dietro autenticazione.
route.prefix("/admin").middleware(auth).group(|route| {
    route.get("/stats", admin::stats);
    route.get("/users", admin::users);
});
```

I gruppi si annidano e si combinano:

```rust
route
    .prefix("/api")
    .middleware(throttle) // limite di richieste per la sezione pubblica
    .group(|route| {
        route.get("/posts", posts::index);
        route.prefix("/admin").middleware(auth).group(|route| {
            route.delete("/posts/{post}", posts::destroy);
        });
    });
```

Il routing per dominio separa aree con host diversi (app principale e
tenant, oppure versione del sito per paese) senza duplicare gli handler.
Gli head metadata per gruppo impostano titolo e tag comuni alle pagine
contenute, utili per SEO delle sezioni statiche.

---

## 4.7 Risorse convenzionali: il CRUD in una riga

Sette azioni con nomi fissi (index, show, store, update, destroy più create
ed edit per i form) si dichiarano così:

```rust
route.resource("posts", posts::controller);
```

Equivale a scrivere le sette rotte a mano, con nomi e verbi già coerenti.
Quando serve solo una parte:

```rust
// Solo lettura pubblica...
route.resource("posts", posts::controller).only(["index", "show"]);

// ...e scrittura altrove, con middleware diverso.
route.middleware(auth).group(|route| {
    route.resource("posts", posts::controller).except(["index", "show"]);
});
```

Le varianti coprono i casi ricorrenti: risorsa annidata nel modulo del padre
(`/users/{user}/posts`), risorsa singola per oggetti unici (il profilo
corrente, `/profile` senza id) e middleware applicato solo ad alcune azioni
(lettura libera, scrittura autenticata).

---

## 4.8 Rotte di servizio: fallback, health, CORS

La fallback cattura tutto ciò che non matcha e mostra una 404 curata invece
della pagina generica:

```rust
route.fallback(pages::not_found);
```

L'health check dichiara a load balancer e monitor che il processo è pronto:

```rust
.health("/up"); // in src/app.rs; cambia percorso se il tuo monitor lo richiede
```

Il CORS decide quali origini possono chiamare le API dal browser. Le rotte
`api` espongono JSON a client esterni, quindi la configurazione dei domini
permessi vive accanto a loro; le rotte `web` non ne hanno bisogno perché il
browser invia i cookie solo al tuo dominio.

Per vedere l'effetto di ogni modifica:

```bash
laravel route:list # tabella di metodo, URI, handler e middleware
```

---

## 4.9 Errori frequenti

1. Rotta registrata nel file sbagliato: una POST JSON in `web.rs` inciampa
   nel CSRF, una pagina con form in `api.rs` perde sessione e cookie.
2. Ordine delle rotte: `/posts/crea` definita dopo `/posts/{post}` non verrà
   mai raggiunta, perché `crea` matcha il parametro. Le rotte statiche vanno
   prima di quelle con parametri sullo stesso prefisso.
3. Handler non importato nel file di rotte o modulo non dichiarato in
   `handlers/mod.rs`: il compilatore lo segnala, basta aggiungere la riga.
4. Dimenticare `.api_prefix` dopo aver versionato le API: i client chiamano
   `/api/users` mentre l'app risponde su `/api/v1/users`.

---



> Il capitolo successivo entra negli handler: come dichiarano ciò di cui hanno
> bisogno con gli argomenti e come una firma di funzione sostituisce buona parte
> delle dipendenze esplicite di FastAPI.
