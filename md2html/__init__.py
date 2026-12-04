"""md2html — convert Markdown to HTML. Pure Python standard library.

Supports the everyday Markdown subset: ATX headings, paragraphs, bold,
italic, inline code, code fences, links, images, unordered and ordered
lists (one level of nesting), blockquotes, horizontal rules, and tables.
"""

import html
import re
import sys

__version__ = "1.0.0"

_INLINE_PATTERNS = [
    # code spans first so their contents are never re-processed
    ("code", re.compile(r"`([^`\n]+)`")),
    ("image", re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"([^\"]*)\")?\)")),
    ("link", re.compile(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"([^\"]*)\")?\)")),
    ("bold", re.compile(r"\*\*(.+?)\*\*|__(.+?)__")),
    ("italic", re.compile(r"\*(.+?)\*|_(.+?)_")),
    ("strike", re.compile(r"~~([^~]+)~~")),
]

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_FENCE_RE = re.compile(r"^```(\w*)\s*$")
_HR_RE = re.compile(r"^(\*\*\*|---|___)\s*$")
_UL_RE = re.compile(r"^(\s*)[-*+]\s+(.*)$")
_OL_RE = re.compile(r"^(\s*)\d+[.)]\s+(.*)$")
_QUOTE_RE = re.compile(r"^>\s?(.*)$")
_TABLE_SEP_RE = re.compile(r"^\s*\|?(\s*:?-{3,}:?\s*\|?)+\s*$")


def _escape(text):
    return html.escape(text, quote=False)


def inline(text):
    """Convert inline Markdown in *text* to HTML, escaping the rest."""
    out = []
    pos = 0
    # Walk the text left to right; at each step find the earliest inline
    # construct starting at or after pos.
    while pos < len(text):
        best = None  # (start, end, kind, match)
        for kind, pattern in _INLINE_PATTERNS:
            m = pattern.search(text, pos)
            if m and (best is None or m.start() < best[0]):
                best = (m.start(), m.end(), kind, m)
        if best is None:
            out.append(_escape(text[pos:]))
            break
        start, end, kind, m = best
        if start > pos:
            out.append(_escape(text[pos:start]))
        if kind == "code":
            out.append("<code>" + _escape(m.group(1)) + "</code>")
        elif kind == "image":
            alt, src = m.group(1), m.group(2)
            title = m.group(3)
            tag = '<img src="{}" alt="{}"'.format(
                html.escape(src, quote=True), html.escape(alt, quote=True)
            )
            if title:
                tag += ' title="{}"'.format(html.escape(title, quote=True))
            out.append(tag + " />")
        elif kind == "link":
            label, href = m.group(1), m.group(2)
            title = m.group(3)
            tag = '<a href="{}"'.format(html.escape(href, quote=True))
            if title:
                tag += ' title="{}"'.format(html.escape(title, quote=True))
            out.append(tag + ">" + inline(label) + "</a>")
        elif kind == "bold":
            inner = m.group(1) if m.group(1) is not None else m.group(2)
            out.append("<strong>" + inline(inner) + "</strong>")
        elif kind == "italic":
            inner = m.group(1) if m.group(1) is not None else m.group(2)
            out.append("<em>" + inline(inner) + "</em>")
        elif kind == "strike":
            out.append("<del>" + inline(m.group(1)) + "</del>")
        pos = end
    return "".join(out)


def _split_row(line):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return cells


def _parse_table(lines, i):
    """Parse a Markdown table starting at line i. Returns (html, next_i)."""
    header = _split_row(lines[i])
    sep = _split_row(lines[i + 1])
    aligns = []
    for cell in sep:
        if cell.startswith(":") and cell.endswith(":"):
            aligns.append("center")
        elif cell.endswith(":"):
            aligns.append("right")
        else:
            aligns.append("left")
    rows = []
    j = i + 2
    while j < len(lines) and "|" in lines[j] and lines[j].strip():
        rows.append(_split_row(lines[j]))
        j += 1

    def th(c, a):
        return '<th style="text-align: {}">{}</th>'.format(a, inline(c))

    def td(c, a):
        return '<td style="text-align: {}">{}</td>'.format(a, inline(c))

    parts = ["<table>", "<thead><tr>"]
    for k, cell in enumerate(header):
        parts.append(th(cell, aligns[k] if k < len(aligns) else "left"))
    parts.append("</tr></thead>")
    if rows:
        parts.append("<tbody>")
        for row in rows:
            parts.append("<tr>")
            for k, cell in enumerate(row):
                parts.append(td(cell, aligns[k] if k < len(aligns) else "left"))
            parts.append("</tr>")
        parts.append("</tbody>")
    parts.append("</table>")
    return "".join(parts), j


