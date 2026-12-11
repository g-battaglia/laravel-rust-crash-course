// Shared by the static HTML bootstrap and the Vue appearance picker.
export const ACCENTS = [
  'rosewater', 'flamingo', 'pink', 'mauve', 'red', 'maroon', 'peach',
  'yellow', 'green', 'teal', 'sky', 'sapphire', 'blue', 'lavender',
] as const

export type Accent = typeof ACCENTS[number]
export const DEFAULT_ACCENT: Accent = 'mauve'
export const STORAGE_KEY = 'lrcc-accent'

export function normalizeAccent(value: string | null | undefined): Accent {
  return ACCENTS.find(name => name === value) ?? DEFAULT_ACCENT
}

// Runs in <head>, before the document is painted or Vue is hydrated.
// The bundled CSS already contains every accent, so only an attribute changes.
export const initAccentScript = `;(() => {
  const accents = ${JSON.stringify(ACCENTS)};
  let accent = ${JSON.stringify(DEFAULT_ACCENT)};
  try {
    const saved = localStorage.getItem(${JSON.stringify(STORAGE_KEY)});
    if (accents.includes(saved)) accent = saved;
  } catch { /* Storage may be disabled. */ }
  document.documentElement.dataset.ctpAccent = accent;
})()`
