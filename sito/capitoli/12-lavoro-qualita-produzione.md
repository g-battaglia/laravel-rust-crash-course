---
title: "Job, test e produzione"
book: "Laravel Rust Crash Course"
lang: it
---

# Job, test e produzione

Un job è un'unità di lavoro che può essere accodata ed eseguita da un worker, un processo separato dall'handler HTTP. È utile quando un'attività, come l'invio di una mail, non deve ritardare la risposta al browser. La cache conserva valori riutilizzabili, mentre gli eventi permettono a più listener di reagire a un fatto dell'applicazione.

In Python si ricorre spesso a Celery, Redis e a uno scheduler. Laravel Rust integra strumenti per questi compiti con la configurazione dell'applicazione, oltre a helper per test, logging e deploy.

---

## 12.1 Cache: ricordare per non ricalcolare

```rust
// Ricorda per un'ora: la chiusura gira solo se la chiave manca.
let stats = Cache::remember("dashboard:stats", Duration::hours(1), || async {
    calcola_statistiche().await
}).await?;

// Invalidazione mirata dopo le scritture che cambiano il risultato.
Cache::forget("dashboard:stats").await?;
```

Il driver memory basta in locale; in produzione con più istanze serve Redis o
un backend condiviso, altrimenti ogni server ricalcola per sé. Le chiavi
includono versione e tenant (`v2:tenant-7:stats`) così deploy e clienti non si
pestano. Le pagine pubbliche con header di cache si servono da CDN senza
toccare l'app; i dati per utente non si mettono mai in chiavi condivise.

---

## 12.2 Code e job: il lavoro lento fuori dalla richiesta

```rust
// src/jobs/resize_avatar.rs
pub struct ResizeAvatar {
    pub user_id: i64,
}

impl Job for ResizeAvatar {
    // Il worker esegue questo, con retry e backoff sui fallimenti.
    async fn handle(&self) -> laravel::Result<()> {
        let user = User::find(self.user_id).await?;
        ridimensiona(user.avatar_path).await?;
        Ok(())
    }
}

// Nell'handler: risposta subito, lavoro dopo.
pub async fn upload(Valid(input): Valid<AvatarInput>) -> laravel::Result<Redirect> {
    let user = salva_avatar(input).await?;
    ResizeAvatar { user_id: user.id }.dispatch().await?; // accoda e prosegui
    Ok(redirect!(profile).with("success", "Avatar in elaborazione!"))
}
```

`laravel dev` avvia un worker in locale; in produzione i worker gestiti
scalano con la coda. I job idempotenti (stesso input, stesso effetto anche se
rieseguiti) sopravvivono ai retry senza duplicare effetti. Code separate per
priorità (mail transazionali prima degli export) e job schedulati per i
ricalcoli notturni completano il quadro.

---

## 12.3 Eventi e listener: disaccoppiare le reazioni

```rust
// L'ordine non sa chi deve reagire: emette e basta.
event(OrderPlaced { order_id }).await?;

// src/events/: un listener per reazione, registrati in app.
pub async fn invia_conferma(e: OrderPlaced) -> laravel::Result<()> { /* mail */ }
pub async fn aggiorna_magazzino(e: OrderPlaced) -> laravel::Result<()> { /* stock */ }
pub async fn traccia_analytics(e: OrderPlaced) -> laravel::Result<()> { /* metriche */ }
```

Aggiungere una reazione (fattura elettronica, programma fedeltà) significa
aggiungere un listener, mai toccare il codice dell'ordine. I listener lenti
girano in coda, quelli critici subito; nei test si spengono per non toccare
servizi veri.

---

## 12.4 Console e schedulazioni: comandi e cron in codice

```bash
laravel make:command RicalcolaStatistiche # crea src/console/...
laravel ricalcola:statistiche --tenant=7 # esecuzione manuale
laravel list # tutti i comandi, con descrizione
```

```rust
// src/console/schedule.rs: il cron vive nel repository, versionato come il resto.
schedule.daily("02:00", RicalcolaStatistiche); // ogni notte
schedule.hourly(PulisciExportScaduti); // ogni ora
schedule.weekly("mon 06:00", InviaReportSettimanale); // il lunedì
```

Ogni esecuzione registra output e durata: i task silenziosi che falliscono da
mesi si notano dai log, non dalle lamentele. I comandi distruttivi chiedono
conferma e accettano `--force` solo in non interattivo.

---

## 12.5 Realtime: broadcast, WebSocket e concorrenza

Per aggiornamenti live (notifiche, stato ordini, dashboard operative) i canali
broadcast spingono eventi verso il browser senza polling:

```rust
// Il magazzino completa il reso: i client in ascolto lo vedono subito.
broadcast(OrderStatusChanged { order_id, stato }).await?;
```

I WebSocket gestiti coprono i casi bidirezionali (chat, editing condiviso).
I workflow orchestrano processi lunghi a più passi con retry e compensazioni
(provisioning, importazioni complesse), mentre i task concorrenti e i processi
OS isolano lavoro parallelo e comandi esterni con timeout e sandbox.

---

## 12.6 Funzioni utili: date, stringhe, feature flag, file system

Le date usano `Timestamp` con fusi e serializzazione coerente; le stringhe
hanno helper per slug, troncamenti ed estratti; la lotteria (`Lottery`) campiona
percentuali per rollout graduali; i feature flag accendono funzioni per
sottogruppi prima del rilascio generale. Il resto (filesystem, processi,
paginazione delle query grezze, Redis diretto per contatori e leaderboard)
vive nei moduli utility con la stessa configurazione tipizzata del resto.

---

## 12.7 Test: helper HTTP, fabbriche e falsi

