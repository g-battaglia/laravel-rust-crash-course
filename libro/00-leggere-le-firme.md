---
title: "Leggere le firme dei tipi"
book: "Laravel Rust Crash Course"
lang: it
---

# Leggere le firme dei tipi

La firma di una funzione descrive i valori che riceve e il tipo di valore che restituisce. In Rust i tipi possono essere annidati: `laravel::Result<Json<Vec<User>>>` si legge partendo da `User`, il tipo più interno.

La funzione restituisce una lista di utenti in formato JSON oppure un errore. Ecco come appare in un handler, cioè la funzione chiamata quando arriva una richiesta HTTP.

```rust
pub async fn index() -> laravel::Result<Json<Vec<User>>> {
    let users = User::all().await?;
    Ok(Json(users))
}
```

Nel corpo della funzione, `User::all()` rappresenta una lettura asincrona dal database. Il suffisso `.await` attende che la lettura termini; il successivo `?` controlla se è riuscita. Sono due operazioni distinte. Se il database tarda a rispondere, l'handler può essere sospeso mentre il runtime gestisce altre richieste.

Il suo equivalente FastAPI sarebbe:

```python
@app.get("/users", response_model=list[User])
async def index() -> list[User]:
    users = await User.all()  # se la query fallisce, FastAPI gestisce l'errore
    return users
```

Il resto del capitolo smonta la firma pezzo per pezzo, con il paragone Python
sempre accanto.

---

## 1. Leggere i tipi annidati

```text
laravel :: Result < Json < Vec < User > > >
   |        |         |       |     |
   |        |         |       |     +-- il dato: uno User (il tuo modello)
   |        |         |       +-------- Vec = lista (come list in Python)
   |        |         +---------------- Json = "impacchettato come JSON"
   |        +-------------------------- Result = "oppure un errore"
   +----------------------------------- dove vivono questi nomi (il crate laravel)
```

Regola pratica per leggere qualsiasi tipo Rust:

> **Parti dal nome più interno e procedi verso l'esterno, traducendo ogni
> livello con "di" / "dentro".**
>
> `Json<Vec<User>>` = "un Json **di** una lista **di** User".
> `Result<Json<Vec<User>>>` = "un Result che contiene un Json di una lista di User,
> **oppure** un errore".

In Python con i generics moderni diresti la stessa cosa così:

```python
# Python 3.9+: list[User] = "una lista di User"
# Rust:         Vec<User>  = "una lista di User"  (stessa idea, parentesi diverse)

def index() -> list[User]: ...
# Rust:
#   fn index() -> Json<Vec<User>>
```

Le uniche due differenze vere sono:

1. Rust usa `<>` dove Python usa `[]` → `Vec<User>` ≈ `list[User]`.
2. Rust ti obbliga a dichiarare anche l'errore (`Result<...>`), mentre in
   Python l'eccezione è implicita (può sempre uscire un `raise` non dichiarato).

---

## 2. `::` e i percorsi dei moduli

In Python scrivi:

```python
import laravel  # immaginario
laravel.Result  # attributo/classe dentro il modulo laravel
from app.models import User
```

In Rust il separatore di percorso è `::` (doppio due-punti) invece del punto:

```rust
laravel::Result // "il tipo Result definito nel crate laravel"
laravel::prelude::* // "tutto ciò che sta dentro laravel::prelude"
app::models::User // "User dentro models dentro il crate app"
crate::models::User // come sopra, ma `crate` = "il crate corrente"
```

Tabella di conversione:

| Python | Rust | Significato |
|---|---|---|
| `import laravel` | `use laravel::...` | porto nomi nel file corrente |
| `laravel.Result` | `laravel::Result` | nome dentro un modulo/crate |
| `from app.models import User` | `use app::models::User;` | import diretto di un tipo |
| `from .models import User` | `use crate::models::User;` | import dal progetto corrente |
| `from laravel.prelude import *` (analogia) | `use laravel::prelude::*;` | import "tutto il kit base" |

Quindi `laravel::Result<...>` significa solo: *"il `Result` fornito dal
framework Laravel, non quello standard"*. È una comodità: ha già dentro il
tipo di errore giusto per gli handler, così non devi scriverlo ogni volta.

```rust
// Questi due sono imparentati:
let a: std::result::Result<i32, String> = Ok(1); // Result standard, errore libero
let b: laravel::Result<i32> = Ok(1); // Result di Laravel, errore già fissato
//        ^^^^^^^^^^^^^^^^
//        "Result, ma con l'errore del framework già scelto per te"
```

