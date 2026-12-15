#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export SOURCE_DATE_EPOCH=1797206400
for pass in 1 2 3; do
    pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode -output-directory="$work" main.tex > "$work/run.log" || { tail -20 "$work/run.log"; exit 1; }
done
if grep -E 'Warning|Overfull|Underfull|Missing character' "$work/main.log"; then exit 1; fi
pdfinfo "$work/main.pdf" | grep Pages
cp "$work/main.pdf" main.pdf
sha256sum main.pdf
