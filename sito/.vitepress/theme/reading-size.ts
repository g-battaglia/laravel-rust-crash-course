// Dimensione della sola area di lettura: la navigazione mantiene la sua scala.
export const READING_SIZES = [90, 100, 110, 120, 130, 140, 150, 160] as const
export const READING_SIZE_KEY = 'lrcc-reading-size'
export type ReadingSize = typeof READING_SIZES[number]
export const DEFAULT_READING_SIZE: ReadingSize = 100

export function normalizeReadingSize(value: number): ReadingSize {
  return READING_SIZES.find(size => size === value) ?? DEFAULT_READING_SIZE
}

// Ripristina la preferenza prima del primo rendering, come per l'accento.
export const initReadingSizeScript = `;(() => {
  let size = ${DEFAULT_READING_SIZE};
  try {
    const saved = Number(localStorage.getItem(${JSON.stringify(READING_SIZE_KEY)}));
    if (${JSON.stringify(READING_SIZES)}.includes(saved)) size = saved;
  } catch { /* Storage non disponibile. */ }
  document.documentElement.dataset.readingSize = String(size);
})()`
