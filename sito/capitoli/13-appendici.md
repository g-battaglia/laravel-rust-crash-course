---
title: "Appendici — Cheat-sheet FastAPI contro Laravel e errori tipici"
book: "Laravel Rust Crash Course"
lang: it
---

# Appendici — Cheat-sheet e errori tipici

> Due strumenti da tenere aperti mentre codici: la tabella di conversione
> FastAPI contro Laravel e il catalogo degli errori che ogni pythonista
> incontra nelle prime settimane di Rust.

---

## A. Rotte ed endpoint

| Voglio... | FastAPI | Laravel Rust |
|---|---|---|
| Rotta GET semplice | `@app.get("/x")` | `route.get("/x", handler)` in `src/routes/*.rs` |
| Router separato | `APIRouter(prefix="/v1")` | secondo file in `src/routes/` + `api_prefix("/api/v1")` |
| Parametro tipizzato | `def show(id: int)` | `route.get("/posts/{post}", ...)` + argomento `post: Post` |
| 404 se manca | `HTTPException(404)` | model binding automatico |
| URL da codice | `url_path_for("show", ...)` | `route!(posts::show, &post)?` |
| Redirect | `RedirectResponse(url)` | `redirect!(show, &post)` |
| Gruppo con middleware | `dependencies=[Depends(...)]` | `route.middleware(auth).group(...)` |
| CRUD convenzionale | router generato a mano | `route.resource("posts", posts::controller)` |
| Webhook senza sessione | router senza dipendenze | `.routes(...)` neutro + firma propria |

## B. Input, validazione, dipendenze

| Voglio... | FastAPI | Laravel Rust |
|---|---|---|
| Body validato | `data: Schema (BaseModel)` | `Valid(input): Valid<Schema>` + `#[validate(...)]` |
| Campo opzionale | `Optional[str] = None` | `Option<String>` |
| Email, lunghezze | `EmailStr, Field(max_length=..)` | `#[validate(email, max_length(255))]` |
| Errore di validazione API | 422 automatico | 422 automatico sulle rotte `api` |
| Errore di validazione web | da gestire a mano | ritorno al form con errori e old input |
| Utente corrente | `Depends(get_current_user)` | argomento `user: CurrentUser` o `Auth::user()` |
| Richiedere login | `Depends(require_login)` | `#[validate(authenticated)]` o middleware `auth` |
| Servizio condiviso | `Depends(get_client)` | argomento tipizzato dal container |
| Query string | parametri nella firma | struct con `Query<Filtri>` |

## C. Risposte

| Voglio... | FastAPI | Laravel Rust |
|---|---|---|
| JSON | `return {...}` / `response_model=` | `Ok(Json(valore))`, tipo `Json<T>` |
| Status custom | `status_code=201` | tupla `(StatusCode::CREATED, Json(post))` |
| Pagina HTML | `TemplateResponse` | `inertia::render("Posts/Index", props! {...})` |
| File download | `FileResponse` | `File::download(path)` |
| Stream / SSE | `StreamingResponse` | `JsonStream` / `EventStream` |
| 204 vuoto | `Response(status_code=204)` | `StatusCode::NO_CONTENT` |
| Errore HTTP | `raise HTTPException(403)` | `laravel::abort!(403)` |

## D. Database e modelli

| Voglio... | FastAPI + SQLAlchemy | Laravel Rust |
|---|---|---|
| Query fluente | `select(...).where(...)` | `db::table("x").filter(col("y").eq(..))` |
| AND / OR | `and_(...)`, `or_(...)` | `&`, `|` tra filtri |
| ORM | classi mapped | struct con `#[model]` in `src/models/` |
| Tutte le righe | `session.scalars(...).all()` | `Post::all().await?` |
| Per id | `session.get(Post, id)` | `Post::find(id).await?` |
| Filtro tipizzato | `Post.title == "x"` | `Post::title.eq("x")` |
| Creare | `session.add(Post(...))` | `create!(Post { ... }).await?` |
| Aggiornare | assegnazione + commit | `update!(post => {...}).await?` |
| Migrazioni | `alembic revision/migrate` | `laravel make:migration` + `laravel migrate` |
| Seed | script o fixture | `laravel db:seed` + factory |
| Transazione | `session.begin()` | `db::transaction(\|tx\| ...)` |
| Paginazione | `limit/offset` a mano | `.paginate(20)` con metadati |

