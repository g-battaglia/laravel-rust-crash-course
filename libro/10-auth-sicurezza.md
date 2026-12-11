---
title: "Autenticazione e autorizzazione"
book: "Laravel Rust Crash Course"
lang: it
---

# Autenticazione e autorizzazione

L'autenticazione identifica l'utente associato a una richiesta. L'autorizzazione verifica se quell'utente può eseguire una determinata azione. Un utente autenticato, per esempio, potrebbe poter modificare soltanto i propri post.

Laravel Rust offre guard e provider per identificare e recuperare l'utente, policy e gate per le decisioni di accesso. La sicurezza delle credenziali e dei segreti richiede inoltre hashing delle password e cifratura dove appropriata.

---

## 10.1 L'impianto: guard, provider e il modello User

Il guard identifica l'utente di ogni richiesta, il provider lo carica dallo
storage (di solito la tabella `users`). Il guard di sessione legge il cookie
sulle rotte web; per le API token-based si definisce un request guard che
legge l'header `Authorization`.

```rust
// src/models/user.rs: il modello che fa da identità.
use laravel::auth::{Authenticatable, RememberToken}; // contratto del guard
use laravel::hash::PasswordHash; // hash opaco, mai in chiaro, mai serializzato
use laravel::model::model;
use laravel::time::Timestamp;

#[model]
#[derive(Authenticatable)] // legge id, password e remember_token dai campi sotto
pub struct User {
    pub id: i64,
    pub name: String,
    pub email: String,
    pub email_verified_at: Option<Timestamp>, // None finché non verifica

    #[serde(skip)] // l'hash non esce mai nelle risposte JSON
    pub password: PasswordHash,

    #[serde(skip)]
    pub remember_token: Option<RememberToken>,

    pub created_at: Timestamp,
    pub updated_at: Timestamp,
}
```

I progetti nuovi includono modello, migrazione e guard di sessione già
registrato in `src/app.rs`. Restano all'app le pagine e i form (login,
registrazione, logout), perché ogni prodotto li disegna diversi.

---

## 10.2 Login, logout e remember me

```rust
use laravel::auth::Auth;

// LoginInput è una struct di input validata.
pub async fn login(auth: Auth<User>, Valid(input): Valid<LoginInput>) -> laravel::Result<Redirect> {
    auth.attempt(&input.email, &input.password).remember(input.remember).await?;
    Ok(Redirect::intended(dashboard::show, ()))
}

pub async fn logout(auth: Auth<User>) -> laravel::Result<Redirect> {
    auth.logout().await?;
    Ok(Redirect::to("/"))
}
```

`attempt` verifica le credenziali e rigenera la sessione dopo un login riuscito. Il rate limiting dei tentativi va configurato esplicitamente; non è una conseguenza automatica della chiamata a `attempt`. Il login di un utente già caricato (dopo la
registrazione, dopo il reset password) usa il metodo diretto senza ricontrollare
la password. Il logout dagli altri device invalida tutte le sessioni tranne
quella corrente, utile dopo un cambio password sospetto.

---

## 10.3 Leggere l'utente corrente e proteggere le rotte

```rust
// Chi è collegato adesso? None per gli ospiti.
// auth è un estrattore Auth<User>.
let me: Option<User> = auth.user().await?;

// Handler che richiede login.
pub async fn dashboard(Authenticated(user): Authenticated<User>) -> Page {
    inertia::render("Dashboard", props! { user })
}
```

Il requisito di autenticazione può essere dichiarato sull'input validato oppure sulle rotte. L'attributo sull'input riguarda solo gli handler che lo validano:

```rust
// 1. Attributo sull'input o sulla struct: dichiara il requisito vicino ai dati.
#[validate(authenticated)]
pub struct NewPost { /* ... */ }

// 2. Middleware sul gruppo: chiude tutto ciò che contiene.
route.middleware(Authenticate).group(|route| {
    route.get("/dashboard", pages::dashboard);
});
```

Gli ospiti finiscono al login con ritorno alla pagina voluta dopo (`intended`);
le pagine solo per ospiti (login, registrazione) rimandano al dashboard chi è
già dentro. Per le API il guard risponde 401 JSON invece di reindirizzare.

---

## 10.4 Autorizzazioni: policy e gate per il "puoi farlo?"

Una policy per modello raccoglie le regole di autorizzazione associate alle operazioni:

```rust
// src/models/post.rs (estratto)
use laravel::prelude::*;

pub struct PostPolicy;

#[policy]
impl PostPolicy {
    // Solo l'autore modifica.
    pub fn update(user: &User, post: &Post) -> bool {
        post.user_id == user.id
    }
}
```

```rust
// Uso nell'handler: prima del lavoro, non dopo.
pub async fn edit(user: Authenticated<User>, post: Post) -> laravel::Result<Page> {
    user.authorize(PostPolicy::update, &post).await?;
    Ok(inertia::render("Posts/Edit", props! { post }))
}
```

