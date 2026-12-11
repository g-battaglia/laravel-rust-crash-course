---
title: "Capitolo 07 — Middleware, sessione, cookie, CSRF e limiti"
book: "Laravel Rust Crash Course"
lang: it
---

# Capitolo 07 — Middleware, sessione, cookie, CSRF e limiti

> **Obiettivo:** filtrare le richieste prima degli handler e gestire lo stato
> del browser senza buchi di sicurezza.
> **Alla fine saprai:** scrivere middleware, usarli globalmente o per rotta,
> leggere sessione e cookie, proteggere i form e limitare il traffico.

In FastAPI metti la logica trasversale nei middleware ASGI o nelle dipendenze
con `yield`. Qui i middleware sono `async fn` marcate con attributo, che
ricevono richiesta e `next` e decidono se far proseguire o rispondere subito.

---

## 7.1 Scrivere un middleware

```rust
// src/http/middleware/ensure_token_is_valid.rs
use laravel::http::{Next, Request, Response, middleware};

// Un middleware riceve la richiesta e il passaggio al resto dell'app.
// Ritorna la risposta altrui oppure una propria (qui: 403 secco).
#[middleware]
pub async fn ensure_token_is_valid(
    request: Request,
    next: Next,
) -> laravel::Result<Response> {
    // Confronto del token su header dedicato, come una API key.
    if request.header("x-api-token") != Some("my-secret-token") {
        laravel::abort!(403);
    }

    // La richiesta prosegue: rotta, altri middleware, handler.
    Ok(next.run(request).await)
}
```

```rust
// src/http/middleware/mod.rs: registrazione del modulo.
pub mod ensure_token_is_valid;
```

Il corpo segue sempre lo stesso scheletro: leggi qualcosa dalla richiesta,
decidi, e o interrompi con risposta immediata o chiami `next.run(request)`.
Dopo `next.run` puoi anche modificare la risposta in uscita (aggiungere un
header, misurare il tempo, registrare un log).

```rust
// Esempio: misurare la durata e aggiungerla in un header di risposta.
#[middleware]
pub async fn timed(request: Request, next: Next) -> laravel::Result<Response> {
    let start = std::time::Instant::now(); // orologio monotono, non wall clock
    let mut response = next.run(request).await; // il resto dell'app gira qui
    response.headers_mut().insert(
        "x-response-time",
        format!("{}ms", start.elapsed().as_millis()).parse().unwrap(),
    );
    Ok(response)
}
```

---

## 7.2 Dove si applica: globale, gruppo, singola rotta

```rust
// src/app.rs: middleware per TUTTE le richieste (proxy fidati, header sicuri...).
Application::configure()
    .with_middleware(|m| {
        m.global(timed); // il tuo
        m.trust_proxies(["10.0.0.0/8"]); // X-Forwarded-* fidati dietro LB
    })
    .with_routing(/* ... */)
```

```rust
// Su un gruppo di rotte: tutte le admin dietro auth.
route.middleware(auth).group(|route| {
    route.get("/stats", admin::stats);
    route.delete("/users/{user}", admin::destroy_user);
});

// Su una rotta sola: webhook con firma del provider.
route.post("/stripe", webhooks::stripe).middleware(verify_stripe_signature);
```

L'ordine di esecuzione segue l'ordine di registrazione dall'esterno verso
l'interno: globale, poi gruppo, poi rotta, poi handler. In uscita l'ordine si
inverte, come cipolla. Quando un middleware interrompe (redirect al login,
403, 429), quelli più interni non girano proprio.

Per escludere un middleware globale da poche rotte (sonde, webhook che non
mandano CSRF), si dichiara l'esclusione sulla rotta invece di duplicare i
gruppi. `laravel route:list` mostra la colonna middleware: leggila quando una
rotta si comporta diversamente dal previsto.

---

## 7.3 Middleware con parametri

Alcuni middleware cambiano comportamento in base a dove sono montati. Il
parametro si passa al momento dell'applicazione:

```rust
// Solo certi ruoli su certe sezioni: admin pieno qui, editor limitato là.
route.middleware(role("admin")).group(|route| {
    route.get("/billing", admin::billing);
});
route.middleware(role("editor")).group(|route| {
    route.get("/articles", articles::index);
});
```

```rust
// Definizione: il primo argomento dichiara il parametro.
#[middleware]
pub async fn role(
    request: Request,
    next: Next,
    role: String, // arriva dalla registrazione sulla rotta
) -> laravel::Result<Response> {
    let user = request.user().await?;
    if !user.has_role(&role) {
        laravel::abort!(403);
    }
    Ok(next.run(request).await)
}
```

---

## 7.4 I gruppi web e api e i default del framework

Le rotte `web` girano nel gruppo `web`: sessione avviata, cookie cifrati,
protezione CSRF, vecchia input e flash disponibili. Le rotte `api` girano nel
gruppo `api`: niente sessione, niente CSRF, risposte JSON. La tabella aiuta
a non mescolare:

| Aspetto | `web` | `api` |
|---|---|---|
| Sessione | sì | no |
| Cookie cifrati | sì | no |
| CSRF | richiesto su scritture | no |
| Prefisso | nessuno | `/api` |
| Errori di validazione | redirect al form | 422 JSON |
| Login | redirect alla login | 401 JSON |

I default includono anche proxy fidati, host fidati, header di sicurezza,
limite di dimensione del body e timeout. Si personalizzano in `src/app.rs`
senza riscriverli: si cambiano i valori, non la lista.

---

## 7.5 Sessione: memoria del browser tra una richiesta e l'altra

