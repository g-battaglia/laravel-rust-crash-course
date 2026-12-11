---
title: "Database e migrazioni"
book: "Laravel Rust Crash Course"
lang: it
---

# Database e migrazioni

Il query builder permette di costruire istruzioni SQL attraverso chiamate a metodi Rust. È l'equivalente più vicino a SQLAlchemy Core; i modelli ORM, trattati nel capitolo successivo, aggiungono l'associazione tra righe e tipi Rust.

Una migrazione descrive una modifica allo schema del database, come la creazione di una tabella o l'aggiunta di una colonna. Le migrazioni vengono versionate insieme al codice, evitando di dover ripetere a mano le modifiche in ogni ambiente. Lo schema builder serve a dichiarare queste operazioni in Rust, mentre i seeder inseriscono dati iniziali o di sviluppo.

---

## 8.1 Connessioni: una URL, più database se servono

```bash
# .env: la connessione principale
DB_CONNECTION=postgres
DATABASE_URL=postgres://app:s3cr$t@localhost/gestionale
```

La configurazione tipizzata in `src/config/database.rs` legge queste variabili
e dichiara pool, timeout e repliche di lettura. Una seconda connessione (legacy
da importare, analytics in sola lettura) si aggiunge come sezione separata e si
richiama per nome nelle query che la usano. In locale punta tutto allo stesso
server di sviluppo; in produzione ogni connessione ha la sua URL tra le env
del server, mai nel file committato.

```rust
// Scelta della connessione per una query specifica (forma semplificata):
let legacy = db::connection("legacy").await?;
let rows = legacy.table("old_orders").limit(100).get().await?;
```

---

## 8.2 Prime letture con il query builder

```rust
use laravel::db::{self, col}; // col() = riferimento a una colonna
use laravel::prelude::*;
use serde::Serialize;

// La struct che riceve le righe: nomi uguali alle colonne, tipi compatibili.
#[derive(db::FromRow, Serialize)]
struct UserRow {
    id: i64,
    name: String,
    email: String,
}

pub async fn index() -> laravel::Result<Json<Vec<UserRow>>> {
    // Dieci utenti attivi con più di 100 voti, i più recenti prima.
    let users: Vec<UserRow> = db::table("users")
        .filter(col("active").eq(true) & col("votes").gt(100))
        .order_by(col("created_at").desc())
        .limit(10)
        .get() // esegue e decodifica le righe in Vec<UserRow>
        .await?;
    Ok(Json(users))
}
```

Con i metodi del query builder, i valori dei filtri vengono passati come parametri SQL. Per le espressioni SQL personalizzate occorre continuare a usare parametri e controllare i nomi di colonne ammessi. Il dialetto SQL lo sceglie il driver
attivo, quindi `limit` e virgolette funzionano su Postgres, MySQL e SQLite
senza rami condizionali nel tuo codice.

---

## 8.3 Filtri: confronti, liste, intervalli, logica combinata

```rust
// Uguaglianze e confronti: eq, ne, gt, gte, lt, lte, like.
db::table("posts")
    .filter(col("status").eq("published"))
    .filter(col("votes").gte(10))

// AND con &, OR con |, NOT con !. Le parentesi contano come in SQL.
db::table("posts").filter(
    (col("status").eq("published") & col("votes").gt(100))
        | col("featured").eq(true),
)

// Liste e intervalli.
db::table("users").filter(col("id").in_list(vec![1, 2, 3]))
db::table("orders").filter(col("total").between(100, 500))
db::table("posts").filter(col("deleted_at").is_null()) // righe non cancellate
```

I filtri opzionali (casella di ricerca compilata o no) si aggiungono solo se
il parametro esiste, con i metodi condizionali: niente concatenazione di
stringhe SQL in base agli `if`.

```rust
pub async fn search(query: Query<Filtri>) -> laravel::Result<Json<Vec<PostRow>>> {
    let mut q = db::table("posts").filter(col("status").eq("published"));
    if let Some(tag) = &query.tag {
        q = q.filter(col("tag").eq(tag)); // aggiunto solo se il filtro c'è
    }
    Ok(Json(q.limit(20).get().await?))
}
```

---