## E. Auth e sicurezza

| Voglio... | FastAPI | Laravel Rust |
|---|---|---|
| Login sessione | session middleware + cookie | `Auth::attempt(&email, &pw).await?` |
| Utente corrente | `request.state` / Depends | `Auth::user().await` |
| Proteggere rotta | `Depends(require_login)` | middleware `auth` / `#[validate(authenticated)]` |
| Permessi per azione | controlli a mano | policy + `authorize!(update, &post)?` |
| Hash password | `passlib / bcrypt` | `PasswordHash::new(&pw)?`, confronto nel guard |
| Reset password | flusso a mano | token + form guidati dai docs |
| OAuth social | `authlib` a mano | provider configurati + callback |
| CSRF | middleware a parte | integrato nel gruppo `web` + token nei form |
| Rate limit login | `slowapi` o nginx | `middleware(throttle(5, "minute"))` |

## F. Background, schedulazioni, realtime

| Voglio... | FastAPI | Laravel Rust |
|---|---|---|
| Task async | Celery + Redis/RabbitMQ | job con `dispatch()`, worker incluso |
| Retry | configurazione Celery | backoff integrato nel job |
| Cron | APScheduler / cron OS | `schedule.daily("02:00", Task)` in codice |
| Eventi dominio | segnali o bus a mano | `event(...)` + listener in `src/events/` |
| Cache | `redis-py` a mano | `Cache::remember(...)` con driver intercambiabile |
| Mail | `fastapi-mail` / SMTP | `Mail::to(..).send/queue(..)` con mailable |
| WebSocket push | `websockets` / socket.io | broadcast + WebSocket gestiti |
| Test HTTP | `TestClient` | `TestApp` + `assert_redirect`, `acting_as` |

## G. Tipi: dizionario tascabile

| Python | Rust | Nota |
|---|---|---|
| `list[User]` | `Vec<User>` | lista redimensionabile |
| `dict[str, int]` | `HashMap<String, i64>` | mappa hash |
| `User \| None` | `Option<User>` | presente o assente |
| `tuple[int, str]` | `(i64, String)` | coppia tipizzata |
| `str`, `int`, `float`, `bool` | `String`/`&str`, `i64`, `f64`, `bool` | interi con dimensione esplicita |
| `datetime` | `Timestamp` | date del framework |
| `raise ValueError` | `Err(...)` + `?` | errori come valori |
| `try/except` | `match` / `?` / `map_err` | gestione esplicita |
| `None` | `None` (dentro Option) | ma il tipo lo dichiara |
| `Any` / `dict` libero | `serde_json::Value` | JSON non tipizzato, da evitare dove possibile |

---

## H. Catalogo degli errori tipici (con correzione)

1. `cannot borrow as mutable` — manca `mut` sulla variabile.
   Correggi dichiarando `let mut x` invece di `let x`.

2. `value moved here` / `borrow of moved value` — hai passato ownership e poi
   riusato la variabile. Presta con `&valore` o duplica con `.clone()`.

3. `expected value, found future` — manca `.await`. Aggiungi `.await` (e `?`
   se la future ritorna Result).

4. `the ? operator can only be used` — la funzione non ritorna Result.
   Cambia il ritorno in `laravel::Result<T>`.

5. `cannot find type X in this scope` — manca un import. Aggiungi
   `use laravel::prelude::*;` o `use crate::models::X;`.

6. `no function or associated item named ...` — stai chiamando un metodo che
   non esiste su quel tipo. Controlla il modello e gli import delle relazioni.

7. `mismatched types: expected X, found Y` — avvolgimento mancante o doppio.
   Rileggi la firma da destra: spesso manca `Ok(...)`, `Json(...)` o `Some(...)`.

8. `future cannot be sent between threads` — un valore non thread-safe attraversa
   un `.await`. Evita `Rc`/`RefCell` nel codice async, preferisci `Arc`/`Mutex`.

