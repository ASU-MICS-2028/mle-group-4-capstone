#!/usr/bin/env bash
# Build the IEEE-format paper: Markdown sections -> LaTeX (pandoc + citeproc, IEEE CSL) -> PDF (tectonic).
# Needs: pandoc >= 3, tectonic (macOS: brew install pandoc tectonic); pdfinfo (poppler) for the page count. Run from anywhere:
#   bash report/paper/build.sh
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
pandoc metadata.yaml sections/*.md \
  --citeproc --resource-path=.:../figures \
  --standalone -o build/paper.tex
tectonic --keep-logs --outdir build build/paper.tex >/dev/null
cp build/paper.pdf paper.pdf
pages=$(pdfinfo paper.pdf 2>/dev/null | awk '/^Pages/{print $2}' || echo "?")
echo "built report/paper/paper.pdf ($pages pages; brief: 8-12)"