---

## 3. Tipi generici e `<>`

Se hai usato Pydantic o FastAPI moderno, conosci già i generics:

```python
from pydantic import BaseModel

users: list[User]  # "lista DI User" -> User è il PARAMETRO di list
by_id: dict[int, User]  # "dizionario DA int A User"
maybe: User | None  # "uno User oppure niente"
```

Rust scrive la stessa idea con le parentesi angolari:

```rust
let users: Vec<User>; // "lista DI User" (Vec = il `list` di Rust)
let by_id: HashMap<i64, User>; // "mappa DA i64 A User" (come dict)
let maybe: Option<User>; // "uno User oppure niente" (come User | None)
```

`Vec`, `HashMap`, `Option`, `Result`, `Json` sono tutti **contenitori generici**:
il comportamento del contenitore è fisso, il contenuto (`<...>`) lo decidi tu.

```rust
Vec<String> // lista di stringhe
Vec<User> // lista di utenti
Vec<Vec<u8>> // lista di liste di byte (come list[list[int]])
```

---

## 4. `Vec<T>` e le liste

```python
# Python
users: list[User] = await User.all()
```

```rust
// Rust
let users: Vec<User> = User::all().await?;
```

- `Vec` = vettore ridimensionabile, simile a una `list` di Python ma con elementi dello stesso tipo.
- `Vec<User>` = `list[User]`.
- `User::all()` restituisce una `Future`, cioè un valore che rappresenta una lettura asincrona non ancora completata.
- `.await` attende il completamento della lettura e produce un `Result`, nel quale Laravel rappresenta il successo della query o un errore.
- `?` estrae il `Vec<User>` dal caso `Ok`, oppure interrompe la funzione corrente restituendo l'errore. L'operatore è approfondito nella sezione 6.

---

## 5. `Json<T>`

In FastAPI non ci pensi: ritorni un dict o un modello e lui lo serializza:

```python
@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}  # FastAPI -> JSON + header giusto
```

In Rust devi dirlo esplicitamente avvolgendo il valore in `Json(...)`:

```rust
use laravel::prelude::*; // porta dentro Json, Router, Serialize, ...

// Struct qualunque che si possa serializzare:
#[derive(Serialize)]
pub struct Health {
    pub status: &'static str,
    pub version: &'static str,
}

pub async fn health() -> Json<Health> {
    //          ^^^^^^^^^^^^
    // Il tipo di ritorno è Json<Health>; non dichiara un Result.
    Json(Health { status: "ok", version: "1.0.0" })
    //   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    //   costruisco il valore e lo avvolgo in Json (come mettere in una busta)
}
```

### Come leggere `Health` e `&'static str`

`Health` è una `struct`, un tipo di dato composto da campi con nomi e tipi espliciti. Nel nostro esempio contiene `status` e `version`.

- `#[derive(Serialize)]` genera il codice necessario affinché Serde possa serializzare la struct, per esempio in JSON.
- `pub struct Health` rende il tipo accessibile anche al di fuori del modulo in cui è dichiarato, se il percorso del modulo lo consente.
- `pub status: &'static str` dichiara un campo pubblico chiamato `status`. Dopo i due punti trovi il tipo del campo.

Il tipo `&'static str` contiene tre elementi:

- `&` indica un riferimento. Il campo può leggere il testo senza possedere o copiare i suoi caratteri.
- `'static` è una lifetime, ossia un'indicazione sulla durata di validità del riferimento. In questo caso il testo referenziato può rimanere valido per tutta l'esecuzione del programma.
- `str` rappresenta una sequenza di testo UTF-8. Normalmente lo incontri attraverso un riferimento `&str`.

Le stringhe letterali scritte tra virgolette, come `"ok"` e `"1.0.0"`, sono disponibili per l'intera esecuzione. Per questo possono essere assegnate a campi di tipo `&'static str`.

```rust
let stato: &'static str = "ok";
```

Questo non significa che la variabile `stato` o la struct `Health` debbano esistere per tutta la vita del programma: è il testo a cui il riferimento punta che rimane valido.

### Chi possiede cosa nella risposta JSON?

`Health { status: "ok", version: "1.0.0" }` crea un'istanza della struct. Quando la passiamo a `Json(...)`, il contenitore JSON ne acquisisce la proprietà. I campi di `Health` contengono soltanto riferimenti ai caratteri memorizzati nei dati statici del programma.

```text
Json
 └── possiede Health
        ├── status  ──> "ok"     (dati statici)
        └── version ──> "1.0.0"  (dati statici)