HTTP non ricorda niente; la sessione è il cassetto lato server indicizzato
da un cookie. Sulle rotte web è già avviata quando l'handler gira.

```rust
// Scrittura: carrello, filtri, flash message dopo redirect.
pub async fn add_to_cart(session: Session, product: Product) -> Redirect {
    session.push("cart", product.id); // accoda senza rileggere tutto
    redirect!(back).with("success", "Aggiunto al carrello!")
}

// Lettura: il template mostra il flash una volta sola, poi sparisce.
pub async fn cart(session: Session) -> Page {
    let ids: Vec<i64> = session.get("cart").unwrap_or_default();
    // ...
}
```

Il driver di default adatto allo sviluppo tiene le sessioni in tabella del
database (creata dalle migrazioni di base); in produzione con più istanze
serve un backend condiviso (Redis o database), altrimenti il login vale solo
sul server che l'ha emesso. La durata si configura in `src/config/session.rs`:
troppo lunga espone a furti di sessione, troppo corta slogga gli utenti a
metà compilazione di un form lungo.

---

## 7.6 Cookie: quelli cifrati e quelli in chiaro

```rust
// Lettura di una preferenza non sensibile (tema chiaro/scuro).
pub async fn home(request: Request) -> Page {
    let theme = request.cookie("theme").unwrap_or("light");
    // ...
}

// Scrittura: preferenze in chiaro, dati sensibili mai nei cookie.
pub async fn set_theme() -> impl IntoResponse {
    Cookie::make("theme", "dark").weeks(4) // scadenza lunga, contenuto innocuo
}
```

Sulle rotte web i cookie dell'app sono cifrati con `APP_KEY`: manometterli
invalida il contenuto invece di avvelenare la sessione. Se ruoti `APP_KEY`
segui la guida di rotazione, altrimenti tutti i cookie e le sessioni esistenti
diventano illeggibili in un colpo solo. I cookie di analytics o terze parti
restano fuori dalla cifratura e vanno dichiarati nel banner del consenso.

---

## 7.7 CSRF: perché i form web non funzionano senza token

Il CSRF sfrutta il browser dell'utente loggato: un sito malevolo fa inviare
un form al tuo dominio e il cookie di sessione parte da solo. La difesa è un
token per sessione che solo le tue pagine conoscono.

```html
<!-- Ogni form di scrittura sulle rotte web lo include. Senza, 419. -->
<form method="POST" action="/posts">
  <input type="hidden" name="_token" value="{{ csrf_token() }}" />
  <input name="title" />
  <button>Salva</button>
</form>
```

```javascript
// Le chiamate fetch dalle pagine Inertia lo inviano in header.
fetch("/posts", {
  method: "POST",
  headers: { "X-CSRF-TOKEN": document.querySelector('meta[name="csrf"]').content },
  body: JSON.stringify(data),
});
```

L'errore 419 quasi sempre significa una di tre cose: token dimenticato nel
form, sessione scaduta tra apertura e invio, oppure rotta messa per sbaglio
nel gruppo web quando doveva stare nelle API (o viceversa). I webhook di
provider esterni non mandano il tuo token: quelle rotte vanno nel gruppo
neutro con verifica di firma propria, come nel §4.1.

---

## 7.8 Limiti: body, timeout, rate limiting, cache HTTP

Quattro manopole proteggono l'app dal traffico anomalo e da quello legittimo
ma eccessivo:

```rust
// Dimensione massima del body: contro upload giganti accidentali o dolosi.
m.limit_body(8 * 1024 * 1024); // 8 MB, da alzare solo sulle rotte di upload

// Rate limiting: 60 richieste al minuto per IP sulle API pubbliche...
route.middleware(throttle(60, "minute")).group(|route| {
    route.get("/posts", posts::index);
});

// ...e più stretto sul login, contro i tentativi a dizionario.
route.middleware(throttle(5, "minute")).group(|route| {
    route.post("/login", auth::login);
});
```

Chi supera il limite riceve 429 con header `Retry-After`: il client serio
aspetta e riprova, quello malevolo spreca tempo. Le risposte cacheabili
(guide, listini, pagine pubbliche) usano header di cache così CDN e browser
le servono senza toccare l'app. I layer Tower si montano sotto i middleware
per compressione, tracing e concorrenza, senza cambiare gli handler.

---

## 7.9 L'ordine conta: leggere la cipolla

Quando due middleware toccano la stessa richiesta, conta chi gira per primo.
L'autenticazione va prima dell'autorizzazione (inutile controllare i permessi
di chi non si sa chi sia), i limiti di traffico prima del lavoro costoso
(inutile validare un body enorme da un IP già oltre soglia), la misura dei
tempi all'esterno di tutto (altrimenti misura solo una parte).

```rust
// Ordine di registrazione = ordine di esecuzione in ingresso.
m.global(timed); // 1. misura tutto, gira per primo e finisce per ultimo
m.global(limit_body); // 2. scarta subito i body eccessivi
// gruppo web: sessione e CSRF prima delle scelte dell'app
// rotta: auth, poi throttle stretto, poi handler
```

Quando una rotta si comporta in modo strano (redirect doppio, header mancante,
429 mai visto), `laravel route:list` mostra la pila nell'ordine reale. Leggila
dall'alto verso il basso per l'ingresso e al contrario per l'uscita: il punto
dove il comportamento cambia è quasi sempre un middleware fuori posto o
dimenticato.



> Il capitolo successivo scende al database: query builder fluente, schema,
> migrazioni che viaggiano nel binario e dati iniziali con i seeder.
