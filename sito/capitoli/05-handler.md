---
title: "Capitolo 05 — Handler: funzioni che rispondono alle richieste"
book: "Laravel Rust Crash Course"
lang: it
---

# Capitolo 05 — Handler: funzioni che rispondono alle richieste

> **Obiettivo:** scrivere handler che dichiarano input e servizi come argomenti
> e lasciano al framework risoluzione, validazione ed errori.
> **Alla fine saprai:** organizzare i moduli, usare gli estrattori, gestire il
> model binding e collegare ogni rotta all'handler giusto.

In FastAPI la firma di un endpoint è già metà del lavoro: tipi Pydantic per il
body, `Depends` per utente e sessione, `response_model` per l'uscita. L'handler
di Laravel Rust segue la stessa idea con strumenti diversi: una `async fn` i cui
argomenti (estrattori) il framework costruisce dalla richiesta in arrivo.

---

## 5.1 Un modulo di handler, dall'inizio alla fine

```rust
// src/http/handlers/posts.rs
use laravel::inertia::{self, Page, props}; // rendering pagine Inertia
use laravel::model::create; // macro per inserire record
use laravel::prelude::*; // Router, Json, Redirect, Valid, Result...

use crate::models::Post; // il modello del Capitolo 09

// Input del form: i campi portano le regole di validazione.
// `fills = Post` collega i campi alle colonne per create! e update!.
#[laravel::input(fills = Post)]
#[validate(authenticated)] // solo utenti loggati; gli altri vengono reindirizzati
pub struct NewPost {
    #[validate(required, max_length(255))]
    pub title: String,
    #[validate(required)]
    pub body: String,
}

// GET /posts: elenca tutto e renderizza la pagina Index.
pub async fn index() -> laravel::Result<Page> {
    let posts = Post::all().await?;
    Ok(inertia::render("Posts/Index", props! { posts }))
}

// GET /posts/{post}: il parametro diventa un Post già caricato.
// Se l'id non esiste, il framework risponde 404 e qui non si entra.
pub async fn show(post: Post) -> Page {
    inertia::render("Posts/Show", props! { post })
}

// POST /posts: body validato, record creato, redirect alla pagina del post.
pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect> {
    let post = create!(Post { ..input }).await?;
    Ok(redirect!(show, &post))
}
```

```rust
// src/http/handlers/mod.rs: ogni modulo va dichiarato, una riga per file.
pub mod pages;
pub mod posts;
```

```rust
// src/routes/web.rs: le rotte restano un elenco corto di indirizzi.
use laravel::prelude::*;
use crate::http::handlers::posts;

pub fn routes(route: &mut Router) {
    route.get("/posts", posts::index);
    route.get("/posts/{post}", posts::show);
    route.post("/posts", posts::store);
}
```

Il parallelo FastAPI, per fissare le corrispondenze:

```python
# FastAPI
class NewPost(BaseModel):
    title: str = Field(max_length=255)
    body: str

@app.get("/posts")
async def index():
    posts = await Post.all()
    return {"posts": posts}

@app.get("/posts/{post_id}")
async def show(post: Post = Depends(get_post_or_404)):
    return {"post": post}

@app.post("/posts")
async def store(data: NewPost, user: User = Depends(require_login)):
    post = await Post.create(**data.dict())
    return RedirectResponse(post.url)
```

```rust
// Laravel Rust: le tre righe di Depends diventano tipi e attributi.
pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect>
```

---

## 5.2 Gli estrattori: argomenti che il framework riempie

Ogni argomento di un handler è un estrattore: dichiara un bisogno, il framework
lo soddisfa prima di chiamare la funzione. Quelli che userai ogni giorno:

```rust
// Il modello dal segmento {post}: 404 automatico se manca.
pub async fn show(post: Post) -> Page { /* ... */ }

// Il body validato: input invalido = ritorno al form (o 422 in API).
pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect> {
    /* ... */
}

// JSON in ingresso e in uscita per gli endpoint API.
pub async fn api_store(Json(input): Json<NewPost>) -> laravel::Result<Json<Post>> {
    /* ... */
}

// La richiesta grezza, quando serve leggere header o cookie a mano.
use laravel::http::Request;
pub async fn ping(request: Request) -> String {
    request.header("x-request-id").unwrap_or("nessuno").to_string()
}

// Servizi registrati nel container (client HTTP, storage, orologio...).
pub async fn sync(client: HttpClient) -> laravel::Result<Json<Report>> {
    /* ... */
}
```

Gli estrattori si combinano liberamente. L'ordine degli argomenti non conta,
ognuno viene risolto per tipo:

```rust
pub async fn update(
    post: Post, // dal segmento {post}
    Valid(input): Valid<EditPost>, // dal body validato
    client: HttpClient, // dal container
) -> laravel::Result<Redirect> {
    update!(post => { ..input }).await?;
    client.ping_webhook(&post).await?;
    Ok(redirect!(show, &post))
}
```

---

## 5.3 Quando una funzione NON è un handler

Il compilatore accetta come handler solo funzioni le cui firme sono composte
di estrattori validi e ritorni convertibili in risposta. Se una funzione serve
per riuso interno (calcoli, formattazione, query composte), scrivila come
funzione normale e chiamala dagli handler:

