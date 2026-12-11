---
title: "Capitolo 09 — Modelli ORM e relazioni"
book: "Laravel Rust Crash Course"
lang: it
---

# Capitolo 09 — Modelli ORM e relazioni

> **Obiettivo:** rappresentare ogni tabella con una struct tipizzata e muoversi
> tra record collegati senza N+1 né stringhe SQL sparse.
> **Alla fine saprai:** dichiarare modelli, leggere e scrivere record, definire
> relazioni, serializzare per le API e usare hook ed eventi.

Se il query builder del Capitolo 08 è il cacciavite, i modelli sono gli
elettroutensili con le punte giuste già montate: query con nomi di colonna
controllati in compilazione, relazioni navigabili come campi, scritture che
rispettano i vincoli del dominio.

---

## 9.1 Dichiarare un modello

```rust
// src/models/post.rs
use laravel::model::{BelongsTo, HasMany, model}; // relazioni disponibili
use laravel::time::Timestamp; // date coerenti con serializzazione ISO 8601

use crate::models::{Comment, User}; // modelli collegati

// Ogni istanza è una riga di posts, ogni campo una colonna.
#[model] // genera query, serializzazione e helper a partire dai campi
pub struct Post {
    pub id: i64, // chiave primaria, bigint autoincrementale
    pub user_id: i64, // chiave esterna verso users.id
    pub title: String, // NOT NULL -> String diretto
    pub body: Option<String>, // NULL ammesso -> Option
    pub slug: String,

    #[default] // riempito dal database o dal modello, non dall'input
    pub votes: i64,

    #[default]
    pub views: i64,

    pub status: PostStatus, // enum mappato su colonna (vedi sotto)
    pub published_at: Option<Timestamp>, // NULL finché non pubblicato
    pub created_at: Timestamp,
    pub updated_at: Timestamp,

    #[belongs_to] // navigazione: post.user risolve l'autore
    pub user: BelongsTo<User>,

    #[has_many] // navigazione: post.comments elenca i commenti
    pub comments: HasMany<Comment>,
}
```

```rust
// src/models/mod.rs: un modello vive solo se dichiarato qui.
pub mod comment;
pub mod post;
pub mod user;
```

Le convenzioni riducono il codice: tabella al plurale del file, chiave `id`,
esterne come `modello_id`, timestamp gestiti dal framework. Quando il database
legacy usa altri nomi, si configurano tabella e chiavi sul modello in un punto
solo invece di spargere alias nelle query.

### Colonne enum e JSON

```rust
// Stato pubblicato/bozza come enum Rust, non stringa libera.
#[derive(Clone, Copy, PartialEq, laravel::model::ColumnEnum)]
pub enum PostStatus {
    Draft, // "draft" nel database
    Published, // "published" nel database
}

// Colonna JSON mappata su struct: letta e scritta come valore tipizzato.
#[derive(Serialize, Deserialize)]
pub struct SeoMeta {
    pub description: Option<String>,
    pub no_index: bool,
}

#[model]
pub struct Post {
    // ...altri campi...
    pub meta: JsonColumn<SeoMeta>, // colonna json/jsonb
}
```

Gli stati con enum rendono impossibili i refusi (`"pubblished"` non compila),
mentre le colonne JSON tipizzate evitano di parsare stringhe a mano in ogni
handler. Per valori su più colonne (intervalli, money con valuta) esistono i
tipi composti mappati su gruppi di colonne.

---

## 9.2 Leggere: dal singolo record alle liste filtrate

```rust
// Tutti i post, per pagine piccole e tabelle di backoffice.
let posts = Post::all().await?;

// Ricerca per chiave: errore tipizzato se assente, da convertire in 404.
let post = Post::find(42).await?;

// Query fluente con colonne tipizzate: un refuso nel nome non compila.
let top = Post::query()
    .filter(Post::status.eq(PostStatus::Published) & Post::votes.gt(100))
    .order_by(Post::published_at.desc())
    .limit(10)
    .get()
    .await?;

// Aggregati e confronti con sottoquery, stessa sintassi del builder.
let count = Post::query().filter(Post::status.eq(PostStatus::Draft)).count().await?;

// Paginazione con metadati pronti per il frontend (pagina, totale, link).
let page = Post::query().paginate(20).await?;
```

Gli scope raccolgono i filtri ricorrenti con un nome, così `published()` si
riusa in handler, test e job senza copiare condizioni:

```rust
impl Post {
    // Scope: "solo pubblicati, i recenti prima".
    pub fn published(q: Query<Post>) -> Query<Post> {
        q.filter(Post::status.eq(PostStatus::Published))
            .order_by(Post::published_at.desc())
    }
}

let recenti = Post::query().scope(Post::published).limit(5).get().await?;
```

Per tabelle enormi, chunk e streaming elaborano a pezzi senza caricare tutto
in RAM: migrazioni di dati, export, ricalcoli notturni.

---

## 9.3 Creare record senza buchi di validazione

```rust
// Da input già validato: i campi fluiscono nelle colonne omonime.
pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect> {
    let post = create!(Post { ..input }).await?;
    Ok(redirect!(show, &post))
}
```

```rust
// Costruzione manuale quando i valori non vengono tutti dall'input.
let post = create!(Post {
    user_id: user.id,
    title: input.title,
    slug: slugify(&input.title),
    status: PostStatus::Draft,
    // votes e views hanno #[default]: non serve passarli
}).await?;
```

