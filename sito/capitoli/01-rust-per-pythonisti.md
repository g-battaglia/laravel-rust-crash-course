---
title: "Rust per chi conosce Python"
book: "Laravel Rust Crash Course"
lang: it
---

# Rust per chi conosce Python

Rust è un linguaggio compilato con tipi statici. Il compilatore verifica i tipi e le regole di accesso alla memoria prima che il programma venga eseguito. Chi conosce Python riconoscerà funzioni, collezioni, generics e `async/await`, ma dovrà imparare a distinguere valori posseduti, riferimenti ed errori espliciti.

Questi concetti ricorrono nelle API di Laravel: una `struct` rappresenta i dati di una richiesta o di un record, `Option<T>` rappresenta un valore assente o presente e `Result<T, E>` distingue il successo dall'errore.

---

## 1.1 Controlli in compilazione

Python controlla i tipi durante l'esecuzione. Gli strumenti come mypy possono anticipare molti errori, ma le annotazioni non cambiano le regole di esecuzione del linguaggio. In Rust il compilatore rifiuta, per esempio, una stringa dove è richiesto un intero o l'accesso al contenuto di un `Option<T>` senza gestire il caso assente.

Il compilatore verifica anche le regole di borrowing: il codice Rust sicuro non può introdurre data race. Questo non elimina gli errori di logica, gli errori del database o gli input HTTP non validi, che vanno ancora gestiti e testati.

---

## 1.2 Variabili, mutabilità e tipi

```rust
// Python:
//   x = 1
//   x = "ciao"   # ok, la variabile cambia tipo

// Rust: ogni variabile ha UN tipo, deciso alla prima assegnazione.
let nome = "Ada"; // tipo inferito: &str (stringa in sola lettura)

// nome = "Grace"; // ERRORE: `nome` non è mutabile

// `mut` abilita la riassegnazione (ma il tipo resta lo stesso):
let mut contatore = 0; // i32 inferito
contatore += 1; // ok
// contatore = "uno"; // ERRORE: tipo diverso

// Annotazione esplicita quando serve (es. API, decimali, interfacce):
let voto: f64 = 9.5;
let attivo: bool = true;
let anni: u32 = 36;
```

### Tipi che userai ogni giorno

```rust
let id: i64 = 42; // intero con segno a 64 bit (id dei modelli)
let prezzo: f64 = 19.99; // float a 64 bit
let nome: String = String::from("Ada"); // stringa posseduta, modificabile
let slug: &str = "ada-lovelace"; // vista su stringa (borrow, vedi dopo)
let attivo: bool = true;
let maybe_email: Option<String> = Some("a@x.it".into());
let tags: Vec<String> = vec!["rust".into(), "laravel".into()];
```

### Differenze chiave rispetto a Python

| Python | Rust | Nota |
|---|---|---|
| `x = 1; x = "s"` | vietato | una variabile = un tipo |
| mutabile di default | immutabile di default | aggiungi `mut` solo dove serve |
| `None` implicito | `Option<T>` esplicito | devi gestire il caso vuoto |
| eccezioni ovunque | `Result<T, E>` esplicito | devi gestire l'errore |

---

## 1.3 Memoria, stringhe, ownership e borrowing

### Memoria del computer: stack, heap e dati statici

Il programma compilato si trova sul disco. Quando il sistema operativo lo esegue, rende disponibili il codice e i dati nella memoria virtuale del processo. Per capire dove vivono le stringhe e che cosa succede quando una variabile esce dal proprio scope, bastano tre concetti:

- **Memoria statica:** area contenente dati che possono restare validi per tutta l'esecuzione del programma, come i caratteri delle stringhe letterali.
- **Stack:** memoria usata principalmente per le chiamate di funzione e le variabili locali di dimensione nota. Lo spazio dello stack riservato a una chiamata viene recuperato quando la funzione termina; i valori trasferiti al chiamante possono invece sopravvivere.
- **Heap:** memoria utilizzata per allocazioni dinamiche, per esempio per una stringa che cresce o una collezione il cui numero di elementi non è noto in compilazione.

Questa distinzione descrive un modello tipico della memoria; il compilatore può spostare o eliminare alcuni dati attraverso le ottimizzazioni.

### Dove vivono le stringhe?