```

Dopo che Laravel ha serializzato la risposta e l'istanza `Health` è stata distrutta, le stringhe letterali rimangono disponibili: la struct non ne possedeva la memoria.

Per confrontare questo caso con una risposta che include un valore generato durante l'esecuzione, possiamo aggiungere l'orario corrente:

```rust
use laravel::prelude::*;

#[derive(Serialize)]
pub struct HealthDynamic {
    pub status: String,
    pub time: String,
}

pub async fn health_dynamic() -> Json<HealthDynamic> {
    Json(HealthDynamic {
        status: "ok".to_string(),
        time: laravel::now().timestamp().to_string(),
    })
}
```

`"ok".to_string()` copia il testo della stringa letterale in una nuova `String`. `laravel::now()` restituisce l'ora corrente del framework; `.timestamp().to_string()` converte l'istante in testo (ad esempio `2026-10-05T19:30:00Z`). In Laravel è preferibile utilizzare questo orologio perché i test possono controllarlo, senza introdurre una dipendenza aggiuntiva per le date.

```text
Json
 └── possiede HealthDynamic
        ├── status: String ──> buffer "ok"       (heap)
        └── time: String   ──> buffer timestamp  (heap)
```

In questo secondo esempio `HealthDynamic` possiede le due `String`. Quando viene distrutta dopo la serializzazione, Rust libera anche i loro buffer. Il campo `status` potrebbe rimanere di tipo `&'static str` per evitare un'allocazione superflua: una struct può contenere sia riferimenti statici sia dati posseduti. Il capitolo Rust approfondisce stack, heap, ownership, borrowing e lifetime.

E con la lista di utenti:

```rust
pub async fn index() -> Json<Vec<User>> {
    //                  ^^^^^^^^^^^^^^
    // "rispondo con un JSON che contiene una lista di User"
    let users: Vec<User> = vec![/* ... */];
    Json(users)
}
```

Mappa mentale:

| FastAPI | Laravel Rust |
|---|---|
| `return {...}` / `return model` | `Json(valore)` |
| `response_model=list[User]` | tipo di ritorno `Json<Vec<User>>` |
| `JSONResponse(content=...)` | `Json(...)` + status custom con tuple |

Nota: `Json` è una struct contenitore come le altre. Avvolge un valore e sa convertirsi in risposta HTTP grazie al trait
`IntoResponse` (vedi Capitolo 05). Produrre JSON = avvolgere, leggere JSON
in ingresso = scartare (con `Valid<T>` o `Json<T>` come *parametro*).

---

## 6. `Result<T, E>`

In Python un errore può uscire da qualsiasi punto senza essere dichiarato:

```python
async def index() -> list[User]:
    users = await User.all()  # se il DB è giù: solleva un'eccezione (non si vede dalla firma)
    return users
```

In Rust l'errore fa parte della firma. `Result<T, E>` è un enum con due varianti:

```rust
enum Result<T, E> {
    Ok(T), // successo, contiene un valore di tipo T
    Err(E), // fallimento, contiene un errore di tipo E
}
```

Quindi:

```rust
// "o ti do un Json di lista di User, o ti do un errore di Laravel"
pub async fn index() -> laravel::Result<Json<Vec<User>>>
```

Il parallelo Python più onesto sarebbe:

```python
# Python immaginario con errori espliciti:
async def index() -> Ok[list[User]] | Err[AppError]: ...
```

### `Ok(...)` e `?`

```rust
pub async fn index() -> laravel::Result<Json<Vec<User>>> {
    // User::all().await produce un Result con la lista o l'errore.
    // `?` estrae il valore in caso di Ok; in caso di Err propaga l'errore.
    let users: Vec<User> = User::all().await?;
    //                                          ^
    //                        in Python: users = await User.all()
    //                        (ma qui l'eccezione è propagata in modo visibile)

    // `Ok(...)` significa: "impacchetto il successo".
    Ok(Json(users))
    // ^^^^^^^^^^^^^
    // in Python: `return Json(users)` — qui il `return` di successo
    // si chiama Ok perché esiste anche il canale Err.
}
```

Confronto riga per riga:

```python
# Python
async def index():
    try:
        users = await User.all()
    except DBError as e:
        raise HTTPException(500, "Errore interno") from e
    return users
```

```rust
// Rust: la conversione dell'errore è automatica (trait From),
pub async fn index() -> laravel::Result<Json<Vec<User>>> {
    let users = User::all().await?; // Propaga l'errore se la query fallisce.
    Ok(Json(users)) // <- il return di successo
}
```

