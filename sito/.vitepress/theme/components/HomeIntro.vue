<script setup lang="ts">
import { withBase } from 'vitepress'
</script>

<template>
  <section class="home-intro" aria-labelledby="intro-title">
    <div class="intro-copy">
      <h1 id="intro-title">Laravel Rust <span>Crash Course</span></h1>
      <p class="intro-lead">
        Una guida a Laravel Rust, dalla sintassi del linguaggio alla costruzione
        di applicazioni web complete. Esempi commentati, API del framework e
        spiegazioni da consultare durante lo sviluppo.
      </p>
      <div class="intro-actions">
        <a class="start-reading" :href="withBase('/capitoli/00-leggere-le-firme')">
          Inizia a leggere
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6" /></svg>
        </a>
      </div>
    </div>

    <figure class="code-preview" aria-label="Esempio di handler Laravel Rust">
      <div class="preview-header">
        <span class="preview-file">src/http/handlers/users.rs</span>
        <span class="preview-language">Rust</span>
      </div>
      <!-- Il codice dello stesso esempio è spiegato nel primo capitolo. -->
      <div class="preview-code">
        <slot />
      </div>
      <figcaption class="preview-caption">
        <div class="preview-type"><code>Result</code><span>Successo o errore</span></div>
        <div class="preview-type"><code>Json</code><span>Risposta JSON</span></div>
        <div class="preview-type"><code>Vec&lt;User&gt;</code><span>Lista di utenti</span></div>
      </figcaption>
    </figure>
  </section>
</template>

<style scoped>
.home-intro {
  display: grid;
  grid-template-columns: minmax(0, 1.08fr) minmax(0, 1fr);
  align-items: center;
  gap: clamp(2rem, 5vw, 4.5rem);
  padding: clamp(2.75rem, 5vw, 4.5rem) 0 clamp(2.75rem, 5vw, 4rem);
}
.intro-copy h1 {
  margin: 0;
  color: var(--vp-c-brand-1);
  font-size: clamp(2.5rem, 4.65vw, 3.8rem);
  line-height: 1.08;
  letter-spacing: -.043em;
  font-weight: 700;
}
.intro-copy h1 span { display: block; }
.intro-copy .intro-lead {
  max-width: 35rem;
  margin: 1.25rem 0 0;
  color: var(--vp-c-text-2);
  font-size: 1.0625rem;
  line-height: 1.65;
}
.intro-actions { display: flex; align-items: center; flex-wrap: wrap; gap: .875rem 1.125rem; margin-top: 1.75rem; }
.intro-actions .start-reading {
  display: inline-flex;
  gap: .65rem;
  align-items: center;
  padding: .7rem 1.1rem;
  border-radius: 7px;
  background: var(--vp-c-brand-1);
  color: var(--vp-button-brand-text);
  font-size: .9375rem;
  line-height: 1.5;
  font-weight: 600;
  text-decoration: none;
}
.intro-actions .start-reading:hover { background: var(--vp-c-brand-2); color: var(--vp-button-brand-hover-text); }
.code-preview {
  margin: 0;
  min-width: 0;
  overflow: hidden;
  background: var(--vp-c-bg-alt);
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
}
.preview-header { display: flex; align-items: center; justify-content: space-between; gap: .5rem; padding: .875rem 1.125rem; border-bottom: 1px solid var(--vp-c-divider); }
.preview-file { font-size: .75rem; font-family: var(--vp-font-family-mono); color: var(--vp-c-text-2); overflow-wrap: anywhere; line-height: 1.4; }
.preview-language { flex: none; font-size: .6875rem; color: var(--vp-c-text-3); }
.preview-code { min-width: 0; }
.preview-code :deep(div[class*='language-']) { margin: 0; border-radius: 0; background: none; }
.preview-code :deep(div[class*='language-'] > span.lang) { display: none; }
.preview-code :deep(pre) { margin: 0; padding: 1.25rem 1.125rem; }
.preview-code :deep(pre code) { font-size: clamp(.75rem, 1.05vw, .875rem); line-height: 1.8; }
.preview-caption { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); border-top: 1px solid var(--vp-c-divider); padding: .875rem 1.125rem; gap: .625rem; }
.preview-type { display: flex; flex-direction: column; gap: .375rem; min-width: 0; }
.preview-type code { width: fit-content; max-width: 100%; background: transparent; padding: 0; border-radius: 0; font-size: .8125rem; color: var(--vp-c-brand-1); overflow-wrap: anywhere; }
.preview-type span { font-size: .6875rem; line-height: 1.4; color: var(--vp-c-text-2); }
@media (max-width: 57rem) {
  .home-intro { grid-template-columns: 1fr; gap: 1.75rem; padding-top: 2.5rem; }
  .intro-copy h1 span { display: inline; }
  .code-preview { max-width: 36rem; }
  .preview-code :deep(pre code) { font-size: .875rem; }
}
@media (max-width: 28rem) {
  .intro-copy h1 span { display: block; }
  .intro-copy .intro-lead { font-size: 1rem; }
  .preview-header, .preview-caption { padding-inline: .875rem; }
  .preview-code :deep(pre) { padding-inline: .875rem; }
  .preview-code :deep(pre code) { font-size: .75rem; }
}
</style>
