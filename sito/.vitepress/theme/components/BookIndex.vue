<script setup lang="ts">
import { computed } from 'vue'
import { useData, withBase } from 'vitepress'
import type { DefaultTheme } from 'vitepress'

const { theme } = useData<DefaultTheme.Config>()

// L'indice della home usa la stessa struttura della sidebar.
const groups = computed(() => {
  const sidebar = theme.value.sidebar
  if (!sidebar || Array.isArray(sidebar)) return []
  const chapters = sidebar['/capitoli/']
  return Array.isArray(chapters) ? chapters : chapters?.items ?? []
})
</script>

<template>
  <section class="book-index" aria-labelledby="book-index-title">
    <h2 id="book-index-title">Indice</h2>
    <div class="book-index-grid">
      <section v-for="group in groups" :key="group.text" class="book-index-group">
        <h3>{{ group.text }}</h3>
        <ul>
          <li v-for="chapter in group.items" :key="chapter.link">
            <a :href="withBase('/capitoli/' + chapter.link)">{{ chapter.text }}</a>
          </li>
        </ul>
      </section>
    </div>
  </section>
</template>

<style scoped>
.book-index {
  padding-top: 1.75rem;
  border-top: 1px solid var(--vp-c-divider);
}
.book-index h2 {
  margin: 0 0 1.5rem;
  padding: 0;
  border: 0;
  font-size: 1.375rem;
}
.book-index-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 2rem 3rem;
}
.book-index-group h3 {
  margin: 0 0 .5rem;
  font-size: .9375rem;
  font-weight: 600;
  color: var(--vp-c-text-2);
}
.book-index-group ul {
  list-style: none;
  padding: 0;
  margin: 0;
}
.book-index-group li {
  margin: 0;
}
.book-index-group a {
  display: block;
  padding: .375rem 0;
  font-size: 1rem;
  line-height: 1.5;
  text-decoration: none;
  color: var(--vp-c-text-1);
  font-weight: 400;
}
.book-index-group a:hover {
  color: var(--vp-c-brand-1);
  text-decoration: underline;
}
@media (max-width: 36rem) {
  .book-index-grid { grid-template-columns: 1fr; gap: 1.5rem; }
}
</style>