Considera due variabili create con lo stesso testo:

```rust
let status = "ok";
let status_owned = "ok".to_string();
```

Nel primo caso, il compilatore conosce già i caratteri di `"ok"` e può memorizzarli direttamente nei dati statici dell'eseguibile. Il tipo dedotto è `&'static str`: un riferimento a una sequenza UTF-8 disponibile per tutta l'esecuzione. Il riferimento contiene le informazioni necessarie per trovare il testo e conoscerne la lunghezza; non possiede i caratteri.

Nel secondo caso, `.to_string()` crea una `String` posseduta, copiando i caratteri in un buffer allocato dinamicamente sullo heap. Una `String` conserva un puntatore a quel buffer, la sua lunghezza e la sua capacità. Può crescere quando è dichiarata mutabile.

```text
let status = "ok";

Variabile locale             Dati statici del programma
+-----------------+          +--------+
| riferimento     | -------> | "ok"   |
+-----------------+          +--------+

let status_owned = "ok".to_string();

Variabile locale             Heap
+-----------------+          +--------+
| puntatore       | -------> | "ok"   |
| lunghezza       |          +--------+
| capacità        |
+-----------------+
```

| Tipo | Significato |
|---|---|
| `String` | Possiede il testo e gestisce la memoria dinamica. |
| `&str` | Riferimento a testo esistente, valido per una durata stabilita dal compilatore. |
| `&'static str` | Riferimento a testo valido per tutta l'esecuzione del programma. |

### Ownership: chi possiede il dato

L'ownership stabilisce quale valore è responsabile delle proprie risorse. Quando una `String` viene distrutta, Rust esegue la sua operazione di rilascio (`Drop`) e libera il buffer che possiede. Non è necessario chiamare manualmente una funzione di deallocazione.

```rust
fn esempio_ownership() {
    // `s1` è proprietaria della stringa allocata sullo heap.
    let s1 = String::from("ciao");

    // MOVE: la proprietà passa a `s2`. `s1` non è più utilizzabile.
    let s2 = s1;
    // println!("{}", s1); // ERRORE: value borrowed after move

    println!("{}", s2); // ok: `s2` è il nuovo proprietario
} // qui `s2` esce dallo scope e libera il buffer della stringa.
```

Il passaggio di proprietà, chiamato *move*, trasferisce la responsabilità del buffer da `s1` a `s2`. Non copia i caratteri nello heap: Rust impedisce di utilizzare il vecchio proprietario affinché la stessa allocazione non venga liberata due volte. Una copia indipendente, quando serve, si ottiene con `.clone()`.

### Borrow immutabile: leggere senza possedere

Un prestito (*borrow*) consente di usare un dato senza acquisirne la proprietà:

```rust
let a = String::from("ciao");
let b = &a; // &String: a resta il proprietario
println!("{}", b);
```

`b` si riferisce alla stringa posseduta da `a`. Finché il prestito è utilizzato, Rust garantisce che il dato rimanga valido. Non viene allocato un secondo buffer di caratteri. Passare un riferimento a una funzione è particolarmente utile con stringhe o collezioni di grandi dimensioni.

```rust
fn stampa(nome: &str) {
    // `nome` è un prestito del testo, senza trasferimento di proprietà.
    println!("ciao {}", nome);
} // il borrow finisce qui, niente viene liberato.

let s = String::from("Ada");
stampa(&s); // passo un riferimento con `&`
stampa(&s); // posso prestare quante volte voglio (in lettura)
println!("{}", s); // `s` è ancora il proprietario
stampa("Grace"); // accetta anche una stringa letterale
```

Rust permette di convertire il riferimento `&String` in `&str`. Dichiarare il parametro come `&str` rende quindi la funzione utilizzabile anche con stringhe letterali, senza richiedere una `String` allocata nello heap.

### Borrow mutabile: modificare, ma in esclusiva

```rust
fn aggiungi_punto(s: &mut String) {
    s.push_str("!");
}

let mut s = String::from("ciao");
aggiungi_punto(&mut s); // un solo borrow mutabile alla volta
println!("{}", s); // "ciao!"
```

### Regole dei riferimenti