## 8.4 Il resto della SELECT: join, aggregati, gruppi, testo e JSON

```rust
// Join con condizioni tipizzate, alias per le collisioni di nomi.
db::table("posts")
    .join("users", col("posts.user_id").eq_col(col("users.id")))
    .select(["posts.id", "posts.title", "users.name as author"])

// Aggregati senza caricare le righe.
let total: i64 = db::table("orders").count().await?;
let media: f64 = db::table("reviews").avg("stars").await?;
let max_votes: i64 = db::table("posts").max("votes").await?;

// Raggruppa e filtra sui gruppi (HAVING).
db::table("orders")
    .group_by("user_id")
    .having(col("total").sum().gt(1000))

// Colonne JSON: percorso con freccia, come in Postgres.
db::table("events").filter(col("meta->kind").eq("signup"))

// Ricerca full-text dove il driver la supporta, con ranking.
db::table("posts").filter(col("title").matches("rust async"))

// Ordinamenti multipli, limite e salto per le pagine manuali.
db::table("posts")
    .order_by(col("pinned").desc())
    .order_by(col("created_at").desc())
    .limit(20)
    .offset(40)
```

Le sottoquery e gli `exists` confrontano una colonna con il risultato di
un'altra query senza caricarlo in memoria. La similarità vettoriale copre la
ricerca semantica sugli embedding dove il database la supporta. Le espressioni
grezze (`raw`) esistono per le funzioni che il builder non copre, con binding
dei parametri obbligatorio: comode, da usare con misura.

---

## 8.5 Scritture: insert, upsert, update, delete

```rust
// Insert singolo con ritorno dell'id (dove il driver lo supporta).
let id: i64 = db::table("posts")
    .insert(vec![("title", "Ciao"), ("body", "Primo post")])
    .await?;

// Inserimento multiplo in una sola query.
db::table("tags").insert_many(vec![vec![("name", "rust")], vec![("name", "laravel")]]).await?;

// Upsert: inserisce o aggiorna sulle colonne uniche in conflitto.
db::table("settings")
    .upsert(vec![("key", "theme"), ("value", "dark")], ["key"])
    .await?;

// Update mirato e delete con gli stessi filtri delle select.
db::table("posts").filter(col("id").eq(42)).update(vec![("title", "Nuovo")]).await?;
db::table("sessions").filter(col("expired").eq(true)).delete().await?;

// Incremento atomico: niente lettura-modifica-scrittura, niente corse.
db::table("posts").filter(col("id").eq(42)).increment("views").await?;
```

Gli stessi metodi esistono sui modelli del Capitolo 09 con controllo dei nomi
di colonna in compilazione. Sul builder grezzo i nomi sono stringhe: i refusi
emergono ai test, quindi le scritture critiche meritano i modelli o le costanti
di colonna condivise.

---

## 8.6 Transazioni e locking: più scritture o nessuna

```rust
// Trasferimento tra due conti: o entrambe le scritture o nessuna.
db::transaction(|tx| async move {
    tx.table("accounts").filter(col("id").eq(a)).decrement("balance", 100).await?;
    tx.table("accounts").filter(col("id").eq(b)).increment("balance", 100).await?;
    tx.table("movements").insert(vec![("from", a), ("to", b)]).await?;
    Ok(())
}).await?;
```

Dentro la chiusura tutto gira sulla stessa connessione e un errore fa rollback
automatico. Il locking pessimistico (`for_update`) blocca le righe lette finché
la transazione non chiude, utile per code e prenotazioni dove due richieste non
devono prendere lo stesso slot. Per contatori semplici bastano `increment` e
`decrement` senza transazione esplicita.

---

## 8.7 Schema builder: descrivere le tabelle in Rust

```rust
// database/migrations/xxxx_create_posts_table.rs
pub fn migration(schema: &mut Schema) {
    schema.create("posts", |table| {
        table.id(); // bigint autoincrementale, chiave primaria
        table.foreign_id("user_id").constrained("users").on_delete_cascade();
        table.string("title", 255);
        table.text("body").nullable();
        table.string("slug", 255).unique();
        table.bigint("views").default(0);
        table.timestamp("published_at").nullable();
        table.timestamps(); // created_at e updated_at gestiti dal framework
        table.index("status"); // indice per i filtri frequenti
    });
}
```

