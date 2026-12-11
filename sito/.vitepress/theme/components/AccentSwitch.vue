<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { withBase } from 'vitepress'

interface Accent {
  name: string
  hex: string
}

// Tutti i 14 accenti Catppuccin (esadecimale del flavour mocha).
// `mauve` è il default ed è già incluso nel bundle: gli altri 13
// vivono in public/accents e vengono caricati solo alla scelta.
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
const open = ref(false)

const currentHex = computed(
  () => ACCENTS.find((a) => a.name === current.value)?.hex ?? ACCENTS[3].hex,
)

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

function onDocumentClick(event: MouseEvent) {
  const root = document.querySelector('.accent-picker')
  if (root && !root.contains(event.target as Node)) open.value = false
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') open.value = false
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
  document.addEventListener('click', onDocumentClick)
  document.addEventListener('keydown', onKeydown)
})

onUnmounted(() => {
  document.removeEventListener('click', onDocumentClick)
  document.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <div class="accent-picker">
    <button
      type="button"
      class="accent-button"
      :class="{ open }"
      :title="`Accento: ${current}. Clicca per cambiare.`"
      :aria-label="`Colore d'accento: ${current}. Cambia accento`"
      :aria-expanded="open"
      aria-haspopup="menu"
      @click="open = !open"
    >
      <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
        <path
          fill="none"
          :stroke="currentHex"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          d="M12 2.7s6.5 7 6.5 11.3a6.5 6.5 0 0 1-13 0C5.5 9.7 12 2.7 12 2.7Z"
        />
        <circle cx="12" cy="14" r="2.2" :fill="currentHex" />
      </svg>
    </button>

    <Transition name="accent-menu">
      <div v-if="open" class="accent-menu" role="menu" aria-label="Scegli l'accento">
        <button
          v-for="a in ACCENTS"
          :key="a.name"
          type="button"
          role="menuitemradio"
          :aria-checked="current === a.name"
          class="accent-item"
          :class="{ active: current === a.name }"
          @click="applyAccent(a.name), (open = false)"
        >
          <span class="dot" :style="{ backgroundColor: a.hex }" aria-hidden="true" />
          <span class="label">{{ a.name }}</span>
          <svg
            v-if="current === a.name"
            class="check"
            viewBox="0 0 24 24"
            width="14"
            height="14"
            aria-hidden="true"
          >
            <path
              fill="none"
              stroke="currentColor"
              stroke-width="2.4"
              stroke-linecap="round"
              stroke-linejoin="round"
              d="M20 6 9 17l-5-5"
            />
          </svg>
        </button>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.accent-picker {
  position: relative;
  display: flex;
  align-items: center;
  margin: 0 2px;
}

.accent-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  padding: 0;
  background: transparent;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  opacity: 0.9;
  transition:
    opacity 0.15s ease,
    background-color 0.15s ease;
}

.accent-button:hover {
  opacity: 1;
  background: var(--vp-c-default-soft);
}

.accent-button.open {
  background: var(--vp-c-default-soft);
}

.accent-menu {
  position: absolute;
  top: calc(100% + 10px);
  right: 0;
  min-width: 180px;
  max-height: 320px;
  overflow-y: auto;
  padding: 6px;
  background: var(--vp-c-bg-soft);
  border: 1px solid var(--vp-c-divider);
  border-radius: 10px;
  box-shadow: var(--vp-shadow-3);
  z-index: 40;
}

.accent-item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 7px 10px;
  background: transparent;
  border: 0;
  border-radius: 6px;
  color: var(--vp-c-text-1);
  font-size: 13px;
  cursor: pointer;
}

.accent-item:hover {
  background: var(--vp-c-default-soft);
}

.accent-item .label {
  text-transform: capitalize;
}

.accent-item .dot {
  width: 12px;
  height: 12px;
  flex: none;
  border-radius: 50%;
  border: 1px solid var(--vp-c-divider);
}

.accent-item .check {
  margin-left: auto;
  color: var(--vp-c-brand-1);
}

.accent-menu-enter-active,
.accent-menu-leave-active {
  transition:
    opacity 0.15s ease,
    transform 0.15s ease;
}

.accent-menu-enter-from,
.accent-menu-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
</style>
