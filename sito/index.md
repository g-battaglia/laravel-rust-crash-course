---
layout: home
title: Laravel Rust Crash Course
description: Guida italiana a Laravel Rust, dalla sintassi del linguaggio alle applicazioni web in produzione.
---

<HomeIntro>

```rust:no-line-numbers
pub async fn index()
    -> laravel::Result<Json<Vec<User>>>
{
    let users = User::all().await?;
    Ok(Json(users))
}
```

</HomeIntro>

<section class="framework-intro" aria-labelledby="framework-title">
  <h2 id="framework-title">Cos'è Laravel Rust?</h2>
  <p>Un framework web costruito su Axum e Tokio. Integra routing, validazione, ORM, autenticazione, code di lavoro e strumenti di test, con API tipizzate e asincrone.</p>
  <p>Le rotte collegano le richieste HTTP agli handler; i modelli rappresentano i dati e le migrazioni definiscono lo schema del database. Il framework gestisce anche le attività in background e la configurazione dell'applicazione.</p>
</section>
