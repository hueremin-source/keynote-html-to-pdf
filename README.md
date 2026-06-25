# keynote-html-to-pdf

Turn a **Keynote HTML export** into a single **vector PDF with working hyperlinks**.

Keynote's direct PDF export often breaks charts and links. The HTML export keeps both: each slide ships as a vector PDF in `assets/`, and hyperlink coordinates live in JSON. This tool merges those pieces into one PDF.

## Why this works

Keynote's HTML player already does the same thing in the browser:

1. Render the slide PDF as the background (sharp vector graphics)
2. Overlay clickable areas from JSON (`hyperlinks[].targetRectangle`)

We do the same offline: take the PDF pages, inject PDF link annotations at the JSON coordinates.

## Requirements

- macOS
- Python 3.10+
- Keynote presentation exported as **HTML** (File → Export To → HTML)

## Quick install

```bash
git clone https://github.com/hueremin-source/keynote-html-to-pdf.git
cd keynote-html-to-pdf
./install.sh
```

This installs to `~/.local/keynote-pdf` and adds a Finder Quick Action **HTML-to-PDF**.

## Usage

### Finder Quick Action

1. Export your Keynote deck to HTML (you get a folder with `index.html`)
2. Right-click the folder in Finder
3. **Quick Actions → HTML-to-PDF**
4. PDF appears in the same folder

If the action does not show up, restart Finder: **Option + right-click Finder → Relaunch**.

### Command line

```bash
~/.local/keynote-pdf/venv/bin/python3 ~/.local/keynote-pdf/keynote_html_to_pdf.py /path/to/keynote-html-folder
```

Optional output path:

```bash
~/.local/keynote-pdf/venv/bin/python3 ~/.local/keynote-pdf/keynote_html_to_pdf.py ./MyDeck ./MyDeck.pdf
```

## How Keynote structures the export

Each slide folder contains:

```
assets/<slide-id>/
  <slide-id>.json      # hyperlinks + targetRectangle coordinates
  assets/
    <slide-id>.pdf     # vector slide (often 2 pages per slide)
```

The deck order is in `assets/header.json` → `slideList`.

Keynote slide PDFs are quirky:

- **Page 0** of slide N is often the previous slide's last frame (transition)
- **Page 1** may preview the next slide
- Hyperlink coordinates usually match a specific page, not always the last one

The script picks the correct page per slide, merges duplicate frames, and attaches links without duplicating slides.

## Limitations

- macOS only (Quick Action; CLI works anywhere Python runs)
- Link hit areas are small rectangles over linked text (same as Keynote HTML)
- Tested with Keynote 14.x HTML exports
- Very large decks may take a few seconds

## Uninstall

```bash
rm -rf ~/.local/keynote-pdf
rm -rf ~/Library/Services/HTML-to-PDF.workflow
```

## License

MIT — see [LICENSE](LICENSE).

---

## Русский

### Быстрый старт

```bash
git clone https://github.com/hueremin-source/keynote-html-to-pdf.git
cd keynote-html-to-pdf
./install.sh
```

1. Keynote → **Файл → Экспортировать в → HTML**
2. Правый клик по папке экспорта → **Быстрые действия → HTML-to-PDF**
3. PDF появится рядом с `index.html`

### Суть

PDF из Keynote часто портит графики и ссылки. HTML-экспорт сохраняет и то и другое. Скрипт собирает векторные PDF из `assets/` и накладывает кликабельные зоны из JSON — как HTML-плеер Keynote, только в одном PDF-файле.