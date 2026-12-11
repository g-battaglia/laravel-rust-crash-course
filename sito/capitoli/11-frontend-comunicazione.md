---
title: "Capitolo 11 — Frontend e comunicazione: Inertia, viste, mail, file"
book: "Laravel Rust Crash Course"
lang: it
---

# Capitolo 11 — Frontend e comunicazione: Inertia, viste, mail, file

> **Obiettivo:** mostrare pagine nel browser e far uscire messaggi e file
> dall'app senza assemblare servizi esterni a mano.
> **Alla fine saprai:** renderizzare con Inertia e viste classiche, spedire mail
> e notifiche, archiviare file e chiamare API esterne.

I progetti nuovi nascono con React, TypeScript, Tailwind e Vite Plus già
cablati. Chi preferisce HTML server-rendered usa le viste; gli altri passano
da Inertia senza scrivere un'API separata per il proprio frontend.

---

## 11.1 Inertia: il backend decide, React disegna

L'handler ritorna una pagina con nome e props, Inertia la porta al componente
omonimo senza ricaricare il documento:

```rust
// GET /posts: nome pagina + dati, niente serializzazione manuale.
pub async fn index() -> laravel::Result<Page> {
    let posts = Post::query().scope(Post::published).limit(20).get().await?;
    Ok(inertia::render("Posts/Index", props! { posts }))
}
```

```tsx
// resources/js/pages/Posts/Index.tsx
type Post = { id: number; title: string; slug: string };

export default function Index({ posts }: { posts: Post[] }) {
  return (
    <ul>
      {posts.map((p) => (
        <li key={p.id}>
          <a href={`/posts/${p.slug}`}>{p.title}</a>
        </li>
      ))}
    </ul>
  );
}
```

La convenzione dei nomi fa il resto: `Posts/Index` cerca `pages/Posts/Index.tsx`,
`Error.tsx` mostra le pagine di errore dell'app. Le props viaggiano come JSON,
quindi valgono le stesse regole del Capitolo 06 sui campi sensibili. I form si
inviano con gli helper Inertia: validazione fallita significa errori per campo
nella pagina, senza codice dedicato.

Il rendering server-side (SSR) prerenderizza le pagine per SEO e primo paint:
`npm run build:ssr` produce il bundle in `bootstrap/ssr/`, eseguito con
`node bootstrap/ssr/app.js` accanto all'app Rust e attivato da `INERTIA_SSR=true`.

---

## 11.2 Viste classiche e metadata

Per pagine senza interattività (landing, email HTML, documenti, RSS) le viste
restano la via più corta:

```rust
// resources/views/ contiene il documento root app.html e le viste.
pub async fn landing() -> laravel::Result<View> {
    Ok(view!("landing", props! { features }))
}
```

Layout condiviso, partial per gli spezzoni ripetuti, escape di default contro
XSS con output grezzo solo dove voluto. Gli head metadata per rotta o per gruppo
(titolo, descrizione, Open Graph) vivono con le rotte, così ogni pagina pubblica
ha i suoi tag senza duplicarli nei template.

---

## 11.3 Mail: mailable, code e template

```rust
// src/mail/welcome.rs: cosa contiene la mail di benvenuto.
pub struct WelcomeMail {
    pub user: User,
}

impl Mailable for WelcomeMail {
    fn subject(&self) -> &str {
        "Benvenuto nel gestionale"
    }
    fn template(&self) -> &str {
        "mail.welcome" // resources/views/mail/welcome.html
    }
}

// Invio immediato o in coda (consigliato: non far aspettare la request).
Mail::to(&user.email).send(WelcomeMail { user }).await?; // subito
Mail::to(&user.email).queue(WelcomeMail { user }).await?; // via queue, Capitolo 12
```

In locale il driver log scrive le mail nei log invece di spedirle: si verifica
contenuto e link senza toccare caselle vere. I template usano le viste del
§11.2 con layout dedicato (tabelle per i client mail, niente flex). Allegati,
copie nascoste e mittenti per categoria si dichiarano sul mailable, così ogni
mail dell'app si revisiona aprendo un file solo.

---

## 11.4 Notifiche multicanale e messaggi brevi

Quando lo stesso evento deve raggiungere l'utente dove si trova (mail per i
riassunti, database per il campanello in app, Slack o SMS per le urgenze), le
notifiche instradano un contenuto su più canali:

```rust
// Ordine spedito: campanello in app + mail di riepilogo.
Notifica::ordine_spedito(&ordine)
    .via([Canale::Database, Canale::Mail])
    .send(&user)
    .await?;
```

Ogni canale ha driver e template propri; l'utente sceglie le preferenze e il
codice non cambia. Slack copre gli avvisi operativi al team, gli SMS i codici
e le scadenze dove la mail non basta. Le notifiche marcate come lette guidano
il badge del frontend senza query dedicate.

---

## 11.5 Storage: file degli utenti senza path traversal

```rust
// Upload da form validato: tipo e dimensione controllati dalle regole.
pub async fn upload(Valid(input): Valid<AvatarInput>) -> laravel::Result<Redirect> {
    let path = Storage::put("avatars", input.avatar).await?;
    update!(user => { avatar_path: path }).await?;
    Ok(redirect!(profile))
}

// URL per mostrare o scaricare: firmati e con scadenza per i privati.
let url = Storage::url(&path)?; // pubblico, cacheabile
let temp = Storage::temporary_url(&path, Duration::hours(1))?; // privato
```

