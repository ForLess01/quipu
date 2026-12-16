#!/bin/sh
# Build the Quipu technical report with XeLaTeX and publish the PDF next to reports/.
set -eu
cd "$(dirname "$0")"
latexmk -xelatex -outdir=build -interaction=nonstopmode -halt-on-error main.tex
cp build/main.pdf ../Quipu-Informe-Tecnico.pdf
echo "PDF: $(cd .. && pwd)/Quipu-Informe-Tecnico.pdf"
