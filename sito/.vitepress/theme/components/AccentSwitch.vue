<script setup lang="ts">
import { ref, nextTick, onMounted, onUnmounted, watch } from 'vue'
import { useData, withBase } from 'vitepress'

const ACCENTS = [
  'rosewater', 'flamingo', 'pink', 'mauve', 'red', 'maroon', 'peach',
  'yellow', 'green', 'teal', 'sky', 'sapphire', 'blue', 'lavender',
] as const
type Accent = typeof ACCENTS[number]
const DEFAULT_ACCENT: Accent = 'mauve'
const STORAGE_KEY = 'lrcc-accent'

const { isDark, page } = useData()
const current = ref<Accent>(DEFAULT_ACCENT)
const open = ref(false)
const root = ref<HTMLElement>()
const trigger = ref<HTMLButtonElement>()

function applyAccent(name: Accent) {
  current.value = name
  try { localStorage.setItem(STORAGE_KEY, name) } catch { /* Facoltativo. */ }
  // Mauve è incluso nel bundle; gli altri fogli sono risorse locali.
  document.querySelectorAll('link[data-ctp-accent]').forEach(el => el.remove())
  if (name === DEFAULT_ACCENT) return
  const link = document.createElement('link')
  link.rel = 'stylesheet'
  link.dataset.ctpAccent = name
  link.href = withBase(`/accents/mocha-${name}.css`)
  document.head.appendChild(link)
}

function close(restoreFocus = false) {
  open.value = false
  if (restoreFocus) nextTick(() => trigger.value?.focus())
}

function onDocumentClick(event: MouseEvent) {
  if (!root.value?.contains(event.target as Node)) close()
}

function onKeydown(event: KeyboardEvent) {
  if (open.value && event.key === 'Escape') close(true)
}

onMounted(() => {
  let saved: string | null = null
  try { saved = localStorage.getItem(STORAGE_KEY) } catch { /* Facoltativo. */ }
  const accent = ACCENTS.find(name => name === saved)
  if (accent) applyAccent(accent)
  document.addEventListener('click', onDocumentClick)
  document.addEventListener('keydown', onKeydown)
})

watch(() => page.value.relativePath, () => close())
onUnmounted(() => {
  document.removeEventListener('click', onDocumentClick)
  document.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <div ref="root" class="accent-picker">
    <button
      ref="trigger"
      type="button"
      class="appearance-button"
      :aria-expanded="open"
      aria-label="Aspetto del sito"
      title="Aspetto del sito"
      aria-controls="book-appearance-panel"
      @click="open = !open"
    >
      <!-- Un'unica icona neutra per tutte le impostazioni del tema. -->
      <svg v-if="isDark" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M20.9 13.35A9 9 0 0 1 10.65 3.1 9 9 0 1 0 20.9 13.35Z" />
      </svg>
      <svg v-else viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true">
        <circle cx="12" cy="12" r="4" />
        <path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42" />
      </svg>
    </button>
    <div v-if="open" id="book-appearance-panel" class="appearance-panel" role="group" aria-label="Impostazioni aspetto">
      <div class="panel-title">Aspetto</div>
      <div class="mode-options" role="group" aria-label="Modalità">
        <button type="button" :aria-pressed="!isDark" @click="isDark = false">Chiaro</button>
        <button type="button" :aria-pressed="isDark" @click="isDark = true">Scuro</button>
      </div>
      <div class="accent-heading">Colore d'accento</div>
      <div class="accent-grid" role="group" aria-label="Colori Catppuccin">
        <button
          v-for="name in ACCENTS"
          :key="name"
          type="button"
          class="accent-option"
          :aria-pressed="current === name"
          :title="name"
          :style="{ '--swatch': `var(--ctp-${isDark ? 'mocha' : 'latte'}-${name})` }"
          @click="applyAccent(name)"
        >
          <span class="swatch" aria-hidden="true" />
          <span>{{ name }}</span>
          <svg v-if="current === name" class="check" viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="m3 8 3 3 7-7" /></svg>
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.accent-picker { position: relative; flex: none; margin-inline-start: .5rem; }
.appearance-button {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 6px;
  color: var(--vp-c-text-2);
}
.appearance-button:hover, .appearance-button[aria-expanded='true'] { color: var(--vp-c-text-1); background: var(--vp-c-default-soft); }
.appearance-panel {
  position: absolute;
  top: calc(100% + 12px);
  right: 0;
  width: min(18rem, calc(100vw - 2rem));
  padding: 14px;
  background: var(--vp-c-bg);
  border: 1px solid var(--vp-c-divider);
  border-radius: 10px;
  box-shadow: var(--vp-shadow-3);
  white-space: normal;
  z-index: 50;
}
.panel-title { font-size: .875rem; font-weight: 600; margin-bottom: 10px; }
.mode-options { display: grid; grid-template-columns: 1fr 1fr; gap: 3px; background: var(--vp-c-bg-soft); padding: 3px; border-radius: 6px; }
.mode-options button { font-size: .8125rem; padding: 5px 8px; border: 1px solid transparent; border-radius: 4px; color: var(--vp-c-text-2); }
.mode-options button[aria-pressed='true'] { background: var(--vp-c-bg); border-color: var(--vp-c-divider); color: var(--vp-c-text-1); }
.accent-heading { margin: 14px 0 7px; padding-top: 12px; border-top: 1px solid var(--vp-c-divider); font-size: .75rem; color: var(--vp-c-text-2); }
.accent-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 3px; }
.accent-option { display: flex; align-items: center; gap: 7px; min-height: 32px; padding: 5px 7px; border-radius: 5px; font-size: .75rem; text-transform: capitalize; text-align: left; color: var(--vp-c-text-1); }
.accent-option:hover, .accent-option[aria-pressed='true'] { background: var(--vp-c-default-soft); }
.swatch { width: 12px; height: 12px; flex: 0 0 12px; background: var(--swatch); border-radius: 50%; }
.check { margin-left: auto; color: var(--vp-c-brand-1); flex: none; }
button:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
</style>
