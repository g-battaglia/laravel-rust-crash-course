<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useData } from 'vitepress'
import {
  DEFAULT_READING_SIZE,
  READING_SIZES,
  READING_SIZE_KEY,
  normalizeReadingSize,
  type ReadingSize,
} from '../reading-size'

const { page, frontmatter } = useData()
const visible = computed(() => !page.value.isNotFound && frontmatter.value.layout !== 'home')
const size = ref<ReadingSize>(DEFAULT_READING_SIZE)
const index = computed(() => READING_SIZES.indexOf(size.value))

function applySize(value: ReadingSize) {
  size.value = value
  document.documentElement.dataset.readingSize = String(value)
  try { localStorage.setItem(READING_SIZE_KEY, String(value)) } catch { /* Facoltativo. */ }
}

function changeSize(direction: -1 | 1) {
  const next = READING_SIZES[index.value + direction]
  if (next !== undefined) applySize(next)
}

function onKeydown(event: KeyboardEvent) {
  if (!visible.value || event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey || event.isComposing) return
  // Lascia intatte le scorciatoie native del browser e i campi di ricerca.
  const target = event.target
  if (target instanceof HTMLElement && (target.isContentEditable || target.closest('input, textarea, select, [role="textbox"], [role="dialog"]'))) return
  if (event.key !== '+' && event.key !== '-') return
  event.preventDefault()
  changeSize(event.key === '+' ? 1 : -1)
}

onMounted(() => {
  size.value = normalizeReadingSize(Number(document.documentElement.dataset.readingSize))
  document.addEventListener('keydown', onKeydown)
})
onUnmounted(() => document.removeEventListener('keydown', onKeydown))
</script>

<template>
  <div v-if="visible" class="reading-size" role="group" aria-label="Dimensione del testo">
    <button type="button" title="Riduci il testo (−)" aria-label="Riduci il testo" :disabled="index === 0" @click="changeSize(-1)">
      <span aria-hidden="true">A<span class="size-symbol">−</span></span>
    </button>
    <button type="button" class="size-value" title="Ripristina la dimensione originale" aria-label="Ripristina dimensione del testo" @click="applySize(DEFAULT_READING_SIZE)">
      {{ size }}%
    </button>
    <button type="button" title="Ingrandisci il testo (+)" aria-label="Ingrandisci il testo" :disabled="index === READING_SIZES.length - 1" @click="changeSize(1)">
      <span aria-hidden="true">A<span class="size-symbol">+</span></span>
    </button>
    <span class="reading-size-status" role="status">Dimensione del testo: {{ size }}%</span>
  </div>
</template>

<style scoped>
.reading-size { display: flex; align-items: center; flex: none; gap: 1px; margin-inline-start: .5rem; border: 1px solid var(--vp-c-divider); border-radius: 6px; padding: 2px; }
.reading-size button { min-width: 34px; min-height: 34px; display: grid; place-items: center; border-radius: 4px; color: var(--vp-c-text-2); font-size: .8125rem; font-weight: 600; }
.reading-size button:hover:not(:disabled) { background: var(--vp-c-default-soft); color: var(--vp-c-text-1); }
.reading-size button:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 1px; }
.reading-size button:disabled { opacity: .38; cursor: not-allowed; }
.reading-size .size-symbol { font-size: .75em; }
.reading-size .size-value { min-width: 40px; font-size: .6875rem; font-variant-numeric: tabular-nums; font-weight: 500; }
.reading-size-status { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
@media (max-width: 40rem) {
  .reading-size .size-value { display: none; }
  .reading-size { margin-inline-start: .25rem; }
}
@media (pointer: coarse) and (min-width: 40rem) {
  .reading-size button { min-width: 40px; min-height: 40px; }
}
</style>