Le colonne obbligatorie senza default vanno passate sempre: dimenticarne una
blocca la compilazione invece di fallire a runtime. `find_or_create` copre le
operazioni idempotenti (import, webhook ripetuti), `insert_many` le scritture
massive in una query sola, `replicate` duplica un record con le sue relazioni
per le funzioni "duplica bozza".

Per creare record collegati insieme (post con i suoi tag), si crea il padre e
poi i figli dentro la stessa transazione: o tutto persiste o niente, come nel
§8.6. Le costruzioni a più passi (wizard, bozze salvate) tengono i passaggi
intermedi come stati dell'enum invece che come record a metà.

---

## 9.4 Aggiornare e cancellare

```rust
// Aggiornamento con macro: solo le colonne citate, controllo dei nomi incluso.
update!(post => {
    title: input.title,
    slug: slugify(&input.title),
}).await?;

// Solo i campi che la richiesta invia davvero (PATCH parziali).
update!(post => { ..input }).await?; // i None restano intoccati

// Contatori senza corse: una query atomica invece di leggi-modifica-scrivi.
post.increment("views").await?;

// Rilettura dopo scritture concorrenti o trigger del database.
post.reload().await?;

// Cancellazione singola e massiva con gli stessi filtri delle letture.
post.delete().await?;
Post::query().filter(Post::status.eq(PostStatus::Draft)).delete().await?;
```

Le cancellazioni logiche (colonna `deleted_at`) nascondono invece di rimuovere:
le query normali escludono i cancellati, quelle amministrative li includono su
richiesta. Prima di cancellare un padre con figli, decide il vincolo: cascata
nel database per pulizia automatica, o blocco con errore per evitare perdite
accidentali.

---

## 9.5 Relazioni: dichiararle e percorrerle

```rust
// src/models/user.rs (estratto): un autore ha molti post.
#[model]
pub struct User {
    pub id: i64,
    pub name: String,
    pub email: String,
    // ...password, timestamp...

    #[has_many]
    pub posts: HasMany<Post>,
}
```

Le quattro famiglie coprono quasi tutto:

| Relazione | Esempio | Quando |
|---|---|---|
| `BelongsTo` | `post.user` | il record tiene la chiave esterna |
| `HasMany` / `HasOne` | `user.posts`, `user.profile` | la chiave sta dall'altra parte |
| `BelongsToMany` | `post.tags` | tabella pivot in mezzo |
| `Morph*` | `commentable` | un figlio per padri di tipi diversi |

```rust
// Navigazione: ogni accesso è una query tipizzata.
let autore: User = post.user().await?;
let commenti: Vec<Comment> = post.comments().order_by(Comment::created_at.asc()).get().await?;
let tag: Vec<Tag> = post.tags().get().await?;
```

Il caricamento eager (eager loading) risolve il problema N+1: una lista di 50
post con autore caricato a parte esegue 51 query, con eager ne esegue 2.

```rust
// Con autore precaricato: niente query extra nel template.
let posts = Post::query().with(Post::user).limit(50).get().await?;
```

Le relazioni many-to-many espongono la pivot per leggere e scrivere attributi
extra (ruolo dell'utente nel progetto, data di assegnazione del tag). Le
polimorfiche servono per commenti, allegati e like su tipi diversi: un'unica
tabella figli con colonne tipo più id.

---

## 9.6 Serializzazione per le API

I modelli serializzano con serde come qualsiasi struct, con due attenzioni:

```rust
#[model]
pub struct User {
    pub id: i64,
    pub name: String,
    pub email: String,

    #[serde(skip)] // MAI nelle risposte: hash e token restano nel database
    pub password: PasswordHash,

    #[serde(skip)]
    pub remember_token: Option<RememberToken>,
    // ...
}
```

Per viste diverse dello stesso modello (lista pubblica contro dettaglio admin)
si definiscono struct di proiezione dedicate invece di esporre il modello
diretto: i campi restano sotto controllo e il refactoring del database non
rompe i client. Le relazioni si includono su richiesta (`?include=author`)
piuttosto che sempre, per non gonfiare ogni risposta.

---

## 9.7 Hook ed eventi del ciclo di vita

Gli hook girano dentro l'operazione di scrittura: normalizzare uno slug prima
di salvare, aggiornare un contatore dopo la creazione, impedire cancellazioni
vietate.

```rust
impl Post {
    // Prima del salvataggio: slug coerente col titolo, sempre.
    fn before_save(&mut self) -> laravel::Result<()> {
        if self.slug.is_empty() {
            self.slug = slugify(&self.title);
        }
        Ok(())
    }
}
```

Gli eventi escono dall'operazione: notificano il resto dell'app (mail, search
index, cache da invalidare) senza che il modello conosca i destinatari.

```rust
// Dopo la creazione: indicizza per la ricerca e invalida la cache della home.
let post = create!(Post { ..input }).await?; // scatena PostCreated
// I listener registrati in src/events/ reagiscono in coda o subito.
```

Le scritture massive (`insert_many`, update su query) saltano hook ed eventi
per performance: quando servono effetti collaterali, si itera o si accodano
job espliciti. Nei test e nei seed gli eventi si silenziano per non spedire
mail vere o toccare servizi esterni (Capitolo 12).

---



> Il capitolo successivo chiude il cerchio della fiducia: chi sei (auth),
> cosa puoi fare (autorizzazioni) e come custodire segreti e password.