1. Un buffer posseduto, come quello di una `String`, ha un responsabile della sua liberazione.
2. Per lo stesso dato puoi avere più borrow immutabili (`&T`) oppure un borrow mutabile esclusivo (`&mut T`), finché quei riferimenti sono in uso.
3. I riferimenti devono sempre essere **validi** (niente dangling pointer).

```rust
// ESEMPIO di violazione che il compilatore blocca:
let mut s = String::from("ciao");
let r1 = &s; // borrow immutabile ok
let r2 = &s; // secondo borrow immutabile ok
// let r3 = &mut s; // ERRORE: non puoi avere &mut mentre esistono &
// println!("{} {}", r1, r2);
```

### Perché ti riguarda in Laravel

Gli handler ricevono la request e i servizi per valore o attraverso riferimenti. Quando vedi `next.run(request).await` nei middleware, `request` viene trasferita al passaggio successivo della pipeline: non puoi riutilizzarla dopo averne ceduto la proprietà. Eventuali informazioni necessarie al middleware vanno estratte prima di trasferire la richiesta.

L'errore `borrowed value does not live long enough` indica che un riferimento durerebbe più a lungo del valore a cui punta. Puoi modificare la durata del riferimento o, quando serve davvero un valore indipendente, duplicare il dato con `.clone()`:

```rust
let nome = String::from("Ada");
let copia = nome.clone(); // duplico esplicitamente (costa, ma è chiaro)
println!("{} {}", nome, copia);
```

Clonare una `String` copia i suoi dati. Se una funzione deve soltanto leggerli, preferisci un riferimento come `&str`.

### Lifetime: per quanto tempo vale un riferimento?

Una *lifetime* descrive la durata durante la quale un riferimento può essere utilizzato validamente. Spesso Rust deduce questo vincolo automaticamente, senza richiedere annotazioni esplicite. Il seguente codice, invece, tenta di leggere una stringa dopo che il proprietario è stato distrutto:

```rust
// Questo frammento non compila.
let b;

{
    let a = String::from("ciao");
    b = &a;
} // a esce dallo scope e il buffer viene liberato

println!("{}", b); // riferimento non più valido
```

Il compilatore rifiuta il programma: usare `b` dopo la chiusura del blocco significherebbe accedere a una risorsa che non esiste più. È possibile spostare l'utilizzo del riferimento all'interno del blocco, oppure trasferire una `String` posseduta se il testo deve sopravvivere al blocco.

Una stringa letterale ha invece tipo `&'static str`, perché i suoi caratteri fanno parte dei dati statici del programma:

```rust
fn stato() -> &'static str {
    "ok"
}
```

Il testo `"ok"` non appartiene a una `String` locale della funzione, quindi rimane valido anche dopo il ritorno di `stato()`. La lifetime `'static` riguarda il dato referenziato, non obbliga la variabile che conserva il riferimento a esistere per tutta l'esecuzione.

Se il testo viene generato durante l'esecuzione, puoi restituire direttamente una `String`, trasferendone la proprietà al chiamante.

```rust
fn saluto(nome: &str) -> String {
    format!("Ciao, {}!", nome)
}
```

Talvolta vedrai lifetime esplicite come `'a`:

```rust
fn testo<'a>(valore: &'a str) -> &'a str {
    valore
}
```

Qui il riferimento restituito dipende dalla validità di quello ricevuto. L'annotazione `'a` non allunga la durata del dato: rende esplicita la relazione tra i riferimenti.

### Scegliere tra `String`, `&str` e `&'static str`

| Situazione | Tipo consigliato |
|---|---|
| Testo fisso, come un'etichetta o un messaggio costante | `&'static str` |
| Testo generato a runtime o ricevuto da una richiesta, posseduto da una struct | `String` |
| Una funzione deve soltanto leggere una stringa già disponibile | `&str` |

Usare una `String` per testo fisso funziona, ma può comportare un'allocazione e una copia dei caratteri. Nei modelli ORM e nelle richieste HTTP è invece spesso appropriata, perché i valori appartengono alla struct e non dipendono da riferimenti esterni.

### Differenza rispetto a Python

La durata degli oggetti è un problema in entrambi i linguaggi. CPython gestisce normalmente gli oggetti attraverso il conteggio dei riferimenti e il garbage collector per i cicli. Rust verifica già in compilazione le regole di proprietà e di validità dei riferimenti; durante l'esecuzione le risorse vengono liberate quando i valori che le possiedono vengono distrutti. Questo permette di controllare più esplicitamente le allocazioni e le copie, un vantaggio per un server con molte richieste concorrenti. Le prestazioni effettive dipendono comunque dal codice e dal carico di lavoro.

---

## 1.4 Option: il `None` che non puoi dimenticare

```rust
// Python:
//   def trova(id: int) -> User | None: ...
//   u = trova(1)
//   print(u.name)  # CRASH se u è None!

