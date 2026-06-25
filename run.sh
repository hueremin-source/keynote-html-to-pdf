#!/bin/bash
set -euo pipefail

TOOL_DIR="${KEYNOTE_PDF_HOME:-$HOME/.local/keynote-pdf}"
PYTHON="$TOOL_DIR/venv/bin/python3"
CONVERTER="$TOOL_DIR/keynote_html_to_pdf.py"

notify() {
    osascript -e "display notification \"$2\" with title \"$1\""
}

for folder in "$@"; do
    if [[ ! -d "$folder" ]] || [[ ! -f "$folder/index.html" ]] || [[ ! -f "$folder/assets/header.json" ]]; then
        notify "Keynote PDF" "Select a Keynote HTML export folder"
        exit 1
    fi

    if [[ ! -x "$PYTHON" ]] || [[ ! -f "$CONVERTER" ]]; then
        notify "Keynote PDF" "Run install.sh first"
        exit 1
    fi

    if ! output="$("$PYTHON" "$CONVERTER" "$folder" 2>&1)"; then
        notify "Keynote PDF" "Conversion failed"
        exit 1
    fi

    pdf_path="$(printf '%s\n' "$output" | sed -n 's/^Created: //p' | tail -1)"
    if [[ -n "$pdf_path" ]]; then
        notify "Keynote PDF" "$(basename "$pdf_path") ready"
    else
        notify "Keynote PDF" "PDF created"
    fi
done