I gate coprono le azioni senza modello (accedere al pannello admin, esportare
tutti i dati): una chiusura con nome registrata in `src/app.rs`. La regola
pratica: controlli di appartenenza e ruolo nelle policy, mai sparsi negli
handler, così una revisione dei permessi legge un file solo.

---

## 10.5 Verifica email e reset password

La verifica distingue gli indirizzi veri da quelli inventati prima di aprire
funzioni delicate (pagamenti, inviti, notifiche):

Laravel offre un estrattore `EmailVerification<User>` per l'handler di verifica e un attributo `#[laravel::auth::page(verify_email)]` per identificare la pagina di destinazione. Il flusso è descritto nella [guida alla verifica email](https://laravel.com/rust/docs/verification).

Il campo `email_verified_at` fa da interruttore: le sezioni sensibili
richiedono timestamp presente, le altre no. Il reset password segue lo stesso
schema (token monouso con scadenza, form di nuova password, invalidazione
delle altre sessioni). Entrambi i flussi usano le notifiche mail del
Capitolo 11 con template già predisposti.

---

## 10.6 Hashing: password e segreti mai in chiaro

```rust
// Registrazione: la password in chiaro esiste solo dentro questa funzione.
let user = create!(User {
    name: input.name,
    email: input.email,
    password: &input.password, // la macro crea l'hash per la colonna PasswordHash
}).await?;
// Il modello memorizza l'hash; evitare di registrare l'input nei log.
```

Il confronto al login usa il metodo del guard, mai `==` tra stringhe: tempi
costanti contro i timing attack e gestione automatica degli upgrade di
algoritmo. I campi hash portano `#[serde(skip)]` (visto nel Capitolo 09) così
nessuna risposta li espone per sbaglio. Le password non si leggono mai dal
database per mostrarle: si resettano.

---

## 10.7 Cifratura, APP_KEY e login social

La cifratura copre i dati che devono tornare leggibili (token OAuth dei clienti,
note sensibili, cookie firmati): testi cifrati nel database, decifrati solo
dove servono con chiavi da env, mai nel codice. `APP_KEY` è la radice di tutto
questo: generata da `laravel new`, custodita fuori dal repository, ruotata con
la guida dedicata perché la rotazione invalida cookie e payload esistenti.

Per "accedi con Google/GitHub/Microsoft" la guida al social login configura
provider OAuth con redirect e callback: il framework gestisce stato, scambio
codice-token e creazione o collegamento dell'utente locale. Resta tuo il
disegno del consenso e della fusione di account con email già registrata.

Per le API consumate da app mobili o integrazioni server-to-server, il request
guard legge l'header `Authorization: Bearer <token>` e carica l'utente senza
sessione né cookie. I token si generano con entropia del sistema, si conservano
sotto forma di hash e si revocano per singolo dispositivo dalla pagina
profilo, così la perdita di un telefono non brucia tutti gli accessi.

---

## 10.8 Cambiare password e coprire l'auth con i test

Il cambio password chiede tre cose insieme: quella attuale (contro chi usa
una sessione incustodita), la nuova con conferma, e l'invalidazione delle
altre sessioni alla fine. Senza il terzo passaggio, chi ha rubato una sessione
resta dentro dopo il cambio.

```rust
use laravel::hash::Password;

#[laravel::input]
#[validate(authenticated)]
pub struct ChangePassword {
    #[validate(required, current_password)]
    pub current_password: Password,
    #[validate(required, password, confirmed)]
    pub password: Password,
}

pub async fn update_password(
    auth: Auth<User>,
    Valid(input): Valid<ChangePassword>,
) -> laravel::Result<Redirect> {
    auth.update_password(&input.password).await?;
    Ok(Redirect::back().with("status", "Password aggiornata."))
}
```

Nei test, l'auth si copre senza form: si crea l'utente con la factory, si
agisce con `acting_as` e si verifica sia il permesso sia il rifiuto.

```rust
use laravel::testing::prelude::*;

#[laravel::test]
async fn solo_l_autore_modifica(app: Application) -> laravel::Result<()> {
    // Post e User sono i modelli dell'app, con le rispettive factory.
    let autore = User::factory().create().await?;
    let terzo = User::factory().create().await?;
    let post = create!(Post::factory() { user: &autore }).await?;

    // Verifica i permessi di accesso al form di modifica.
    app.get(format!("/posts/{}/edit", post.id))
        .acting_as(&autore).await.assert_ok();
    app.get(format!("/posts/{}/edit", post.id))
        .acting_as(&terzo).await.assert_forbidden();
    Ok(())
}
```



Una nota sul remember me: comodità contro superficie d'attacco. Offrilo come
scelta esplicita con casella da spuntare, mai come default silenzioso, e con
durata dichiarata nelle impostazioni. Sui dispositivi condivisi l'utente deve
poter chiudere tutto da remoto, e deve trovare il pulsante senza cercarlo.

> Il capitolo successivo mostra cosa vede l'utente: pagine Inertia, viste
> classiche e tutti i messaggi che escono dall'app (mail, notifiche, file).
