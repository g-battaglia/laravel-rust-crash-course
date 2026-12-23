#!/usr/bin/env python3
"""Genera il PDF stampabile del libro da ``libro/*.md``.

Uso:
    python3 scripts/generate_pdf.py [--output laravel-rust-crash-course.pdf]

Dipendenze (già disponibili nell'ambiente):
    pip install Markdown WeasyPrint

Il PDF è pensato per la STAMPA (l'opposto del CSS KOBO dell'EPUB):
  - formato A4 con margini generosi e numeri di pagina nel piè di pagina;
  - copertina, colophon (licenza), indice con numeri di pagina;
  - ogni capitolo inizia su una pagina nuova;
  - blocchi di codice con sfondo grigio chiaro e testo nero (leggibili
    su carta), sempre mandati a capo per non uscire dai margini.
"""

from __future__ import annotations

import argparse
import datetime
import re
import sys
from pathlib import Path

import markdown
from weasyprint import HTML

# Radice del repository (questo script vive in ``scripts/``).
ROOT = Path(__file__).resolve().parent.parent
LIBRO_DIR = ROOT / "libro"

# Metadati del libro (stessi dell'EPUB, vedi ``generate_epub.py``).
BOOK_TITLE = "Laravel Rust Crash Course"
BOOK_SUBTITLE = "Guida italiana a Laravel Rust per chi sviluppa in Python"
BOOK_AUTHOR = "g-battaglia"
BOOK_LANG = "it"

# ---------------------------------------------------------------------------
# CSS di stampa: A4, copertina, indice con numeri di pagina, capitoli che
# iniziano sempre su pagina nuova, codice con sfondo grigio (da stampa).
# ---------------------------------------------------------------------------
PRINT_CSS = """\
@page {
  size: A4;
  margin: 22mm 18mm 24mm 18mm;
  @bottom-center {
    content: counter(page) " / " counter(pages);
    font-size: 8pt;
    color: #666;
    font-family: sans-serif;
  }
}
/* Prima pagina (copertina): nessun numero di pagina. */
@page :first {
  margin: 0;
  @bottom-center { content: none; }
}
/* intestazione corrente con il titolo del capitolo (WeasyPrint: string-set). */
@page chapter {
  @top-center {
    content: string(chapter-title);
    font-size: 8pt;
    color: #666;
    font-family: sans-serif;
  }
}

html { -weasy-hyphens: auto; }
body {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 11pt;
  line-height: 1.6;
  color: #000;
  hyphens: auto;
  -weasy-hyphens: auto;
}

/* --- Copertina: pagina intera centrata. --- */
.cover {
  page-break-after: always;
  text-align: center;
  padding-top: 55mm;
}
.cover .kicker {
  font-family: sans-serif;
  font-size: 11pt;
  letter-spacing: 0.25em;
  text-transform: uppercase;
  color: #444;
}
.cover h1 {
  font-family: sans-serif;
  font-size: 32pt;
  line-height: 1.2;
  margin: 12mm 0 6mm 0;
}
.cover .subtitle {
  font-size: 14pt;
  color: #333;
  margin-bottom: 18mm;
}
.cover .meta {
  font-family: sans-serif;
  font-size: 10pt;
  color: #555;
}

/* --- Colophon (licenza e note di edizione). --- */
.colophon {
  page-break-after: always;
  font-size: 9.5pt;
  color: #333;
  padding-top: 10mm;
}
.colophon h2 {
  font-family: sans-serif;
  font-size: 13pt;
}

/* --- Indice con numeri di pagina (target-counter di WeasyPrint). --- */
.toc { page-break-after: always; }
.toc h2 {
  font-family: sans-serif;
  font-size: 18pt;
  border-bottom: 0.6pt solid #000;
  padding-bottom: 3mm;
}
.toc ol { list-style: none; padding: 0; margin: 0; }
.toc li {
  font-family: sans-serif;
  font-size: 10.5pt;
  border-bottom: 0.4pt dotted #999;
  padding: 2.2mm 0;
}
.toc a { text-decoration: none; color: #000; }
.toc a::after {
  content: target-counter(attr(href), page);
  float: right;
  color: #444;
}

/* --- Capitoli: ognuno su pagina nuova, intestazione con titolo capitolo. --- */
.chapter { page: chapter; page-break-before: always; }
.chapter > h1.chapter-title {
  font-family: sans-serif;
  font-size: 22pt;
  line-height: 1.25;
  border-bottom: 0.8pt solid #000;
  padding-bottom: 3mm;
  string-set: chapter-title content();
}
.chapter > h1.chapter-title .chap-no {
  display: block;
  font-size: 11pt;
  font-weight: normal;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: #444;
  margin-bottom: 2mm;
}

h2, h3, h4 {
  font-family: sans-serif;
  line-height: 1.3;
  page-break-after: avoid;
}
h2 { font-size: 15pt; margin-top: 9mm; }
h3 { font-size: 12.5pt; margin-top: 7mm; }
h4 { font-size: 11pt; margin-top: 5mm; }
p, li { orphans: 3; widows: 3; }

/* --- Codice: sfondo grigio chiaro da stampa, SEMPRE a capo. --- */
pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  overflow-wrap: anywhere;
  word-break: break-word;
  background: #f2f2f2;
  border: 0.5pt solid #bbb;
  border-radius: 2mm;
  padding: 3.5mm 4mm;
  font-size: 8pt;
  line-height: 1.5;
  page-break-inside: avoid;
}
code { font-size: 0.88em; }
p code, li code, td code, th code, h2 code, h3 code {
  background: #f2f2f2;
  border: 0.4pt solid #ccc;
  border-radius: 1mm;
  padding: 0 1mm;
  overflow-wrap: anywhere;
  word-break: break-word;
}

/* --- Link: sottolineati, URL lunghi a capo. --- */
a { color: #000; text-decoration: underline; overflow-wrap: anywhere; }

/* --- Tabelle (cheat-sheet delle appendici): a tutta larghezza. --- */
table {
  width: 100%;
  border-collapse: collapse;
  margin: 4mm 0;
  font-size: 9pt;
}
th, td {
  border: 0.5pt solid #888;
  padding: 1.8mm 2.2mm;
  vertical-align: top;
  text-align: left;
  overflow-wrap: anywhere;
  word-break: break-word;
}
th { background: #e8e8e8; font-family: sans-serif; }

blockquote {
  border-left: 1pt solid #888;
  margin: 4mm 0;
  padding: 1mm 0 1mm 4mm;
  color: #222;
  page-break-inside: avoid;
}
hr { border: none; border-top: 0.5pt solid #888; margin: 6mm 0; }
img, svg { max-width: 100%; height: auto; }
"""

