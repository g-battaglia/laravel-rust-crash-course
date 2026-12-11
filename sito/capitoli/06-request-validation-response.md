---
title: "Capitolo 06 — Richieste, validazione, risposte"
book: "Laravel Rust Crash Course"
lang: it
---

# Capitolo 06 — Richieste, validazione, risposte

> **Obiettivo:** leggere input in modo tipizzato, validarlo con attributi e
> restituire il formato giusto (JSON, pagina, redirect, file, stream).
> **Alla fine saprai:** scegliere gli estrattori di input, scrivere regole di
> validazione, gestire gli errori di validazione e produrre ogni tipo di risposta.

In FastAPI la validazione vive nei modelli Pydantic e negli errori 422
automatici. Qui vive nelle struct con `#[validate(...)]` e in due esiti già
decisi: ritorno al form per le rotte web, 422 JSON per le API. Questo capitolo
mostra entrambi i lati, ingresso e uscita.

---

## 6.1 Leggere la richiesta: un estrattore per ogni provenienza

La richiesta grezza esiste, ma raramente serve prenderla tutta. Gli estrattori
coprono le provenienze una per una:

```rust
use laravel::http::Request;
use laravel::prelude::*;

// Segmento di URI già convertito e, per i modelli, già caricato.
pub async fn show(post: Post) -> Page { /* ... */ }

// Query string tipizzata: /posts?page=2&tag=rust
#[derive(Deserialize)]
pub struct Filtri {
    pub page: Option<u32>, // assente -> None, presente ma non numero -> 400
    pub tag: Option<String>,
}

pub async fn index(query: Query<Filtri>) -> laravel::Result<Page> {
    let page = query.page.unwrap_or(1);
    // ...
}

// Header o cookie letti a mano, quando la logica è davvero ad hoc.
pub async fn ping(request: Request) -> String {
    request.header("x-request-id").unwrap_or("senza-id").to_string()
}

// Body JSON grezzo (senza validazione) per webhook con firma propria.
pub async fn webhook(Json(payload): Json<serde_json::Value>) -> StatusCode {
    // verifica della firma, poi accodamento...
    StatusCode::ACCEPTED
}
```

Il parallelo con FastAPI è diretto: `Query` corrisponde ai parametri dichiarati
nella firma, `Json<T>` al body Pydantic, `Request` all'oggetto `Request` di
Starlette per i casi particolari. La differenza è che qui ogni provenienza ha
un tipo dedicato invece di mescolarsi nei parametri della funzione.

---

## 6.2 Validazione con attributi: le regole sopra i campi

```rust
// src/http/handlers/posts.rs
#[laravel::input(fills = Post)] // collega i campi alle colonne del modello
pub struct NewPost {
    #[validate(required, max_length(255))]
    pub title: String,

    #[validate(required, min_length(10))]
    pub body: String,

    #[validate(email)]
    pub contact: Option<String>, // opzionale, ma se presente deve essere email
}
```

Le regole più usate, con il corrispondente Pydantic tra parentesi:

```rust
#[validate(required)] // campo obbligatorio (Field(...))
#[validate(max_length(255))] // lunghezza massima (max_length=255)
#[validate(min_length(8))] // lunghezza minima (min_length=8)
#[validate(email)] // formato email (EmailStr)
#[validate(range(min = 1, max = 5))] // intervallo numerico (ge/le)
#[validate(confirmed)] // richiede campo *_confirmation uguale
#[validate(unique(table = "users", column = "email"))] // unicità nel DB
#[validate(authenticated)] // sulla struct: richiede login (Depends(require_login))
#[validate(can("update", post))] // sulla struct: autorizzazione (vedi Capitolo 10)
```

Le regole si compongono separandole con virgole e si applicano dove il dato
nasce: sui campi per il formato, sulla struct per i controlli che coinvolgono
l'utente o il database. `fills = Post` dice alle macro `create!` e `update!`
quali colonne popolare, così input e modello non divergono in silenzio.

---

## 6.3 Cosa succede quando la validazione fallisce

Niente `try/except` da scrivere: l'estrattore `Valid` decide per te.

```rust
pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect> {
    // Se i dati sono invalidi, questa riga non gira proprio.
    let post = create!(Post { ..input }).await?;
    Ok(redirect!(show, &post))
}
```

Sulle rotte **web**, input invalido significa ritorno al form con due cose
pronte: gli errori per campo e i valori appena inviati, così l'utente non
re digita tutto. Nel template gli errori si leggono per nome campo.

Sulle rotte **API**, input invalido significa 422 con JSON degli errori per
campo, lo stesso formato che un client FastAPI si aspetta da Pydantic:

```json
{
  "errors": {
    "title": ["Il campo title è obbligatorio."],
    "contact": ["Deve essere un indirizzo email valido."]
  }
}
```

Per risposte di errore personalizzate (codici del dominio, envelope propria),
si intercetta il risultato della validazione a mano invece di usare `Valid`
e si costruisce la risposta desiderata. Resta l'eccezione, non la norma.

---

## 6.4 Risposte semplici: stringhe, JSON, HTML

