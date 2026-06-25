# Publishing this repo

The project is ready to push. GitHub CLI (`gh`) is not installed on this machine, so publishing is a one-time manual step.

## Option A: GitHub website

1. Open https://github.com/new
2. Repository name: `keynote-html-to-pdf`
3. Description: `Vector PDF with working hyperlinks from Keynote HTML export`
4. Public, **without** README (we already have one)
5. Create repository
6. In Terminal:

```bash
cd ~/keynote-html-to-pdf
git remote add origin git@github.com:YOUR_USERNAME/keynote-html-to-pdf.git
git push -u origin main
```

7. Edit `README.md` and replace `YOUR_USERNAME` with your GitHub handle.

## Option B: GitHub CLI

```bash
brew install gh
gh auth login
cd ~/keynote-html-to-pdf
gh repo create keynote-html-to-pdf --public --source=. --push --description "Vector PDF with working hyperlinks from Keynote HTML export"
```

## Suggested topics (GitHub repo settings)

`keynote`, `pdf`, `macos`, `pymupdf`, `hyperlinks`, `apple`, `automator`

## Where to share

- Apple Discussions / TidBITS Talk — threads about broken Keynote PDF links
- Reddit: r/keynote, r/macOS, r/pdf
- Dev.to / Habr — short post with before/after screenshots
- Boris Mann's [Keynote HTML export note](https://bmannconsulting.com/notes/keynote-html-export/) — related audience

## Suggested one-liner

> Keynote breaks PDF links and charts, but the HTML export secretly contains vector PDFs per slide plus JSON hyperlink coordinates. This script merges them into a proper PDF. Right-click the HTML folder in Finder.