// Rust: `Option<T>` ti costringe a gestire entrambi i casi.
let forse_nome: Option<String> = Some("Ada".into());

match forse_nome {
    Some(n) => println!("ciao {}", n),
    None => println!("anonimo"),
}
```

### Scorciatoie che userai in Laravel

```rust
let maybe: Option<String> = None;

// Valore o default (come `or` in Python):
let nome = maybe.clone().unwrap_or("anonimo".into());

// Trasforma solo se presente (come map su Optional):
let lunghezza: Option<usize> = maybe.as_ref().map(|s| s.len());

// Filtra, concatena, early-return con `?` dentro funzioni che tornano Option:
fn prima_lettera(s: Option<String>) -> Option<char> {
    let testo = s?; // se None, esci subito con None
    testo.chars().next()
}
```

### Dove lo incontri in Laravel

```rust
pub struct Post {
    pub title: String, // colonna NOT NULL
    pub body: Option<String>, // colonna NULLABLE -> Option
    pub published_at: Option<Timestamp>,
}
```

**Mappa mentale:** colonna nullable = `Option<T>`. Campo Pydantic `Optional[...]` = `Option<T>`.

---

## 1.5 Result e l'operatore `?`: gli errori come valori

```rust
// Python:
//   try:
//       x = dividi(1, 0)
//   except ZeroDivisionError as e:
//       ...

// Rust: `Result<T, E>` = Ok(valore) | Err(errore). Niente eccezioni nascoste.
fn dividi(a: f64, b: f64) -> Result<f64, String> {
    if b == 0.0 {
        Err("divisione per zero".into())
    } else {
        Ok(a / b)
    }
}

match dividi(1.0, 2.0) {
    Ok(x) => println!("risultato: {}", x),
    Err(e) => println!("errore: {}", e),
}
```

### L'operatore `?`: propaga l'errore e vai avanti

```rust
// Senza `?`: match annidati illeggibili.
// Con `?`: se è Err, la funzione esce subito con quell'errore.
async fn esempio() -> laravel::Result<()> {
    let x = dividi(1.0, 2.0).map_err(laravel::Error::msg)?;
    println!("{}", x);
    Ok(())
}
```

In Laravel quasi ogni handler ritorna `laravel::Result<T>` proprio per
poter usare `?` su database, validazione, file, HTTP client:

```rust
pub async fn show(post: Post) -> laravel::Result<Page> {
    // Se una di queste fallisce, Laravel renderizza l'errore al posto tuo.
    let autore = post.autore().await?;
    let commenti = post.commenti().await?;
    Ok(inertia::render("Posts/Show", props! { post, autore, commenti }))
}
```

### `unwrap` / `expect`: solo in test e prototipi

```rust
let x = dividi(1.0, 2.0).unwrap(); // PANIC se Err. Mai in produzione!
let y = dividi(1.0, 2.0).expect("b non deve essere zero"); // panic con messaggio
```

Usali nei test e negli script usa-e-getta. Nel codice dell'app usa `?` o `match`.

---

## 1.6 Struct, enum e impl

### Struct: contenitori di dati tipizzati

```rust
use serde::{Deserialize, Serialize};

// Struct serializzabile; i tipi sono verificati in compilazione.
#[derive(Debug, Clone, Serialize, Deserialize)]
struct NewPost {
    title: String, // obbligatorio
    body: Option<String>, // opzionale (come Optional[str])
    votes: i64,
}

// I metodi vivono in `impl`, non dentro la struct:
impl NewPost {
    // `&self` = borrow immutabile (il `self` di Python, ma esplicito).
    fn slug(&self) -> String {
        self.title.to_lowercase().replace(' ', "-")
    }

    // `mut self` o `&mut self` per modificare:
    fn azzera_voti(&mut self) {
        self.votes = 0;
    }
}