Il disco locale va bene in sviluppo; in produzione con più istanze serve un
backend condiviso (S3-compatibile) altrimenti un server non vede i file
dell'altro. I nomi dei file non includono mai input utente grezzo: il percorso
lo costruisce lo storage, l'originale resta un metadato. Le pulizie (avatar
sostituiti, export scaduti) girano come job schedulati del Capitolo 12.

Per i file che contano (contratti, fatture, identità verificate) attiva il
versionamento del bucket invece di sovrascrivere: ogni upload resta recuperabile
e la cronologia fa da audit trail. Le cancellazioni richieste per privacy
cancellano davvero tutte le versioni, con un job dedicato che ne registra
l'avvenuta esecuzione.

---

## 11.6 Chiamare API esterne: client HTTP integrato

```rust
// Client con pool, timeout e retry: registrato una volta nel container.
let report: Report = client
    .get("https://partner.example.com/api/status")
    .timeout(Duration::seconds(5))
    .retry(3) // backoff automatico sui 5xx e sui timeout
    .send::<Report>()
    .await?;
```

Il parallelo è `httpx` con `AsyncClient` e `tenacity`: qui pool e retry stanno
nella configurazione invece che sparsi nei `try`. Gli errori di rete diventano
errori tipizzati che l'handler propaga con `?`; i circuit breaker e le code di
fallback per i provider critici vivono nei job del Capitolo 12, non negli handler.

Quando il provider ha un fallback accettabile (cache recente, valore di default
segnalato), il codice lo dichiara invece di nasconderlo:

```rust
// Meteo per la dashboard: se il provider tace, ultima lettura con avviso di vetustà.
match client.get(url).timeout(Duration::seconds(3)).send::<Meteo>().await {
    Ok(meteo) => mostra(meteo.fresco()),
    Err(e) => {
        log::warn!(errore = %e, "meteo non raggiungibile, uso cache");
        mostra(Cache::get("meteo:ultimo").await?.stale())
    }
}
```

Il `match` al posto di `?` serve nei punti dove l'errore ha una risposta
operativa, non dove va solo registrato. Ogni chiamata esterna ha timeout
(perché il default infinito congela i worker), un budget di retry (perché i
provider hanno picchi), e un proprietario nei log (perché alle 3 di notte
qualcuno deve capire quale integrazione è caduta).

---

## 11.7 Form Inertia: invio, errori e vecchio input

Il ciclo completo di un form merita di essere visto dalle due parti. Lato
server l'handler valida e rimanda indietro; lato client `useForm` tiene
valori, errori e stato di invio senza `useState` sparsi.

```rust
// POST /posts: input invalido = ritorno con errori per campo e valori inviati.
pub async fn store(Valid(input): Valid<NewPost>) -> laravel::Result<Redirect> {
    let post = create!(Post { ..input }).await?;
    Ok(redirect!(show, &post).with("success", "Post creato!"))
}
```

```tsx
// resources/js/pages/Posts/Create.tsx
import { useForm } from "@inertiajs/react";

export default function Create() {
  // Valori, errori per campo e flag di invio in un solo hook.
  const { data, setData, post, errors, processing } = useForm({
    title: "",
    body: "",
  });

  return (
    <form onSubmit={(e) => { e.preventDefault(); post("/posts"); }}>
      <input value={data.title} onChange={(e) => setData("title", e.target.value)} />
      {/* L'errore del campo appare sotto il campo, come in ogni form curato. */}
      {errors.title && <p className="error">{errors.title}</p>}
      <textarea value={data.body} onChange={(e) => setData("body", e.target.value)} />
      {errors.body && <p className="error">{errors.body}</p>}
      <button disabled={processing}>Salva</button>
    </form>
  );
}
```

Il flash `success` del redirect si legge nelle props condivise una volta sola:
mostrato e dimenticato. Per gli endpoint API puri lo stesso input invalido
produce 422 JSON, così web e API condividono regole con esiti diversi.

## 11.8 Upload, Slack e SMS: i dettagli che evitano incidenti

Gli upload si validano come gli altri campi, con regole su tipo e peso prima
che il file tocchi lo storage definitivo:

```rust
#[laravel::input]
pub struct AvatarInput {
    #[validate(required, image, max_size(2048))] // solo immagini, max 2 MB
    pub avatar: UploadedFile,
}
```

Le immagini oltre soglia vanno ridimensionate in un job (Capitolo 12) invece
che nella richiesta: l'utente vede subito l'anteprima, il worker produce i
formati. I documenti (PDF, CSV) seguono la stessa strada con regole `mimes`
mirate alla categoria attesa, mai con liste aperte.

Per gli avvisi operativi al team, Slack resta il canale più letto:

```rust
// Deploy completato, coda oltre soglia, pagamento fallito: il team lo vede subito.
Notifica::deploy_completato(&release)
    .via([Canale::Slack])
    .send_canale("#deploy")
    .await?;
```

Gli SMS si riservano a ciò che non può aspettare la mail (codici di verifica,
scadenze con conseguenze): costano per messaggio e svegliano la gente, quindi
ogni SMS ha un motivo scritto nel template e un limite di frequenza per
destinatario.



Quando il frontend cresce, la trappola è duplicare in TypeScript le regole già
scritte in Rust. Tieni la validazione vera sul server e usa quella client solo
per il feedback immediato: due sorgenti di verità divergono al primo refactor.

> Il capitolo successivo copre il lavoro fuori richiesta: cache, code, eventi,
> comandi, schedulazioni, realtime e tutto ciò che serve per testare e pubblicare.
