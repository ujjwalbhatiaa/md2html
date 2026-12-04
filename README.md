# md2html

Convert Markdown to a standalone HTML document — headings, paragraphs,
bold/italic/strikethrough, inline code, fenced code blocks, links, images,
unordered and ordered lists (one level of nesting), blockquotes, horizontal
rules, and tables with alignment. Pure Python standard library, no
dependencies.

## Install

```sh
pip install .
```

## Usage

```sh
md2html notes.md -o notes.html
md2html notes.md --title "My Notes" -o notes.html
md2html notes.md --fragment          # body fragment only, no <html> wrapper
md2html notes.md --no-css            # full document, no default stylesheet
cat notes.md | md2html > notes.html  # reads from stdin
```

Example:

```markdown
# Shopping list

- **Apples** — 6
- _Milk_ — 2 litres

> Remember the oat milk this time.
```

```html
<h1>Shopping list</h1>
<ul><li><strong>Apples</strong> — 6</li><li><em>Milk</em> — 2 litres</li></ul>
<blockquote><p>Remember the oat milk this time.</p></blockquote>
```

## Options

| Flag | Meaning |
| ---- | ------- |
| `-o`, `--output` | Output HTML file (default: stdout) |
| `--title TEXT` | Page `<title>` (default: "Document") |
| `--fragment` | Emit only the body fragment |
| `--no-css` | Omit the built-in stylesheet |

Exit codes: `0` on success, `1` if any input file cannot be read,
`2` on a usage error or an unreadable/unwritable file.

## Tests

```sh
pytest tests/ -q
```
