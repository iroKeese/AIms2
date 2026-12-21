#!/usr/bin/env bash
# Build the Word (.docx) version of the manuscript from the LaTeX source.
#
#   docx_conversion/build.sh [BASENAME] [--check]
#
# BASENAME defaults to AIms2_CHBR_R2; BASENAME.tex and an up-to-date BASENAME.bbl
# (i.e. compile the PDF first) must exist in the project folder. The result is
# written to BASENAME.docx next to the .tex; no source file is modified.
# --check additionally compares the text of the .docx with BASENAME.pdf.
#
# Needs: pandoc (>= 3.0), python3, pdftoppm/pdftotext (poppler-utils).
#
# Steps
#   1. preprocess.py   pandoc-friendly copy of the .tex (title block, Table 1 cells,
#                      appendix tables, figures as PNG, reference list from the .bbl
#                      via bbl2tex.py so that it is identical to the PDF)
#   2. make_ref.py     Word template: Times New Roman 12 pt, A4, page numbers
#   3. pandoc          manuscript.lua numbers sections/figures/tables/appendices and
#                      resolves cross-references; citeproc + apa.csl format the
#                      in-text citations; after.lua puts "and" into narrative citations
#   4. postprocess.py  rule lines inside the tables, document properties
#
# The scripts contain sanity checks tied to the current manuscript (4 figures,
# 5 tables and their row counts, 51 references, the two \citeyear/\citealp spots).
# If the manuscript changes in these respects a step stops with an assertion that
# names what to adjust, rather than silently producing a wrong document.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$(dirname "$HERE")"
BASE="AIms2_CHBR_R2"
CHECK=0
for arg in "$@"; do
  case "$arg" in
    --check) CHECK=1 ;;
    *) BASE="${arg%.tex}" ;;
  esac
done

BUILD="$(mktemp -d)"
trap 'rm -rf "$BUILD"' EXIT
mkdir "$BUILD/fig"

# figures: Word cannot embed PDF graphics, so render them at 300 dpi
grep -o '\\includegraphics\[[^]]*\]{[^}]*\.pdf}' "$SRC/$BASE.tex" \
  | sed 's/.*{\(.*\)\.pdf}/\1/' | sort -u | while read -r fig; do
    pdftoppm -r 300 -png -singlefile "$SRC/$fig.pdf" "$BUILD/fig/$fig"
  done

cd "$HERE"
python3 preprocess.py "$SRC" "$BUILD/work.tex" "$BASE"
pandoc -o "$BUILD/ref0.docx" --print-default-data-file reference.docx
python3 make_ref.py "$BUILD/ref0.docx" "$BUILD/ref.docx"

pandoc "$BUILD/work.tex" -f latex -t docx -s \
  --lua-filter="$HERE/manuscript.lua" \
  --citeproc --bibliography="$SRC/library.bib" --csl="$HERE/apa.csl" \
  --lua-filter="$HERE/after.lua" \
  -M suppress-bibliography=true -M lang=en-GB \
  --reference-doc="$BUILD/ref.docx" --resource-path="$BUILD/fig" \
  -o "$BUILD/stage.docx"

python3 postprocess.py "$BUILD/stage.docx" "$SRC/$BASE.docx"

if [ "$CHECK" = 1 ]; then
  pdftotext "$SRC/$BASE.pdf" "$BUILD/pdf.txt"
  pandoc "$SRC/$BASE.docx" -t plain --wrap=none -o "$BUILD/docx.txt" 2>/dev/null
  python3 compare_with_pdf.py "$BUILD/pdf.txt" "$BUILD/docx.txt"
fi
