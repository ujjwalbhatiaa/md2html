"""Tests for md2html."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from md2html import convert, document, inline, main

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_heading_levels():
    assert convert("# One") == "<h1>One</h1>"
    assert convert("### Three") == "<h3>Three</h3>"
    assert convert("###### Six") == "<h6>Six</h6>"


def test_heading_closing_hashes_stripped():
    assert convert("## Title ##") == "<h2>Title</h2>"


def test_paragraph():
    assert convert("Hello world") == "<p>Hello world</p>"


def test_paragraph_joins_soft_lines():
    assert convert("line one\nline two") == "<p>line one line two</p>"


def test_paragraphs_split_on_blank_line():
    assert convert("one\n\ntwo") == "<p>one</p>\n<p>two</p>"


def test_bold_and_italic():
    assert inline("a **bold** word") == "a <strong>bold</strong> word"
    assert inline("a __bold__ word") == "a <strong>bold</strong> word"
    assert inline("a *soft* word") == "a <em>soft</em> word"
    assert inline("a _soft_ word") == "a <em>soft</em> word"


def test_nested_inline():
    assert inline("**bold and *italic* inside**") == (
        "<strong>bold and <em>italic</em> inside</strong>"
    )


def test_code_span_not_processed():
    assert inline("use `**not bold**` here") == "use <code>**not bold**</code> here"


def test_code_span_escapes_html():
    assert inline("`<b>`") == "<code>&lt;b&gt;</code>"


def test_link():
    assert inline("[UAlberta](https://www.ualberta.ca)") == (
        '<a href="https://www.ualberta.ca">UAlberta</a>'
    )


def test_link_with_title():
    assert inline('[text](https://example.com "Title")') == (
        '<a href="https://example.com" title="Title">text</a>'
    )


def test_image():
    assert inline("![alt text](pic.png)") == (
        '<img src="pic.png" alt="alt text" />'
    )


def test_strikethrough():
    assert inline("~~gone~~") == "<del>gone</del>"


def test_html_escaped_in_text():
    assert inline("a < b & c > d") == "a &lt; b &amp; c &gt; d"


def test_fenced_code_block():
    out = convert("```python\nprint(1)\n```")
    assert out == '<pre><code class="language-python">print(1)</code></pre>'


def test_fenced_code_block_no_lang():
    out = convert("```\nplain\n```")
    assert out == "<pre><code>plain</code></pre>"


def test_fenced_code_escapes_html():
    out = convert("```\nif a < b:\n```")
    assert "&lt;" in out


def test_unordered_list():
    out = convert("- one\n- two\n- three")
    assert out == "<ul><li>one</li><li>two</li><li>three</li></ul>"


def test_ordered_list():
    out = convert("1. first\n2. second")
    assert out == "<ol><li>first</li><li>second</li></ol>"


def test_nested_list():
    out = convert("- outer\n  - inner\n- outer2")
    assert out == (
        "<ul><li>outer<ul><li>inner</li></ul></li><li>outer2</li></ul>"
    )


def test_list_items_support_inline():
    out = convert("- **bold** item")
    assert out == "<ul><li><strong>bold</strong> item</li></ul>"


def test_blockquote():
    out = convert("> hello\n> world")
    assert out == "<blockquote><p>hello world</p></blockquote>"


def test_blockquote_with_heading():
    out = convert("> # Title")
    assert out == "<blockquote><h1>Title</h1></blockquote>"


def test_horizontal_rule():
    assert convert("---") == "<hr />"
    assert convert("***") == "<hr />"


def test_table():
    md = "| Name | Age |\n| --- | ---: |\n| Ada | 36 |"
    out = convert(md)
    assert "<table>" in out
    assert '<th style="text-align: left">Name</th>' in out
    assert '<th style="text-align: right">Age</th>' in out
    assert "<td" in out and ">Ada</td>" in out
    assert ">36</td>" in out


def test_table_center_alignment():
    md = "| A |\n| :---: |\n| x |"
    out = convert(md)
    assert 'text-align: center' in out


def test_document_wraps_with_title_and_css():
    out = document("# Hi", title="My Page")
    assert out.startswith("<!DOCTYPE html>")
    assert "<title>My Page</title>" in out
    assert "<h1>Hi</h1>" in out
    assert "<style>" in out


def test_document_no_css():
    out = document("hi", css="")
    assert "<style>" not in out



def test_cli_file_to_stdout(tmp_path, capsys):
    src = tmp_path / "doc.md"
    src.write_text("# Hello\n\nSome **bold** text.\n", encoding="utf-8")
    rc = main([str(src), "--fragment"])
    assert rc == 0
    captured = capsys.readouterr()
    assert "<h1>Hello</h1>" in captured.out
    assert "<strong>bold</strong>" in captured.out


def test_cli_output_file(tmp_path):
    src = tmp_path / "doc.md"
    src.write_text("# T\n", encoding="utf-8")
    dst = tmp_path / "out.html"
    rc = main([str(src), "-o", str(dst), "--title", "T"])
    assert rc == 0
    assert "<title>T</title>" in dst.read_text(encoding="utf-8")


def test_cli_missing_input_file():
    assert main(["/nonexistent/file.md"]) == 2


def test_cli_end_to_end_subprocess(tmp_path):
    src = tmp_path / "doc.md"
    src.write_text("# End\n\n- a\n- b\n", encoding="utf-8")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(PROJECT_ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    result = subprocess.run(
        [sys.executable, "-m", "md2html", str(src), "--fragment"],
        capture_output=True,
        text=True,
        cwd=str(tmp_path.parent),
        env=env,
    )
    assert result.returncode == 0
    assert "<h1>End</h1>" in result.stdout
    assert "<ul><li>a</li><li>b</li></ul>" in result.stdout


def test_empty_document():
    assert convert("") == ""
    assert convert("\n\n") == ""