9. Handler registrato ma rotta 404 — modulo non dichiarato in `handlers/mod.rs`
   o file di rotte non montato in `src/app.rs`. Aggiungi la riga mancante.

10. 422 o redirect inatteso su form valido — una regola `#[validate(...)]`
    blocca un campo. Leggi gli errori per campo e correggi regola o input.

11. 419 su form apparentemente corretto — token CSRF assente o sessione scaduta.
    Aggiungi il token; se è una chiamata API, sposta la rotta in `api.rs`.

12. `table does not exist` dopo pull — migrazione non eseguita in locale.
    Lancia `laravel migrate` prima di riprovare.

13. Login che non resta — sessioni su driver locale con più istanze, o cookie
    bloccati (domini diversi, `Secure` in HTTP). Allinea driver e dominio.

14. Compilazione interminabile in CI — cache di `target/` assente o feature di
    database doppie. Una sola feature per driver e cache del registry attiva.

---

## I. Da portare via in una pagina

- Le firme si leggono dall'interno verso l'esterno: `Result` l'errore, `Json`
  il formato, `Vec` la collezione, il modello il dato.
- Le rotte elencano, gli handler decidono, i modelli custodiscono i vincoli.
- Validazione e auth si dichiarano sopra i dati, non dentro la logica.
- Le scritture usano `create!` e `update!`, i contatori `increment` atomico.
- Il lavoro lento va in job, le reazioni in listener, i ritmi in schedule.
- Ogni test parte da DB isolato con factory; niente servizi veri nei test.
- In produzione: `APP_ENV=production`, `APP_DEBUG=false`, migrate al deploy,
  salute su `/up`, backup provati con restore.

---

## J. Progetto riepilogativo: bacheca annunci in un pomeriggio

Per fissare il libro, costruisci una bacheca con registrazione, annunci a
pagamento e moderazione. Ogni passo riusa un capitolo; se ti perdi, la lettera
tra parentesi dice dove rileggere.

```bash
laravel new bacheca --rust # (02) scaffolding con frontend incluso
cd bacheca
laravel make:migration create_listings_table # (08) tabella annunci
laravel migrate # applica e verifica con migrate:status
```

1. Modello `Listing` con titolo, corpo, prezzo, stato enum
   (`Bozza`, `InRevisione`, `Pubblicato`) e `BelongsTo<User>` (09). Lo slug
   si genera in `before_save` così resta coerente anche dai seed.
2. Rotte web per leggere e creare, API per la ricerca con paginazione (04).
   La creazione richiede login via middleware sul gruppo (10).
3. Handler `store` con `Valid<NewListing>`: titolo obbligatorio entro 120
   caratteri, prezzo in range, corpo minimo (05, 06). La policy permette la
   modifica solo all'autore (10).
4. Pagina Inertia con lista e form `useForm` con errori per campo (11). Il
   flash conferma la pubblicazione.
5. Job di moderazione: alla creazione, un controllo automatico + notifica
   Slack ai moderatori per i casi dubbi (11, 12). Cache di un'ora per la home
   con invalidazione alla pubblicazione (12).
6. Seed con 200 annunci su 6 utenti, test sui due lati della policy e sul
   422 con prezzo negativo (08, 12).
7. Deploy di prova con la checklist del Capitolo 12: env di produzione,
   migrate, worker, `/up` monitorato.

Alla fine hai toccato ogni strato senza tutorial esterni: il resto dei progetti
ripete questo scheletro con nomi diversi.

---

## K. Comandi da tenere sotto mano

```bash
laravel --version # diagnosi del CLI, deve nominare Laravel CLI
laravel new nome --rust # scaffolding non interattivo
laravel dev # app + worker + Vite con restart automatico
laravel route:list # metodo, URI, handler e middleware in tabella
laravel list # tutti i comandi dell'app
laravel make:migration nome_descrittivo # migrazione dedotta dal nome
laravel migrate # applica le mancanti; crea il DB se manca
laravel migrate:status # eseguite contro pendenti
laravel make:command Nome # nuovo comando console
npm run check # formattazione, lint e tipi del frontend
npm run check:fix # applica i fix automatici
npm run build # asset di produzione in public/build/
cargo run --release # binario ottimizzato, prova locale della produzione
cargo test # suite completa, con TestApp e factory
```

