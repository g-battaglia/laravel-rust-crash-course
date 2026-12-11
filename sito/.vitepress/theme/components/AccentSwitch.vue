<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { withBase } from 'vitepress'

interface Accent {
  name: string
  hex: string
}

// Tutti i 14 accenti Catppuccin (esadecimale del flavour mocha).
// `mauve` è il default ed è già incluso nel bundle: gli altri 13
// vivono in public/accents e vengono caricati alla scelta.
const ACCENTS: Accent[] = [
  { name: 'rosewater', hex: '#f5e0dc' },
  { name: 'flamingo', hex: '#f2cdcd' },
  { name: 'pink', hex: '#f5c2e7' },
  { name: 'mauve', hex: '#cba6f7' },
  { name: 'red', hex: '#f38ba8' },
  { name: 'maroon', hex: '#eba0ac' },
  { name: 'peach', hex: '#fab387' },
  { name: 'yellow', hex: '#f9e2af' },
  { name: 'green', hex: '#a6e3a1' },
  { name: 'teal', hex: '#94e2d5' },
  { name: 'sky', hex: '#89dceb' },
  { name: 'sapphire', hex: '#74c7ec' },
  { name: 'blue', hex: '#89b4fa' },
  { name: 'lavender', hex: '#b4befe' },
]

const STORAGE_KEY = 'lrcc-accent'
const DEFAULT_ACCENT = 'mauve'

const current = ref<string>(DEFAULT_ACCENT)

function applyAccent(name: string) {
  current.value = name
  try {
    localStorage.setItem(STORAGE_KEY, name)
  } catch {
    // Navigazione privata o storage bloccato: la scelta vale per la sessione.
  }
  document.querySelectorAll('link[data-ctp-accent]').forEach((el) => el.remove())
  // Il default è già nel bundle: niente <link> extra, niente flash di stile.
  if (name === DEFAULT_ACCENT) return
  const link = document.createElement('link')
  link.rel = 'stylesheet'
  link.setAttribute('data-ctp-accent', name)
  link.href = withBase(`/accents/mocha-${name}.css`)
  document.head.appendChild(link)
}

onMounted(() => {
  let saved: string | null = null
  try {
    saved = localStorage.getItem(STORAGE_KEY)
  } catch {
    saved = null
  }
  if (saved && saved !== DEFAULT_ACCENT && ACCENTS.some((a) => a.name === saved)) {
    applyAccent(saved)
  }
})
</script>

<template>
  <div class="accent-switch" role="group" aria-label="Colore d'accento">
    <button
      v-for="a in ACCENTS"
      :key="a.name"
      type="button"
      class="accent-dot"
      :class="{ active: current === a.name }"
      :style="{ backgroundColor: a.hex }"
      :title="a.name"
      :aria-label="`Accento ${a.name}`"
      @click="applyAccent(a.name)"
    />
  </div>
</template>

<style scoped>
.accent-switch {
  display: flex;
  align-items: center;
  gap: 5px;
  margin: 0 2px;
}

.accent-dot {
  width: 12px;
  height: 12px;
  padding: 0;
  border-radius: 50%;
  border: 1px solid var(--vp-c-divider);
  cursor: pointer;
  transition: transform 0.15s ease;
}

.accent-dot:hover {
  transform: scale(1.25);
}

.accent-dot.active {
  outline: 2px solid var(--vp-c-text-1);
  outline-offset: 2px;
}
</style>
