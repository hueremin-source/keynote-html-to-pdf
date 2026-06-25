#!/bin/bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
INSTALL_DIR="${INSTALL_DIR:-$HOME/.local/keynote-pdf}"
SERVICES_DIR="$HOME/Library/Services"
WORKFLOW_NAME="HTML-to-PDF.workflow"

echo "Installing keynote-html-to-pdf to $INSTALL_DIR"

mkdir -p "$INSTALL_DIR"
cp "$REPO_DIR/keynote_html_to_pdf.py" "$REPO_DIR/run.sh" "$REPO_DIR/requirements.txt" "$INSTALL_DIR/"

if [[ ! -d "$INSTALL_DIR/venv" ]]; then
    python3 -m venv "$INSTALL_DIR/venv"
fi

"$INSTALL_DIR/venv/bin/pip" install --upgrade pip -q
"$INSTALL_DIR/venv/bin/pip" install -r "$INSTALL_DIR/requirements.txt" -q

chmod +x "$INSTALL_DIR/run.sh" "$INSTALL_DIR/keynote_html_to_pdf.py"

mkdir -p "$SERVICES_DIR"
rm -rf "$SERVICES_DIR/$WORKFLOW_NAME"
cp -R "$REPO_DIR/quick-action/$WORKFLOW_NAME" "$SERVICES_DIR/"

echo ""
echo "Done."
echo "  CLI:  $INSTALL_DIR/venv/bin/python3 $INSTALL_DIR/keynote_html_to_pdf.py /path/to/export"
echo "  Quick Action: Finder -> right-click HTML folder -> Quick Actions -> HTML-to-PDF"
echo ""
echo "If the action does not appear, restart Finder:"
echo "  Option + right-click Finder icon -> Relaunch"