let mut p = NewPost { title: "Ciao".into(), body: None, votes: 3 };
println!("{}", p.slug());
p.azzera_voti();
```

### Enum: molto più potenti che in Python

```rust
// Gli enum Rust possono portare DATI diversi per variante.
enum Stato {
    Bozza, // variante semplice
    Pubblicato { at: String }, // variante struct
    Errore(String), // variante tupla
}

fn descrivi(s: Stato) -> String {
    match s {
        Stato::Bozza => "bozza".into(),
        Stato::Pubblicato { at } => format!("pubblicato alle {}", at),
        Stato::Errore(msg) => format!("errore: {}", msg),
    }
}
```

`Option` e `Result` **sono** enum della libreria standard. Ora sai già usarli.

---

## 1.7 Trait e generics: interfacce e contenitori generici

```rust
// Un trait è un contratto: "se implementi questi metodi, sai fare X".
// Analogo a Protocol / ABC in Python.
trait Saluta {
    fn saluta(&self) -> String;
}

impl Saluta for NewPost {
    fn saluta(&self) -> String {
        format!("Post: {}", self.title)
    }
}

fn annuncia<T: Saluta>(x: &T) {
    println!("{}", x.saluta());
}
```

I generics sono come `Generic[T]` / `TypeVar` in Python, ma controllati dal compilatore:

```rust
// `Json<T>` funziona per QUALSIASI T serializzabile.
// Non devi capire come: ti basta sapere che `Json<User>` =
// "risposta JSON che contiene uno User".
pub async fn me(user: User) -> Json<User> {
    Json(user)
}
```

In Laravel incontrerai spesso:

- `Json<T>` — risposta JSON,
- `Valid<T>` — input validato,
- `BelongsTo<User>`, `HasMany<Post>` — relazioni ORM.

---

## 1.8 async/await e Tokio

Le operazioni asincrone sono particolarmente utili in un server web: buona parte del tempo di una richiesta può trascorrere aspettando una risposta dal database, da un servizio HTTP o dal filesystem. Un server non ha bisogno di dedicare un thread inattivo a ogni attesa.

### Il ruolo di Tokio

Tokio è il runtime asincrono utilizzato da Laravel Rust. Gestisce le `Future`, gli eventi di I/O, i timer e l'esecuzione dei task. Una `Future` implementa il trait `Future` della libreria standard: ha un tipo di risultato chiamato `Output` e può indicare al runtime se il risultato è pronto (`Ready`) oppure ancora in attesa (`Pending`).

Quando un handler raggiunge `.await`, la relativa `Future` viene fatta avanzare. Se il risultato è pronto, l'handler continua. Altrimenti, può essere sospeso e ripreso quando l'operazione segnala che è possibile proseguire. Il runtime può quindi dedicare il thread ad altri task durante l'attesa. Questa è una forma di concorrenza: più richieste possono essere in corso nello stesso momento, anche quando non vengono tutte eseguite in parallelo.

```rust
pub async fn index() -> laravel::Result<Json<Vec<User>>> {
    let users = User::all().await?;
    Ok(Json(users))
}
```

`async fn` permette di usare `.await` nel corpo della funzione; la firma dichiara il tipo del risultato finale. Laravel si occupa di eseguire l'handler sul runtime. Non devi creare o avviare Tokio dentro la funzione `index`.

### `.await` non rende asincrona una funzione bloccante

Confronta queste due funzioni. Entrambe restituiscono soltanto dopo circa un secondo, ma si comportano diversamente durante l'attesa:

```rust
use std::time::Duration;

async fn attesa_bloccante() {
    std::thread::sleep(Duration::from_secs(1));
}

async fn attesa_asincrona() {
    tokio::time::sleep(Duration::from_secs(1)).await;
}
```

La prima funzione blocca il thread del runtime mentre dorme, nonostante sia dichiarata `async`. Nella seconda, il timer di Tokio permette al task di sospendersi e lascia al runtime la possibilità di eseguire altre richieste. La parola `async`, da sola, non trasforma le operazioni bloccanti in operazioni asincrone. Per lavorare con database e servizi remoti, usa le API asincrone offerte dal framework. Eventuali operazioni bloccanti di lunga durata vanno isolate, per esempio mediante `tokio::task::spawn_blocking` quando appropriato.

### Sequenza e concorrenza nella stessa funzione

Due `.await` consecutivi attendono i risultati in ordine. Nell'esempio seguente (eseguito dentro un runtime Tokio), i due timer durano complessivamente circa due secondi:

```rust
use std::time::Duration;
use tokio::time::sleep;