```rust
// Helper interno: niente estrattori, niente problemi.
async fn carica_post_con_autore(id: i64) -> laravel::Result<(Post, User)> {
    let post = Post::find(id).await?;
    let autore = post.autore().await?;
    Ok((post, autore))
}

pub async fn show(post: Post) -> laravel::Result<Page> {
    let (post, autore) = carica_post_con_autore(post.id).await?;
    Ok(inertia::render("Posts/Show", props! { post, autore }))
}
```

Segnali che stai forzando una firma non da handler: parametri primitivi senza
provenienza dichiarata (`id: i64` senza binding), troppi argomenti opzionali,
oppure la tentazione di passare la `Request` ovunque per estrarre tutto a mano.
Nel primo caso lega il parametro alla rotta o al query string con il tipo
dedicato; nel terzo, preferisci gli estrattori specifici: il codice resta
leggibile e gli errori restano tipizzati.

---

## 5.4 Model binding: il parametro che arriva già caricato

Dichiarare `post: Post` su una rotta con `{post}` carica il record prima
dell'handler. Il comportamento ai bordi è già deciso:

- Record presente: l'handler riceve l'istanza pronta.
- Record assente: risposta 404, l'handler non gira.
- Più parametri annidati (`{user}` e `{post}`): il framework controlla
  l'appartenenza, come visto nel Capitolo 04.

```rust
// Rotta: route.get("/posts/{post}", posts::show);
// GET /posts/42 -> post 42. GET /posts/99999 -> pagina 404.
pub async fn show(post: Post) -> Page {
    inertia::render("Posts/Show", props! { post })
}
```

Per le chiavi diverse dall'id (slug pubblici come `/posts/come-cucinare`),
il modello dichiara la colonna di ricerca in un punto solo e ogni rotta che
usa `{post}` la adotta. Nelle API che ricevono l'id nel body invece che
nell'URI, usa una query esplicita (`Post::find(id).await?`) e gestisci il
caso assente con `abort!(404)` o con il tipo di errore del dominio.

---

## 5.5 Ritorni: ogni handler descrive la sua risposta

La firma dice al framework cosa costruire. I casi ricorrenti:

```rust
// Testo semplice, per sonde e prototipi.
pub async fn ping() -> String { "pong".into() }

// JSON tipizzato per le API.
pub async fn health() -> Json<Health> { /* ... */ }

// Pagina Inertia per il browser.
pub async fn index() -> laravel::Result<Page> { /* ... */ }

// Redirect dopo scritture (pattern POST-redirect-GET).
pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect> {
    /* ... */
}

// Status esplicito accanto al JSON (201 alla creazione).
pub async fn api_store(Json(input): Json<NewPost>)
    -> laravel::Result<(StatusCode, Json<Post>)> {
    let post = create!(Post { ..input }).await?;
    Ok((StatusCode::CREATED, Json(post)))
}
```

Tutti i ritorni che possono fallire usano `laravel::Result`: l'operatore `?`
propaga l'errore e il framework lo rende come pagina di errore, JSON di errore
o redirect, secondo il tipo di rotta. Il capitolo successivo dettaglia ogni
formato di risposta, compresi file e stream.

---

## 5.6 Collegare rotte e handler senza perderli di vista

La regola è una sola: la rotta cita la funzione per nome, mai come stringa.

```rust
route.get("/posts", posts::index);
route.get("/posts/{post}", posts::show);
route.post("/posts", posts::store);
```

Da qui derivano tre abitudini che ripagano:

1. Un modulo di handler per risorsa (`posts.rs`, `users.rs`), con nomi di
   funzione uguali in tutto il progetto (`index`, `show`, `store`, `update`,
   `destroy`). Chi apre un file nuovo sa già cosa contiene.
2. Link generati dagli handler (`route!(posts::show, &post)?`,
   `redirect!(show, &post)`): rinominare un URI non rompe chiamate sparse.
3. `laravel route:list` dopo ogni modifica alle rotte, per controllare metodo,
   URI, handler e middleware in una tabella sola.

---

## 5.7 Handler magri: la logica di dominio sta altrove

Un handler sano fa tre cose: riceve input già validato, chiama una o due
operazioni del dominio, sceglie la risposta. Quando servono rami annidati,
calcoli lunghi o chiamate a tre servizi diversi, il posto di quel codice è
in funzioni del dominio sotto `src/domain/` o nei metodi dei modelli, non
nell'handler. Il segnale è la lunghezza: oltre le trenta righe, spezzare
paga quasi sempre.

```rust
// Handler magro: si legge come un indice del comportamento.
pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect> {
    let post = Catalogo::pubblica(input.into()).await?; // logica testabile senza HTTP
    Notifiche::avvisa_redazione(&post).await?; // effetto collaterale esplicito
    Ok(redirect!(show, &post))
}
```

Il vantaggio emerge nei test: `Catalogo::pubblica` si prova senza montare
richieste HTTP, con casi limite chiamati per nome. Gli handler restano
sottili e quasi identici tra loro, il dominio accumula le regole dove si
possono trovare e riusare.



> Il capitolo successivo scende nel dettaglio di ciò che entra ed esce dagli
> handler: richieste, regole di validazione, risposte JSON e redirect, file e stream.