---

## L. Glossario essenziale (i nomi che tornano sempre)

| Termine | In una riga |
|---|---|
| Crate | pacchetto Rust: la tua app è il crate `app` |
| Modulo | file o cartella con `mod.rs`: organizza il codice per area |
| Macro | codice che genera codice: `create!`, `route!`, `props!` |
| Estrattore | argomento di handler che il framework riempie da solo |
| Model binding | segmento URI convertito in record, con 404 se assente |
| Guard | chi identifica l'utente della richiesta in corso |
| Policy / gate | chi decide se quell'utente può fare quell'azione |
| Seeder / factory | dati di sviluppo e costruttori di record validi per i test |
| Job | unità di lavoro in coda eseguita dal worker |
| Listener | reazione a un evento del dominio |
| Mailable | contenuto e template di una mail |
| SSR | prerender delle pagine Inertia sul server per SEO e primo paint |
| Health check | rotta `/up` per monitor e load balancer |
| Throttle | limite di richieste per tempo, con 429 oltre soglia |
| CSRF token | segreto per form che lega l'invio alla sessione del browser |

---

## M. Messaggi del compilatore: traduzione rapida

| Il compilatore dice | Significa | Fai così |
|---|---|---|
| `cannot find type X` | import mancante | aggiungi lo `use` per `X` |
| `expected value, found future` | manca `.await` | aggiungi `.await` (e `?` se serve) |
| `cannot use ? here` | la funzione non torna Result | cambia il ritorno in `Result` |
| `value borrowed after move` | riusi dopo passaggio di proprietà | presta con `&` o duplica con `.clone()` |
| `cannot borrow as mutable` | variabile non `mut` | dichiara `let mut` |
| `expected X, found Y` | avvolgimento sbagliato | confronta con la firma: manca `Ok`, `Json` o `Some` |
| `no method named ...` | metodo inesistente su quel tipo | controlla modello, trait e import |
| `unused import/variable` | nome importato e mai usato | rimuovi la riga (o usalo davvero) |

## N. Status HTTP: cosa ritornare e quando

| Situazione | Rotta web | Rotta API |
|---|---|---|
| Lettura ok | 200 + pagina | 200 + JSON |
| Creazione ok | 302 alla risorsa | 201 + JSON della risorsa |
| Modifica ok | 302 alla risorsa | 200 + JSON aggiornato |
| Cancellazione ok | 302 alla lista | 204 vuoto |
| Input invalido | 302 al form con errori | 422 + JSON degli errori |
| Non autenticato | 302 al login | 401 + JSON |
| Non autorizzato | 403 pagina | 403 + JSON |
| Record assente | 404 pagina | 404 + JSON |
| Troppo traffico | 429 pagina di attesa | 429 + `Retry-After` |
| Webhook ricevuto | 200/202 | 202 accettato, elaborazione in job |
| Login riuscito | 302 alla destinazione | 200 + token |
| Logout | 302 alla home | 204 vuoto |

Una regola pratica per scegliere: le web seguono il pattern POST-redirect-GET
così il refresh non ripete l'azione, le API rispondono con la risorsa perché il
client decide da solo cosa mostrare. Il 500 resta per gli imprevisti veri: tutto
ciò che prevedi (validazione, permessi, assenze) ha un codice dedicato.

Conservala come segnalibro: ogni volta che un handler esita sul ritorno,
questa tabella risponde in dieci secondi. Se il caso non c'è, quasi sempre è
una variante di una riga esistente, non un codice nuovo da inventare.

E con questo il libro è completo: rileggi il Capitolo 00 ogni volta che una
firma ti confonde e torna alle appendici quando serve la traduzione rapida.
Buon lavoro con Laravel Rust.


> Docs ufficiali (inglesi, versione 0.x beta): <https://laravel.com/rust/docs>.
> Quando questo libro tace un dettaglio, la risposta sta lì.
