#!/bin/sh
# Builds the Beamer deck and its speaker-notes companion with pdfLaTeX (latexmk).
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$HERE"
for doc in presentacion presentacion-notas; do
  latexmk -pdf -outdir=build -interaction=nonstopmode -halt-on-error "$doc.tex" > "build-$doc.log" 2>&1 \
    || { tail -n 40 "build-$doc.log" >&2; exit 1; }
done
cp build/presentacion.pdf ../Quipu-Presentacion.pdf
cp build/presentacion-notas.pdf ../Quipu-Notas-Orador.pdf
printf 'Compiled: reports/Quipu-Presentacion.pdf and reports/Quipu-Notas-Orador.pdf\n'