```rust
// Testo semplice: content-type text/plain, per sonde e prototipi.
pub fn routes(route: &mut Router) {
    route.get("/", async || "Hello World");
}

// JSON: qualsiasi valore Serialize, con header impostato dal framework.
#[derive(Serialize)]
pub struct Health {
    pub status: &'static str,
    pub version: &'static str,
}

pub async fn health() -> Json<Health> {
    Json(Health { status: "ok", version: "1.0.0" })
}

// Liste e oggetti annidati: basta che tutto sia Serialize.
pub async fn index() -> laravel::Result<Json<Vec<Post>>> {
    Ok(Json(Post::all().await?))
}
```

Per le date usa `Timestamp` del framework invece di stringhe formattate a mano:
serializzazione ISO 8601 coerente e confronti tipizzati nelle query. Per i campi
sensibili del modello (`password`, `remember_token`), l'attributo di skip della
serializzazione evita fughe già a compile time, come nel Capitolo 10.

---

## 6.5 Status code e header espliciti

Quando serve un codice diverso da 200, la tupla stato più corpo lo dichiara:

```rust
use laravel::http::StatusCode;

// Creazione via API: 201 con la risorsa nel body.
pub async fn api_store(Json(input): Json<NewPost>)
    -> laravel::Result<(StatusCode, Json<Post>)> {
    let post = create!(Post { ..input }).await?;
    Ok((StatusCode::CREATED, Json(post)))
}

// 204 senza body dopo un'eliminazione.
pub async fn destroy(post: Post) -> laravel::Result<StatusCode> {
    post.delete().await?;
    Ok(StatusCode::NO_CONTENT)
}
```

Gli header personalizzati (paginazione, rate limit residuo, id di correlazione)
si aggiungono con il builder di risposta. I cookie si impostano con gli helper
dedicati, che li cifrano con `APP_KEY` sulle rotte web: non assemblare mai
header `Set-Cookie` a mano.

---

## 6.6 Redirect: il finale standard delle scritture web

Dopo una POST andata a buon fine, il browser va reindirizzato (pattern
POST-redirect-GET) così il refresh non reinvia il form:

```rust
pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect> {
    let post = create!(Post { ..input }).await?;
    // Alla pagina del post appena creato, URL generato dall'handler show.
    Ok(redirect!(show, &post))
}
```

Varianti d'uso quotidiano:

```rust
// Alla pagina precedente, con messaggio flash leggibile una sola volta.
Ok(redirect!(back).with("success", "Post creato!"))

// Alla pagina che l'utente voleva prima del login (intended).
Ok(redirect!(intended, fallback = dashboard))
```

Il codice di redirect di default è 302. Per i casi in cui metodo e body vanno
conservati si usano 307 e 308; per i cambi permanenti di indirizzo, 301 con le
rotte `permanent_redirect` del Capitolo 04. Nelle API i redirect sono rari:
meglio 201 con la risorsa o 200 con lo stato aggiornato.

---

## 6.7 File: download, visualizzazione e contenuto generato

```rust
// Download di un file esistente nello storage.
pub async fn download(report: Report) -> laravel::Result<FileDownload> {
    Ok(File::download(report.path()).named("report.pdf"))
}

// Visualizzazione inline (PDF nel browser invece che download).
pub async fn preview(report: Report) -> laravel::Result<FileResponse> {
    Ok(File::response(report.path()))
}

// Contenuto generato al volo: CSV di export senza file temporanei.
pub async fn export() -> laravel::Result<Download> {
    let rows = Post::all().await?;
    let mut csv = String::from("id,title,votes\n");
    for p in rows {
        csv.push_str(&format!("{},{},{}\n", p.id, p.title, p.votes));
    }
    Ok(Download::named("posts.csv", csv))
}
```

I percorsi vanno sempre costruiti con gli helper dello storage (Capitolo 11),
mai concatenando input utente: un `../` in un nome file è il classico buco da
path traversal. Per file grandi preferisci le risposte in streaming della
sezione successiva, che non caricano tutto in memoria.

---

## 6.8 Stream: JSON progressivo ed eventi server-sent

Quando la risposta si costruisce nel tempo (export di tabelle enormi, feed di
avanzamento, notifiche live), lo stream invia pezzi senza aspettare la fine:

```rust
// Stream di oggetti JSON, uno per riga: il client li consuma in arrivo.
pub async fn stream_posts() -> impl IntoResponse {
    let stream = Post::query().stream().await?; // cursore sul DB, non tutto in RAM
    Ok(JsonStream::new(stream))
}

// Server-sent events per aggiornamenti live verso il browser.
pub async fn live() -> impl IntoResponse {
    Ok(EventStream::new(ticker()))
}
```

Il client legge con una normale `fetch` o `EventSource` dal frontend. Per
carichi pesanti e fan-out verso molti client, valuta broadcast e WebSocket
del Capitolo 12 invece di tenere uno stream per browser.

---

## 6.9 Risposte personalizzate e test

Se un formato ricorre (envelope `{data, meta}` per tutte le API, PDF con
header fissi), conviene un tipo dedicato che implementa `IntoResponse` una
volta sola invece di ripetere il builder in ogni handler. I test usano gli
helper del Capitolo 12: asserzioni su status, JSON per chiave, redirect di
destinazione e presenza dei flash di sessione.

---



> Il capitolo successivo mette i filtri davanti agli handler: middleware propri,
> gruppi web e api, sessione, cookie, CSRF e limiti di traffico.