async fn in_sequenza() {
    sleep(Duration::from_secs(1)).await;
    sleep(Duration::from_secs(1)).await;
}
```

Quando le operazioni sono indipendenti, `tokio::join!` può farle avanzare in concorrenza:

```rust
async fn insieme() {
    tokio::join!(
        sleep(Duration::from_secs(1)),
        sleep(Duration::from_secs(1)),
    );
}
```

Questa attesa dura circa un secondo, perché i due timer procedono insieme. La macro attende il completamento di entrambi; non è necessario aggiungere un altro `.await` alla fine di `join!`. Non implica necessariamente l'esecuzione su due thread distinti. Se la seconda query dipende dal valore della prima, invece, le due operazioni devono rimanere in sequenza.

### Riconoscere gli errori di compilazione

| Espressione | Tipo del valore | Significato |
|---|---|---|
| `User::all()` | `Future` | Operazione asincrona da completare |
| `User::all().await` | `Result` | Risultato disponibile, successo o errore |
| `User::all().await?` | `Vec<User>` se riesce | Dati disponibili oppure uscita anticipata con errore |

Se provi a usare una `Future` come se fosse la lista degli utenti, il compilatore segnala un tipo incompatibile. Se dimentichi soltanto `?`, il risultato rimane racchiuso in un `Result`. Il compilatore controlla anche che `.await` compaia in un contesto asincrono: una normale `fn` non può attendere una `Future` con quella sintassi.

In sintesi, `async` dichiara una funzione asincrona, `.await` attende la sua operazione (e ne ottiene il risultato), mentre `?` gestisce la propagazione di un eventuale errore. Sono tre costrutti del linguaggio con responsabilità distinte.

---

## 1.9 Macro e attributi: codice che scrive codice

Le macro espandono codice durante la compilazione. Le macro invocate con `!`, come `vec![]`, sono diverse dalle macro di attributo e dai `derive` scritti con `#[...]`. Non tutti gli attributi Rust sono macro.

```rust
// `derive` genera automaticamente le implementazioni dei trait standard:
#[derive(Debug, Clone, Serialize, Deserialize)]
struct Config {
    debug: bool,
}

// Attributi Laravel: model, input, validazione, middleware:
#[model]
pub struct Post {
    pub id: i64,
    pub title: String,
}

// Macro con `!`: costruiscono valori o fanno early-return:
let post = create!(Post { title: "Ciao".into(), .. });
laravel::abort!(404); // interrompe con errore HTTP 404
route!(posts::show, &post)?; // genera l'URL della rotta `show`
```

Non serve saper scrivere macro. Basta **riconoscerle** e copiarne l'uso dai docs.

---

## 1.10 Cargo: pip + venv + build in un solo tool

```bash
# Cargo.toml  = requirements.txt + pyproject.toml (dipendenze, feature, nome)
# Cargo.lock  = poetry.lock (versioni esatte, non toccare a mano)
# target/     = build output (ignorato da git, come __pycache__ ma gigante)

cargo run # compila (debug) ed esegue
cargo run --release # build ottimizzata per produzione
cargo test # lancia i test
cargo check # controllo veloce dei tipi senza produrre il binario
```

In Laravel Rust userai più spesso il **CLI `laravel`** che chiama Cargo per te:

```bash
laravel dev # compila + run + queue worker + Vite
laravel migrate # applica le migrazioni
laravel route:list # elenca le rotte
laravel make:migration create_posts_table
```

---

## 1.11 Il prelude: un solo import per partire

```rust
// Importa Router, Json, Valid, redirect!, props!, ecc. in un colpo solo.
use laravel::prelude::*;

// `crate` = il tuo progetto (la libreria si chiama sempre `app`).
use crate::models::User;
use crate::http::handlers::posts;
```

Se vedi `cannot find type X in this scope`, nel 90% dei casi manca un `use`.
Copia l'import dagli esempi dei docs e vai avanti.