---

## 7. `async fn`, `Future` e `.await`

```python
# Python
async def index() -> list[User]: ...
#     ^ nome      ^ tipo di ritorno
```

```rust
// Rust
pub async fn index() -> laravel::Result<Json<Vec<User>>> {
//^^^ ^^^^^ ^^       ^^
// |   |     |        |
// |   |     |        +-- tipo di ritorno (come dopo `->` in Python)
// |   |     +----------- nome funzione (come `def`)
// |   +----------------- async (come `async def`)
// +--------------------- pubblica (importabile da altri moduli, come non avere `_` davanti)
}
```

Senza parametri e senza `Result` (caso più semplice possibile):

```rust
pub async fn health() -> Json<Health> // risposta JSON, senza Result esplicito
```

Con parametri (estrattori, vedi capitolo sugli handler):

```rust
// Il modello arriva dalla rotta; l'handler produce una pagina o un errore.
pub async fn show(user: User) -> laravel::Result<Page>
```

### Cosa restituisce una funzione `async`?

Una funzione ordinaria viene eseguita quando la chiami e restituisce il suo valore. Una funzione dichiarata con `async fn` funziona diversamente: la chiamata costruisce una `Future`, un valore che rappresenta un calcolo da portare a termine. Il tipo scritto dopo `->` indica il risultato finale della `Future`, una volta completata.

```rust
fn numero() -> i32 {
    42
}

async fn numero_async() -> i32 {
    42
}

async fn esempio() {
    let valore = numero();            // i32: 42
    let operazione = numero_async();  // Future, non i32
    let risultato = operazione.await; // i32: 42
}
```

Il corpo di `numero_async` non viene eseguito semplicemente chiamando `numero_async()`: la `Future` deve essere eseguita, per esempio quando una funzione asincrona la attende. Nel caso di Laravel è il runtime Tokio a eseguire la `Future` dell'handler. Non occorre creare un runtime separato in ogni rotta.

### Cosa significa aspettare senza bloccare?

Immagina un handler che invia una query al database. Il processo non conosce ancora il risultato; la risposta potrebbe arrivare fra 100 millisecondi. Con una chiamata bloccante, il thread rimarrebbe occupato ad aspettare. Con un'operazione di I/O asincrona, `.await` permette invece di sospendere l'handler se il risultato non è pronto.

Durante quella sospensione, Tokio può far avanzare altre richieste. Quando il database restituisce i dati, l'handler viene ripreso e prosegue dalla riga successiva. Se il risultato è già disponibile, `.await` prosegue senza sospendere nulla.

```text
Tempo --------------------------------------------------->

Richiesta A: invia query | attende il DB     | riprende
Richiesta B:             | elabora risposta |
```

Dal punto di vista della richiesta A, le istruzioni restano in sequenza: il codice dopo `.await` non viene eseguito finché la query non è terminata. La concorrenza riguarda il lavoro che il runtime può svolgere nel frattempo. Non viene necessariamente creato un nuovo thread per ogni `await`.

### Leggere `.await?` da sinistra a destra

In Rust `.await` è un operatore postfix: si scrive dopo la `Future`, senza parentesi. In Python `await` precede l'espressione. Per capire il suffisso `?`, conviene dividere la riga del nostro handler in tre passaggi:

```rust
let operazione = User::all();
let risultato = operazione.await;
let users: Vec<User> = risultato?;
```

- `operazione` è la `Future` della lettura.
- `risultato` è il `Result` prodotto dopo il completamento della lettura.
- `users` è la lista estratta dal `Result` se la lettura ha avuto successo.

La terza riga termina la funzione corrente se il risultato è `Err`. Il `?` può anche convertire l'errore nel tipo previsto dal risultato della funzione. Separando i tre passaggi si vede che `.await` e `?` non sono un unico operatore. Di solito si scrivono insieme perché il codice non deve conservare la `Future` o il `Result` in variabili intermedie:

```rust
let users: Vec<User> = User::all().await?;
```

Non tutte le funzioni asincrone restituiscono un `Result`. Nell'esempio `numero_async()` basta scrivere `numero_async().await`, perché il risultato finale è un `i32` e non contiene un caso di errore.

---

## 8. Una firma completa

