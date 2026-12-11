#!/bin/bash
# Sincronizza i capitoli da libro/ a sito/capitoli/.
# Uso: cd sito && ./sync.sh
set -e
cd "$(dirname "$0")"
mkdir -p capitoli
for f in ../libro/0*.md ../libro/1*.md; do
  cp "$f" capitoli/
done
echo "Sincronizzati $(ls capitoli/*.md | wc -l) capitoli."
