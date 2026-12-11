---
title: "Capitolo 00 — Come leggere `laravel::Result<Json<Vec<User>>>` (guida alla sintassi dei tipi)"
book: "Laravel Rust Crash Course"
lang: it
---

# Capitolo 00 — Come leggere `laravel::Result<Json<Vec<User>>>`

> **Obiettivo:** non spaventarti più davanti alle firme dei tipi Rust.
> **Idea centrale:** quella riga è una frase composta da 4 parole annidate.
> Se la leggi dall'interno verso l'esterno, dice una cosa banalissima in Python:
> *"o restituisco una lista di utenti in JSON, o restituisco un errore"*.

Questa è la firma che vedi più spesso negli handler Laravel:

```rust
pub async fn index() -> laravel::Result<Json<Vec<User>>> {
    let users = User::all().await?;
    Ok(Json(users))
}
```

Il suo equivalente FastAPI sarebbe:

```python
@app.get("/users", response_model=list[User])
async def index() -> list[User]:
    users = await User.all()  # se il DB esplode, FastAPI ritorna 500
    return users
```

Il resto del capitolo smonta la firma pezzo per pezzo, con il paragone Python
sempre accanto.

---

## 1. La frase intera, letta dall'interno verso l'esterno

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

## 2. `laravel::...` — i due punti doppi sono il `.` dei moduli Python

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
| `import laravel.preload as p` | `use laravel::prelude::*;` | import "tutto il kit base" |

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

## 3. `<>` — i generics sono i `[]` di `list[int]` in Python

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

## 4. `Vec<User>` — semplicemente `list[User]`

```python
# Python
users: list[User] = await User.all()
```

```rust
// Rust
let users: Vec<User> = User::all().await?;
```

- `Vec` = vettore redimensionabile = la `list` di Python.
- `Vec<User>` = `list[User]`.
- `User::all()` ritorna proprio un `Vec<User>` (o un errore, da qui il `?`
  di cui parliamo al §6).

---

## 5. `Json<...>` — "impacchetta questo valore come risposta JSON"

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
    // "questo handler risponde SEMPRE con un JSON di Health, mai con errori"
    Json(Health { status: "ok", version: "1.0.0" })
    //   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    //   costruisco il valore e lo avvolgo in Json (come mettere in una busta)
}
```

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

## 6. `Result<...>` — il `try/except` reso visibile nella firma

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

### `Ok(...)` e `?`: i due compagni inseparabili di `Result`

```rust
pub async fn index() -> laravel::Result<Json<Vec<User>>> {
    // User::all() ritorna Result<Vec<User>, _>.
    // `?` significa: "se è Err, esci SUBITO con quell'errore;
    //                 se è Ok, scarta e dammi il valore dentro".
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
        raise HTTPException(500, str(e))  # conversione manuale
    return JSONResponse(users)
```

```rust
// Rust: la conversione dell'errore è automatica (trait From),
pub async fn index() -> laravel::Result<Json<Vec<User>>> {
    let users = User::all().await?; // <- il try/except sta tutto qui dentro
    Ok(Json(users)) // <- il return di successo
}
```

---

## 7. `->` e `async fn`: come `def` / `async def` in Python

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
pub async fn health() -> Json<Health> // "rispondo sempre, non fallisco mai"
```

Con parametri (estrattori, vedi Capitolo 05):

```rust
// "dammi lo User indicato nella rotta e ti rendo una pagina; posso fallire"
pub async fn show(user: User) -> laravel::Result<Page>
```

---

## 8. Anatomia completa, riga per riga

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

    // User::all() -> Future che risolve in Result<Vec<User>, AppError>.
    // .await  = "aspetta senza bloccare il thread" (come await in Python).
    // ?       = "se errore, ritorna subito l'errore al chiamante".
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

## 9. Galleria di firme: traduciamole tutte in Python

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

## 10. Errori tipici di lettura (e come sbloccarti)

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
let users = User::all()?; // ERRORE: expected value, found future
// FIX: User::all().await?

// ERRORE 4: dimentichi ? e provi a usare il Result come se fosse il valore
let users = User::all().await; // users è Result<Vec<User>, _>, NON Vec<User>!
// users.len() // ERRORE: Result non ha .len()
// FIX: let users = User::all().await?; // ora users È Vec<User>
```

Trucco universale: **leggi l'errore del compilatore da destra verso sinistra**.
Ti dice quasi sempre `expected X, found Y`: la differenza tra X e Y è
esattamente l'avvolgimento che ti manca (`Ok`, `Json`, `.await`, `?`).

---



> Ora rileggi il Capitolo 01 con occhi nuovi: ogni `Result`, `Json`, `Vec` e
> `Option` che incontri è una di queste quattro idee. Il resto del libro le
> userà senza più spiegarle.