```rust
use laravel::prelude::*; // 1. importo il kit base (Router, Json, Serialize...)
use crate::models::User; // 2. importo il MIO modello User (crate = progetto `app`)

pub async fn index() -> laravel::Result<Json<Vec<User>>> {
//|   |     |          |        |        |     |    |
//|   |     |          |        |        |     |    +-- T = il dato dentro la lista
//|   |     |          |        |        |     +------- Vec<T> = lista di T
//|   |     |          |        |        +------------- Json<T> = T servito come JSON
//|   |     |          |        +---------------------- Result<T> = T oppure errore
//|   |     |          +-------------------------------- crate laravel (il framework)
//|   |     +------------------------------------------- nome dell'handler
//|   +------------------------------------------------- è asincrono (gira su Tokio)
//+----------------------------------------------------- visibile agli altri moduli

    // User::all() produce una Future.
    // .await attende il Result della query.
    // ? estrae la lista oppure restituisce l'errore.
    let users: Vec<User> = User::all().await?;

    // Avvolgo due volte, dall'interno all'esterno:
    //   1. Json(users)  -> "questi utenti, come risposta JSON"
    //   2. Ok(...)      -> "è il caso di successo del Result"
    Ok(Json(users))
}
```

In Python lo stesso flusso è:

```python
async def index():  # tipo di ritorno implicito: "lista utenti o eccezione"
    users = await User.all()  # await + eccezione implicita (= .await? in Rust)
    return JSONResponse(users)  # avvolgi come JSON (= Ok(Json(users)) in Rust)
```

---

## 9. Confronto con Python

Leggile sempre dall'interno all'esterno.

```rust
// 1. Pagina HTML via Inertia, senza fallimenti possibili.
pub async fn show(post: Post) -> Page
// Python: def show(post: Post) -> HTMLPage

// 2. Come sopra, ma può fallire (es. query extra al DB).
pub async fn show(post: Post) -> laravel::Result<Page>
// Python: def show(post: Post) -> HTMLPage  (può sollevare)

// 3. JSON di un singolo utente, con errori possibili. Il nostro caso, al singolare.
pub async fn me(user: User) -> laravel::Result<Json<User>>
// Python: async def me(user: User) -> User  (serializzato JSON)

// 4. Redirect dopo una POST (pattern store -> show).
pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect>
// Python: async def store(data: NewPost = Validated(...)) -> RedirectResponse

// 5. Input validato + JSON in uscita: tipica API REST.
pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Json<Post>>
// Python: async def store(data: NewPost) -> Post  (422 se invalido, come in FastAPI!)

// 6. Opzionale dentro JSON: "l'utente oppure null".
pub async fn owner() -> Json<Option<User>>
// Python: def owner() -> User | None  (serializzato come {...} oppure null)

// 7. Lista dentro Result ma SENZA Json: per riuso interno, non è una risposta HTTP.
async fn carica_tutti() -> laravel::Result<Vec<User>>
// Python: async def carica_tutti() -> list[User]  (funzione helper, non endpoint)
```

Nota il caso 7: `Result<Vec<User>>` senza `Json` non è una risposta HTTP,
è solo "o lista o errore". Lo useresti in una funzione helper chiamata da
un handler che poi avvolge in `Json`. La presenza/assenza di `Json` ti dice
se stai guardando **un endpoint** o **logica interna**.

---

## 10. Errori comuni nelle firme dei tipi

```rust
// ERRORE 1: dimentichi Ok(...)
pub async fn index() -> laravel::Result<Json<Vec<User>>> {
    let users = User::all().await?;
    Json(users) // ERRORE: atteso Result, trovato Json
    // FIX: Ok(Json(users)) — il successo va sempre avvolto in Ok.
}

// ERRORE 2: dimentichi Json(...)
pub async fn index() -> laravel::Result<Json<Vec<User>>> {
    let users = User::all().await?;
    Ok(users) // ERRORE: atteso Json<Vec<User>>, trovato Vec<User>
    // FIX: Ok(Json(users))
}

// ERRORE 3: dimentichi .await
let users = User::all()?; // ERRORE: ? applicato a una Future, non a Result
// FIX: User::all().await?

// ERRORE 4: dimentichi ? e provi a usare il Result come se fosse il valore
let users = User::all().await; // users è Result<Vec<User>, _>, NON Vec<User>!
// users.len() // ERRORE: Result non ha .len()
// FIX: let users = User::all().await?; // ora users È Vec<User>
```

Trucco universale: **leggi l'errore del compilatore da destra verso sinistra**.
Ti dice quasi sempre `expected X, found Y`: la differenza tra X e Y è
esattamente l'avvolgimento che ti manca (`Ok`, `Json`, `.await`, `?`).
