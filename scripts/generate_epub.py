#!/usr/bin/env python3
"""Genera l'EPUB del libro da ``libro/*.md``.

Uso:
    python3 scripts/generate_epub.py [--output laravel-rust-crash-course.epub]

Dipendenze (già disponibili nell'ambiente):
    pip install EbookLib Markdown

Note sul CSS (requisiti KOBO):
  - Tema scuro: il KOBO in modalità notte inverte/forza i colori del reader.
    Qualsiasi ``color:`` o ``background(-color):`` fissato nel CSS (es. sfondo
    bianco, testo nero, syntax highlighting con colori chiari) diventa
    illeggibile o crea "flash" bianchi. Per questo il foglio di stile NON
    imposta mai colori di testo/sfondo: usa ``transparent`` e bordi senza
    colore (che ereditano ``currentColor``), lasciando la scelta al tema
    del lettore, sia chiaro che scuro.
  - Righe lunghe: ``pre``/``code``/``a``/celle di tabella vanno SEMPRE a capo
    con ``white-space: pre-wrap`` + ``overflow-wrap: anywhere`` +
    ``word-break: break-word``, così niente scroll orizzontale sul KOBO.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import markdown
from ebooklib import epub

# Radice del repository (questo script vive in ``scripts/``).
ROOT = Path(__file__).resolve().parent.parent
LIBRO_DIR = ROOT / "libro"

# Titolo/metadati dell'ebook.
BOOK_TITLE = "Laravel Rust Crash Course"
BOOK_AUTHOR = "g-battaglia"
BOOK_LANG = "it"
BOOK_ID = "laravel-rust-crash-course-it"

# ---------------------------------------------------------------------------
# CSS compatibile con il tema scuro del KOBO.
#
# Regole d'oro:
#   1. MAI ``color: #...`` / ``background(-color): #...`` su testo e blocchi:
#      il KOBO notturno li sovrascriverebbe male (testo scuro su sfondo
#      scuro, oppure box bianchi accecanti nel buio).
#   2. Bordi SENZA colore esplicito -> usano currentColor: visibili sia su
#      fondo chiaro che su fondo scuro senza forzare nulla.
#   3. Wrapping aggressivo ovunque: pre/code/link/tabelle vanno a capo.
# ---------------------------------------------------------------------------
KOBO_CSS = """\
/* EPUB Laravel Rust — CSS sicuro per tema chiaro E scuro (KOBO night mode).
   Nessuna regola color/background fissa sul testo: i colori restano quelli
   scelti dal lettore. I bordi senza colore usano currentColor. */

/* Corpo: nessun colore/sfondo forzato, sillabazione italiana, wrapping. */
body {
  line-height: 1.6;
  margin: 0;
  padding: 0 0.2em;
  word-wrap: break-word;
  overflow-wrap: anywhere;
  -webkit-hyphens: auto;
  -epub-hyphens: auto;
  hyphens: auto;
}

/* Titoli: ereditano il colore del tema, vanno a capo, niente orfani. */
h1, h2, h3, h4, h5, h6 {
  line-height: 1.3;
  page-break-after: avoid;
  word-wrap: break-word;
  overflow-wrap: anywhere;
  -webkit-hyphens: auto;
  -epub-hyphens: auto;
  hyphens: auto;
}

/* Paragrafi e liste: wrapping + sillabazione, mai overflow. */
p, li, dt, dd, blockquote, figcaption, div {
  word-wrap: break-word;
  overflow-wrap: anywhere;
  word-break: break-word;
  -webkit-hyphens: auto;
  -epub-hyphens: auto;
  hyphens: auto;
}

/* Blocchi di codice: SEMPRE a capo, mai scroll orizzontale.
   Bordo con currentColor (visibile in entrambi i temi), sfondo trasparente
   così in night mode non appare un box bianco accecante. */
pre {
  white-space: pre-wrap !important;
  word-wrap: break-word !important;
  overflow-wrap: anywhere !important;
  word-break: break-word !important;
  overflow-x: hidden;
  border: 0.1em solid;
  border-radius: 0.4em;
  padding: 0.8em;
  margin: 1em 0;
  font-size: 0.82em;
  line-height: 1.5;
  background: transparent !important;
  background-color: transparent !important;
  page-break-inside: avoid;
}

/* Codice inline e dentro <pre>: eredita il colore del tema (niente syntax
   highlighting con colori fissi: resterebbe illeggibile al buio), va a capo. */
pre code, p code, li code, td code, th code,
h1 code, h2 code, h3 code, dt code, dd code, code {
  white-space: pre-wrap !important;
  word-wrap: break-word !important;
  overflow-wrap: anywhere !important;
  word-break: break-word !important;
  background: transparent !important;
  background-color: transparent !important;
  font-size: 0.92em;
}

/* Codice inline nel testo: bordo sottile currentColor per distinguerlo
   senza usare sfondi (che al buio diventerebbero macchie chiare). */
p code, li code, td code, th code, h1 code, h2 code, h3 code {
  border: 0.05em solid;
  border-radius: 0.25em;
  padding: 0 0.25em;
}

/* Link e URL lunghi: vanno a capo ovunque, sottolineati ma senza colore
   forzato (il lettore usa il suo colore link per tema chiaro/scuro). */
a {
  word-break: break-all !important;
  overflow-wrap: anywhere !important;
  text-decoration: underline;
}