Le modifiche a tabelle esistenti usano `alter` invece di `create`:

```rust
pub fn migration(schema: &mut Schema) {
    schema.alter("posts", |table| {
        table.string("excerpt", 500).nullable(); // nuova colonna
        table.drop_column("legacy_code"); // rimozione
        table.rename_column("body", "content"); // rinomina (con cautela in prod)
    });
}
```

I tipi coprono interi, decimali, stringhe, testi, booleani, date, timestamp,
JSON, UUID ed enum nativi dove il driver li offre. Gli indici (semplici,
unici, composti, full-text) si dichiarano accanto alle colonne che servono,
così schema e performance viaggiano nello stesso file.

---

## 8.8 Migrazioni: generare, eseguire, convivere con la produzione

```bash
# Il nome suggerisce tabella e operazione: meno codice da scrivere.
laravel make:migration create_posts_table
laravel make:migration add_slug_to_posts_table
laravel make:migration drop_legacy_code_from_posts_table

# Flag espliciti quando il nome non basta.
laravel make:migration --create=comments
laravel make:migration --table=users
```

```bash
laravel migrate # applica le mancanti, nell'ordine di creazione
laravel migrate:status # quali sono state eseguite e quali no
laravel migrate:fresh # SOLO sviluppo: azzera tutto e riapplica (distrugge dati)
```

Ogni file inizia con un timestamp UTC: l'ordine di esecuzione segue l'ordine
di creazione. La tabella `migrations` registra quelle già applicate, quindi
`migrate` esegue solo le nuove. Le migrazioni compilano dentro il binario:
il server di produzione le applica senza i sorgenti, al deploy o all'avvio.

Tre discipline che evitano i guai:

1. Mai modificare un file già eseguito in produzione: sempre un nuovo file.
2. Niente transazioni disabilitate salvo necessità (indici concorrenti su
   tabelle enormi), e in quel caso con deploy sorvegliato.
3. Colonne nuove prima come nullable o con default, backfill dei dati, e solo
   dopo il vincolo `NOT NULL`: deploy senza downtime invece che tabella bloccata.

Lo squash compatta anni di migrazioni in un unico file per installazioni nuove,
tenendo lo storico per chi aggiorna. In produzione `migrate` gira con conferma
e log; il rollback a mano sul database senza registrare la migrazione lascia
la tabella `migrations` bugiarda e il deploy successivo si comporta di
conseguenza.

---

## 8.9 Seeder e factory: dati di sviluppo e di test

```bash
laravel make:seeder PostSeeder # crea database/seeders/post_seeder.rs
laravel db:seed # esegue tutti i seeder
laravel db:seed --class=PostSeeder # uno solo
```

```rust
// database/seeders/post_seeder.rs (forma semplificata)
pub async fn run() -> laravel::Result<()> {
    let user = User::factory().create().await?; // utente inventato ma valido
    Post::factory().count(50).for_user(&user).create().await?;
    Ok(())
}
```

I seeder popolano sviluppo e staging con dati credibili: utenti, post, ordini
in volumi sufficienti a far emergere N+1 e paginazioni rotte. Le factory
vivono accanto ai modelli e generano un record valido per default, con
override per i casi specifici (`admin()`, `published()`, `with_comments(3)`).
Nei test si usano dentro transazioni rollbackate o con refresh del database,
così ogni test parte dallo stesso stato (dettagli nel Capitolo 12).

---

## 8.10 Debug: vedere le query che partono davvero

```rust
// In sviluppo: log delle query con binding e durata.
DB_DEBUG=true laravel dev

// Nel codice, per una query sospetta:
let sql = Post::query().filter(col("votes").gt(100)).to_sql();
println!("{}", sql); // SQL generato, parametri separati
```

Il query log mostra testo, parametri e millisecondi: la query lenta si trova
qui, non ipotizzando. Se una query del builder non torna, `to_sql` rivela se
il problema è nel filtro (parentesi degli OR) o nei dati (tipo inatteso).

---



> Il capitolo successivo sale di un livello: i modelli ORM, con relazioni,
> validazioni di dominio, hook ed eventi del ciclo di vita.