```rust
// tests/crea_post.rs
use app::models::{Post, User};
use laravel::testing::prelude::*;

#[laravel::test]
async fn un_utente_crea_un_post(app: Application) -> laravel::Result<()> {
    let user = User::factory().create().await?;

    app.post("/posts")
        .acting_as(&user)
        .form([("title", "Ciao"), ("body", "Contenuto vero")])
        .await
        .assert_redirect();

    assert!(Post::query().filter(Post::title.eq("Ciao")).exists().await?);
    Ok(())
}
```

Le abitudini che contano: database transazionale o ricreato per test, così
l'ordine di esecuzione non cambia gli esiti; fake di queue e mail per non
spedire niente di vero; factory con override per i casi limite (`admin()`,
`published()`). I test delle policy provano entrambi i lati (permesso e
negato), quelli delle API controllano status e chiavi del JSON, quelli dei job
verificano effetti e idempotenza rieseguendo.

```rust
// WelcomeMail è il mailable definito dall'applicazione.
use laravel::mail;
use laravel::testing::prelude::*;

#[laravel::test]
async fn la_mail_di_benvenuto_parte_in_coda(app: Application) {
    let mail = mail::fake();

    app.post("/register")
        .form([
            ("name", "Ada"), ("email", "ada@esempio.it"),
            ("password", "password-di-test"),
            ("password_confirmation", "password-di-test"),
        ])
        .await
        .assert_redirect();

    mail.assert_queued::<WelcomeMail>();
}
```

---

## 12.8 Errori, log e tracing: capire cosa è successo

Gli handler ritornano `laravel::Result`: l'errore risale tipizzato e il
framework lo rende come pagina, JSON o redirect secondo la rotta. Le pagine di
errore dedicate (`Error.tsx`) spiegano in lingua utente; i dettagli tecnici
restano nei log. Con `APP_DEBUG=true` (solo locale) la pagina mostra rotta e
cause per debuggare in fretta.

```rust
// Log strutturati: livello, contesto e niente dati sensibili.
log::info!(user_id = user.id, "ordine completato");
log::warn!(tentativi = 3, "provider lento, passo al fallback");
```

Il tracing segue una richiesta tra handler, query e job con lo stesso id di
correlazione: il 500 misterioso si ricostruisce senza incrociare timestamp a
mano. In produzione i log vanno su stdout per il collector della piattaforma,
con retention e alert sugli errori nuovi, non su quelli noti.

---

## 12.9 Deploy: checklist e opzioni

```bash
npm run build # asset ottimizzati in public/build/
cargo run --release # prova locale del binario di produzione
```

Prima di esporre:

1. `APP_ENV=production`, `APP_DEBUG=false` (errori sobri, niente stack ai visitatori).
2. Segreti come env del server: database, mail, chiavi provider, `APP_KEY`.
3. `laravel migrate` al deploy: schema aggiornato prima del traffico.
4. Health check `/up` puntato dal monitor e dal load balancer.
5. Worker, schedulatore e SSR (se usato) avviati accanto all'app.
6. Backup del database provati con restore, non solo schedulati.

Laravel Cloud copre tutto questo con deploy da git, autoscaling, preview per
PR, database e code gestiti. Su VPS o container propri servono reverse proxy
TLS, systemd o supervisord per i processi e log rotation. In entrambi i casi
la prima verifica dopo il deploy è manuale: login, scrittura, mail di prova
e `/up`.

Ogni deploy prepara anche la via del ritorno: migrazioni reversibili dove il
dato lo permette, backup ripristinabile prima delle migrazioni distruttive e
versione precedente del binario pronta al rollback. La regola è semplice: se
tornare indietro richiede improvvisazione, il deploy non è finito. Le release
con migrazioni distruttive viaggiano in due tempi (prima codice compatibile
con vecchio e nuovo schema, poi pulizia), così nessun istante ha codice e
schema in disaccordo.

---

## 12.10 Concorrenza, processi esterni e rollout graduale

Quando due chiamate esterne sono indipendenti, attenderle in concorrenza può ridurre la latenza rispetto a eseguirle in sequenza. La macro `tokio::try_join!` attende entrambi i risultati oppure restituisce il primo errore:

```rust
// Preventivo voli + hotel in parallelo: il totale aspetta il più lento, non la somma.
let (voli, hotel) = tokio::try_join!(
    partnervoli(&date),
    partnerhotel(&date)
)?;
```

I processi del sistema operativo (conversione video, OCR, script legacy) girano
isolati con timeout e limiti di memoria: se il binario esterno si pianta, muore
lui e non il worker. Output e codice di uscita finiscono nei log del job che
li ha lanciati.

Un feature flag consente di abilitare una funzionalità per una parte degli utenti. `Lottery::odds(1, 20).draw()` effettua un'estrazione con probabilità del 5% a ogni chiamata. Per mantenere lo stesso risultato per utente, l'estrazione deve avvenire nella definizione di un flag: Laravel memorizza il valore risolto.

```rust
// src/features.rs
use laravel::feature::flag;
use laravel::lottery::Lottery;
use crate::models::User;

#[flag]
pub fn new_search(_user: &User) -> bool {
    Lottery::odds(1, 20).draw()
}
```

Nell'handler, il controllo `user.features().active(features::new_search).await?` restituisce il valore del flag per l'utente. Con lo store database occorre prima creare la tabella delle feature. Cambiare la percentuale nella funzione non modifica automaticamente i valori già memorizzati.



> Da qui in poi il libro diventa riferimento: le appendici raccolgono la
> cheat-sheet FastAPI contro Laravel e gli errori tipici con le relative correzioni.