def _parse_list(lines, i, ordered):
    """Parse a (possibly nested) list starting at line i.

    Returns (html, next_i). Nested items are indented by 2+ spaces.
    """
    tag = "ol" if ordered else "ul"
    pattern = _OL_RE if ordered else _UL_RE
    items = []
    j = i
    base_indent = len(pattern.match(lines[i]).group(1))
    while j < len(lines):
        m = pattern.match(lines[j])
        if not m:
            break
        indent = len(m.group(1))
        if indent < base_indent:
            break
        if indent > base_indent:
            # Nested list belongs to the previous item.
            sub, j = _parse_list(lines, j, bool(_OL_RE.match(lines[j])))
            items[-1] = items[-1][:-5] + sub + "</li>"
            continue
        items.append("<li>" + inline(m.group(2).strip()) + "</li>")
        j += 1
    return "<{}>{}</{}>".format(tag, "".join(items), tag), j


def convert(markdown):
    """Convert a Markdown document to an HTML body fragment."""
    lines = markdown.split("\n")
    out = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        m = _HEADING_RE.match(line)
        if m:
            level = len(m.group(1))
            out.append(
                "<h{}>{}</h{}>".format(level, inline(m.group(2)), level)
            )
            i += 1
            continue
        fence = _FENCE_RE.match(line)
        if fence:
            lang = fence.group(1)
            buf = []
            i += 1
            while i < n and not lines[i].startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1  # skip closing fence (or EOF)
            code = _escape("\n".join(buf))
            cls = ' class="language-{}"'.format(html.escape(lang, quote=True)) if lang else ""
            out.append("<pre><code{}>{}</code></pre>".format(cls, code))
            continue
        if _HR_RE.match(stripped):
            out.append("<hr />")
            i += 1
            continue
        if "|" in line and i + 1 < n and _TABLE_SEP_RE.match(lines[i + 1]):
            table_html, i = _parse_table(lines, i)
            out.append(table_html)
            continue
        if _UL_RE.match(line) or _OL_RE.match(line):
            ordered = bool(_OL_RE.match(line))
            list_html, i = _parse_list(lines, i, ordered)
            out.append(list_html)
            continue
        if _QUOTE_RE.match(line):
            buf = []
            while i < n:
                qm = _QUOTE_RE.match(lines[i])
                if not qm:
                    break
                buf.append(qm.group(1))
                i += 1
            inner = convert("\n".join(buf))
            out.append("<blockquote>{}</blockquote>".format(inner))
            continue
        # Plain paragraph: gather consecutive non-blank lines that do not
        # start a new block.
        buf = [stripped]
        i += 1
        while i < n:
            nxt = lines[i]
            if not nxt.strip():
                break
            if (
                _HEADING_RE.match(nxt)
                or _FENCE_RE.match(nxt)
                or _HR_RE.match(nxt.strip())
                or _UL_RE.match(nxt)
                or _OL_RE.match(nxt)
                or _QUOTE_RE.match(nxt)
                or ("|" in nxt and i + 1 < n and _TABLE_SEP_RE.match(lines[i + 1]))
            ):
                break
            buf.append(nxt.strip())
            i += 1
        out.append("<p>{}</p>".format(inline(" ".join(buf))))
    return "\n".join(out)


DEFAULT_CSS = """body { font-family: system-ui, sans-serif; max-width: 720px;
  margin: 2rem auto; padding: 0 1rem; line-height: 1.6; color: #1a1a1a; }
pre { background: #f4f4f4; padding: 1rem; overflow-x: auto; border-radius: 6px; }
code { background: #f4f4f4; padding: 0.1em 0.3em; border-radius: 3px; }
pre code { background: none; padding: 0; }
table { border-collapse: collapse; }
th, td { border: 1px solid #ccc; padding: 0.4em 0.8em; }
blockquote { border-left: 3px solid #ccc; margin-left: 0; padding-left: 1rem;
  color: #555; }
"""


def document(markdown, title="Document", css=None):
    """Wrap converted Markdown in a standalone HTML document."""
    body = convert(markdown)
    style = DEFAULT_CSS if css is None else css
    head = (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n"
        '<meta charset="utf-8" />\n'
        "<title>{}</title>\n".format(_escape(title))
    )
    if style:
        head += "<style>\n{}</style>\n".format(style)
    return head + "</head>\n<body>\n" + body + "\n</body>\n</html>\n"


def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(
        prog="md2html", description="Convert Markdown to HTML (stdlib only)."
    )
    parser.add_argument("input", nargs="?", help="Markdown file (default: stdin)")
    parser.add_argument("-o", "--output", help="Output HTML file (default: stdout)")
    parser.add_argument("--title", default="Document", help="Page title")
    parser.add_argument(
        "--fragment",
        action="store_true",
        help="Emit only the body fragment, not a full document",
    )
    parser.add_argument("--no-css", action="store_true", help="Omit the default CSS")
    args = parser.parse_args(argv)

    if args.input:
        try:
            with open(args.input, "r", encoding="utf-8") as f:
                markdown = f.read()
        except OSError as exc:
            print("md2html: cannot read {}: {}".format(args.input, exc), file=sys.stderr)
            return 2
    else:
        markdown = sys.stdin.read()

    if args.fragment:
        result = convert(markdown)
    else:
        result = document(
            markdown, title=args.title, css="" if args.no_css else None
        )

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(result)
        except OSError as exc:
            print("md2html: cannot write {}: {}".format(args.output, exc), file=sys.stderr)
            return 2
    else:
        sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
