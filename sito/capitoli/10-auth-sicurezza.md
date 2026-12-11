---
title: "Capitolo 10 — Autenticazione, autorizzazioni, segreti"
book: "Laravel Rust Crash Course"
lang: it
---

# Capitolo 10 — Autenticazione, autorizzazioni, segreti

> **Obiettivo:** far entrare gli utenti giusti, tenere fuori gli altri e
> custodire password e segreti senza improvvisare.
> **Alla fine saprai:** gestire login e logout, proteggere rotte e azioni,
> verificare email, resettare password, cifrare dati e hasare password.

L'autenticazione risponde a "chi sei", l'autorizzazione a "cosa puoi fare".
Il resto (sessioni, cookie, CSRF) vive nel Capitolo 07; qui si decide chi passa
e con quali poteri.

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
// POST /login: verifica credenziali, apre sessione, imposta remember se chiesto.
pub async fn login(Valid(input): Valid<LoginInput>) -> laravel::Result<Response> {
    // attempt confronta l'hash, limita i tentativi e prepara la sessione.
    let user = Auth::attempt(&input.email, &input.password).await?;
    if input.remember {
        Auth::remember(&user).await?; // cookie di lunga durata su device fidato
    }
    Ok(redirect!(intended, fallback = dashboard))
}

// Chi ha già una sessione valida: niente form di login.
pub async fn show_login() -> laravel::Result<RedirectOr<Page>> {
    if Auth::check().await {
        return Ok(redirect!(dashboard).into());
    }
    Ok(inertia::render("Auth/Login", props! {}).into())
}

// POST /logout: chiude sessione e invalida il remember token.
pub async fn logout() -> laravel::Result<Redirect> {
    Auth::logout().await?;
    Ok(redirect!(home))
}
```

I tentativi ravvicinati scattano il throttle: dopo N errori l'IP attende prima
di riprovare, contro i dizionari. Il login di un utente già caricato (dopo la
registrazione, dopo il reset password) usa il metodo diretto senza ricontrollare
la password. Il logout dagli altri device invalida tutte le sessioni tranne
quella corrente, utile dopo un cambio password sospetto.

---

## 10.3 Leggere l'utente corrente e proteggere le rotte

```rust
// Chi è collegato adesso? None per gli ospiti.
let me: Option<User> = Auth::user().await;

// Handler che richiede login: il middleware ferma gli ospiti prima.
pub async fn dashboard(user: CurrentUser) -> laravel::Result<Page> {
    Ok(inertia::render("Dashboard", props! { user }))
}
```

Due modi equivalenti per chiudere una sezione:

```rust
// 1. Attributo sull'input o sulla struct: dichiara il requisito vicino ai dati.
#[validate(authenticated)]
pub struct NewPost { /* ... */ }

// 2. Middleware sul gruppo: chiude tutto ciò che contiene.
route.middleware(auth).group(|route| {
    route.get("/dashboard", pages::dashboard);
    route.resource("posts", posts::controller);
});
```

Gli ospiti finiscono al login con ritorno alla pagina voluta dopo (`intended`);
le pagine solo per ospiti (login, registrazione) rimandano al dashboard chi è
già dentro. Per le API il guard risponde 401 JSON invece di reindirizzare.

---

## 10.4 Autorizzazioni: policy e gate per il "puoi farlo?"

L'autenticazione apre la porta, le policy decidono le stanze. Una policy per
modello raccoglie le regole con nome:

```rust
// src/policies/post_policy.rs (forma semplificata)
impl PostPolicy {
    // Chiunque vede i post pubblicati.
    pub fn view(user: &Option<User>, post: &Post) -> bool {
        post.status == PostStatus::Published || user.is_some()
    }

    // Solo l'autore modifica.
    pub fn update(user: &User, post: &Post) -> bool {
        post.user_id == user.id
    }
}
```

```rust
// Uso nell'handler: prima del lavoro, non dopo.
pub async fn edit(user: CurrentUser, post: Post) -> laravel::Result<Page> {
    authorize!(update, &post)?; // 403 se non permesso
    Ok(inertia::render("Posts/Edit", props! { post }))
}

// Oppure come attributo sull'input, vicino alla validazione.
#[validate(can("update", post))]
pub struct EditPost { /* ... */ }
```

I gate coprono le azioni senza modello (accedere al pannello admin, esportare
tutti i dati): una chiusura con nome registrata in `src/app.rs`. La regola
pratica: controlli di appartenenza e ruolo nelle policy, mai sparsi negli
handler, così una revisione dei permessi legge un file solo.

---

## 10.5 Verifica email e reset password

La verifica distingue gli indirizzi veri da quelli inventati prima di aprire
funzioni delicate (pagamenti, inviti, notifiche):

```rust
// Dopo la registrazione: link firmato con scadenza alla mail dichiarata.
Auth::send_verification(&user).await?;

// Rotta di conferma: firma valida -> email_verified_at valorizzato.
route.get("/verify-email/{token}", auth::verify_email);
```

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
    password: PasswordHash::new(&input.password)?, // argon/bcrypt, sale incluso
}).await?;
// Da qui in poi solo l'hash viaggia: log, JSON e dump restano puliti.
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
hasati come le password e si revocano per singolo dispositivo dalla pagina
profilo, così la perdita di un telefono non brucia tutti gli accessi.

---

## 10.8 Cambiare password e coprire l'auth con i test

Il cambio password chiede tre cose insieme: quella attuale (contro chi usa
una sessione incustodita), la nuova con conferma, e l'invalidazione delle
altre sessioni alla fine. Senza il terzo passaggio, chi ha rubato una sessione
resta dentro dopo il cambio.

```rust
#[validate(authenticated)]
pub struct ChangePassword {
    #[validate(required)]
    pub current: String, // verificata contro l'hash, mai salvata
    #[validate(required, min_length(12), confirmed)]
    pub password: String, // richiede password_confirmation uguale
}

pub async fn update_password(
    user: CurrentUser,
    Valid(input): Valid<ChangePassword>,
) -> laravel::Result<Redirect> {
    Auth::check_password(&user, &input.current).await?; // 422 se sbagliata
    update!(user => { password: PasswordHash::new(&input.password)? }).await?;
    Auth::logout_others().await?; // solo questa sessione sopravvive
    Ok(redirect!(profile).with("success", "Password aggiornata."))
}
```

Nei test, l'auth si copre senza form: si crea l'utente con la factory, si
agisce con `acting_as` e si verifica sia il permesso sia il rifiuto.

```rust
#[tokio::test]
async fn solo_l_autore_modifica() {
    let app = TestApp::new().await;
    let autore = User::factory().create().await?;
    let terzo = User::factory().create().await?;
    let post = Post::factory().for_user(&autore).create().await?;

    // L'autore passa, il terzo riceve 403: entrambi i lati sotto test.
    app.put(&format!("/posts/{}", post.id), &json!({"title": "X"}))
        .acting_as(&autore).await.assert_ok();
    app.put(&format!("/posts/{}", post.id), &json!({"title": "Y"}))
        .acting_as(&terzo).await.assert_forbidden();
}
```



Una nota sul remember me: comodità contro superficie d'attacco. Offrilo come
scelta esplicita con casella da spuntare, mai come default silenzioso, e con
durata dichiarata nelle impostazioni. Sui dispositivi condivisi l'utente deve
poter chiudere tutto da remoto, e deve trovare il pulsante senza cercarlo.

> Il capitolo successivo mostra cosa vede l'utente: pagine Inertia, viste
> classiche e tutti i messaggi che escono dall'app (mail, notifiche, file).