# Frontmatter YAML ``--- ... ---`` in testa ai capitoli (stesso formato
# usato da ``generate_epub.py``): va rimosso prima della conversione.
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
    """Converte Markdown in HTML (monocromatico: niente colori fissi)."""
    return markdown.markdown(
        body_md,
        extensions=["fenced_code", "tables", "sane_lists", "smarty"],
        output_format="html",
    )


def chapter_label(stem: str) -> str:
    """Etichetta di stampa: 'Capitolo N' oppure 'Appendici' per il cap. 13."""
    num = int(stem.split("-")[0])
    if num >= 13:
        return "Appendici A–N"
    return f"Capitolo {num:02d}"


# Nomi dei mesi in italiano (niente dipendenze dal locale di sistema).
MESI_IT = (
    "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno",
    "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre",
)


def data_italiana(day: datetime.date) -> str:
    """Data in italiano, es. '23 dicembre 2026'."""
    return f"{day.day} {MESI_IT[day.month - 1]} {day.year}"


def build_html(chapters: list[tuple[str, str, str]]) -> str:
    """Assembla il documento HTML completo pronto per WeasyPrint."""
    today = data_italiana(datetime.date.today())
    parts: list[str] = [
        "<!DOCTYPE html>",
        f'<html lang="{BOOK_LANG}">',
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{BOOK_TITLE}</title>",
        f"<style>{PRINT_CSS}</style>",
        "</head>",
        "<body>",
        # Copertina.
        '<section class="cover">',
        '<div class="kicker">Edizione stampabile · PDF</div>',
        f"<h1>{BOOK_TITLE}</h1>",
        f'<div class="subtitle">{BOOK_SUBTITLE}</div>',
        f'<div class="meta">{BOOK_AUTHOR}<br>{today}</div>',
        "</section>",
        # Colophon: licenza e nota onesta (come nel README del progetto).
        '<section class="colophon">',
        "<h2>Nota sull'edizione</h2>",
        "<p>Guida non ufficiale a Laravel Rust 0.x (beta). Le API possono "
        "cambiare: consulta la "
        '<a href="https://laravel.com/rust/docs">documentazione ufficiale</a> '
        "per la versione utilizzata.</p>",
        "<p>Questo libro è distribuito con licenza Creative Commons "
        "Attribuzione 4.0 Internazionale (CC BY 4.0): puoi condividerlo e "
        "adattarlo, anche per scopi commerciali, a condizione di attribuire "
        "la paternità dell'opera e indicare se hai effettuato modifiche. "
        "Testo completo: "
        '<a href="https://creativecommons.org/licenses/by/4.0/legalcode">'
        "creativecommons.org/licenses/by/4.0/legalcode</a>.</p>",
        "</section>",
        # Indice con rimandi alle pagine dei capitoli.
        '<nav class="toc">',
        "<h2>Indice</h2>",
        "<ol>",
    ]
    for fname, title, _ in chapters:
        label = chapter_label(fname)
        parts.append(
            f'<li><a href="#{fname}">{label} — {title}</a></li>'
        )
    parts += ["</ol>", "</nav>"]

    # Capitoli: ognuno inizia su pagina nuova (CSS ``.chapter``).
    for fname, title, body_html in chapters:
        label = chapter_label(fname)
        parts += [
            f'<section class="chapter" id="{fname}">',
            f'<h1 class="chapter-title"><span class="chap-no">{label}</span>'
            f"{title}</h1>",
            body_html,
            "</section>",
        ]
    parts += ["</body>", "</html>"]
    return "\n".join(parts)


def main(argv: list[str] | None = None) -> int:
    """Entry-point: converte ``libro/*.md`` e scrive il PDF."""
    parser = argparse.ArgumentParser(description="Genera il PDF del libro.")
    parser.add_argument(
        "--output",
        default=str(ROOT / "laravel-rust-crash-course.pdf"),
        help="Percorso del file .pdf da generare",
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

    html = build_html(chapters)
    out = Path(args.output)
    HTML(string=html, base_url=str(ROOT)).write_pdf(str(out))
    print(f"\nPDF scritto: {out} ({out.stat().st_size // 1024} KB, "
          f"{len(chapters)} capitoli)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