/* Tabelle (appendici cheat-sheet): a tutta larghezza, celle che vanno a capo
   parola per parola così le righe con codice lungo non escono dal margine. */
table {
  width: 100% !important;
  max-width: 100%;
  border-collapse: collapse;
  table-layout: auto;
  margin: 1em 0;
  font-size: 0.88em;
}
th, td {
  border: 0.05em solid;
  padding: 0.4em 0.5em;
  vertical-align: top;
  text-align: left;
  word-wrap: break-word;
  overflow-wrap: anywhere !important;
  word-break: break-word !important;
  -webkit-hyphens: auto;
  -epub-hyphens: auto;
  hyphens: auto;
}

/* Citazioni: barra laterale con currentColor, nessuno sfondo forzato. */
blockquote {
  border-left: 0.2em solid;
  margin: 1em 0;
  padding: 0.2em 0 0.2em 0.8em;
  background: transparent !important;
  background-color: transparent !important;
}

/* Immagini: mai più larghe dello schermo del KOBO. */
img, svg {
  max-width: 100%;
  height: auto;
}

/* Regole orizzontali: sottili, con currentColor. */
hr {
  border: none;
  border-top: 0.05em solid;
  margin: 1.5em 0;
}
"""

# Frontmatter YAML ``--- ... ---`` in testa ai capitoli: va rimosso prima
# della conversione Markdown -> HTML (e il titolo si legge da ``title:``).
FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
TITLE_RE = re.compile(r'^title:\s*["\']?(.*?)["\']?\s*$', re.MULTILINE)


def read_chapter(path: Path) -> tuple[str, str]:
    """Legge un capitolo: ritorna (titolo, markdown_senza_frontmatter)."""
    text = path.read_text(encoding="utf-8")
    title_match = TITLE_RE.search(text)
    # Il titolo cade sul nome file se il frontmatter manca (fail-safe).
    title = title_match.group(1).strip() if title_match else path.stem
    body = FRONTMATTER_RE.sub("", text, count=1)
    return title, body


def markdown_to_html(body_md: str) -> str:
    """Converte Markdown in HTML senza syntax highlighting colorato.

    Niente ``codehilite`` di proposito: genererebbe ``<span style=color>``
    con colori fissi che sul tema scuro del KOBO diventano illeggibili.
    Il codice resta monocromatico ed eredita il colore del tema.
    """
    return markdown.markdown(
        body_md,
        extensions=["fenced_code", "tables", "sane_lists", "smarty"],
        output_format="html",
    )


def build_book(chapters: list[tuple[str, str, str]]) -> epub.EpubBook:
    """Assembla l'oggetto EpubBook da (nome_file, titolo, html)."""
    book = epub.EpubBook()
    book.set_identifier(BOOK_ID)
    book.set_title(BOOK_TITLE)
    book.set_language(BOOK_LANG)
    book.add_author(BOOK_AUTHOR)
    book.add_metadata("DC", "description", "Guida italiana a Laravel Rust.")

    # Foglio di stile condiviso KOBO-safe (unico file CSS dell'EPUB).
    # NOTA: EbookLib scrive nei capitoli <link href="{file_name}"> verbatim,
    # quindi capitoli e CSS stanno nella STESSA cartella (radice OPF): solo
    # così l'href risolve correttamente anche per XML Base / lettori KOBO.
    css = epub.EpubItem(
        uid="style-kobo",
        file_name="kobo.css",
        media_type="text/css",
        content=KOBO_CSS.encode("utf-8"),
    )
    book.add_item(css)

    spine: list = ["nav"]
    toc: list = []
    for fname, title, body_html in chapters:
        # NOTA: content = solo il frammento HTML del capitolo (niente
        # dichiarazione XML né <html>/<head>: il wrapper XHTML completo lo
        # genera EbookLib in scrittura (e il parsing del Nav fallisce
        # altrimenti con "Document is empty").
        # Stessa cartella del CSS (vedi nota sopra): href risolvibile.
        item = epub.EpubHtml(
            title=title,
            file_name=f"{fname}.xhtml",
            lang=BOOK_LANG,
        )
        item.content = body_html
        item.add_item(css)
        book.add_item(item)
        spine.append(item)
        toc.append(item)

    book.toc = tuple(toc)
    book.spine = spine
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    return book


def main(argv: list[str] | None = None) -> int:
    """Entry-point: converte ``libro/*.md`` e scrive l'EPUB."""
    parser = argparse.ArgumentParser(description="Genera l'EPUB del libro.")
    parser.add_argument(
        "--output",
        default=str(ROOT / "laravel-rust-crash-course.epub"),
        help="Percorso del file .epub da generare",
    )
    args = parser.parse_args(argv)

    sources = sorted(LIBRO_DIR.glob("[0-9]*.md"))
    if not sources:
        print(f"Nessun capitolo trovato in {LIBRO_DIR}", file=sys.stderr)
        return 1

    chapters: list[tuple[str, str, str]] = []
    for path in sources:
        title, body_md = read_chapter(path)
        chapters.append((path.stem, title, markdown_to_html(body_md)))
        print(f"  + {path.name}  ->  {title}")

    book = build_book(chapters)
    out = Path(args.output)
    epub.write_epub(str(out), book, {})
    print(f"\nEPUB scritto: {out} ({out.stat().st_size // 1024} KB, "
          f"{len(chapters)} capitoli)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
