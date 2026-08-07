from __future__ import annotations

import httpx
import respx

from src.agent.tools.reader_tool import ReaderTool

SAMPLE_HTML = """
<html>
<head><title>Sample Article</title></head>
<body>
  <nav>Home | About</nav>
  <article>
    <h1>Sample Article</h1>
    <p>This is the main content of the article that should be extracted.</p>
    <p>It has multiple paragraphs of useful information.</p>
  </article>
  <footer>Copyright 2026</footer>
</body>
</html>
"""


@respx.mock
def test_read_extracts_clean_text(test_settings):
    respx.get("https://example.com/article").mock(
        return_value=httpx.Response(200, text=SAMPLE_HTML)
    )
    tool = ReaderTool(test_settings)

    doc = tool.read("https://example.com/article")

    assert doc.fetched_successfully is True
    assert "main content of the article" in doc.content
    assert doc.char_count > 0


@respx.mock
def test_read_fails_soft_on_http_error(test_settings):
    respx.get("https://example.com/missing").mock(return_value=httpx.Response(404))
    tool = ReaderTool(test_settings)

    doc = tool.read("https://example.com/missing")

    assert doc.fetched_successfully is False
    assert doc.error is not None
    assert doc.content == ""


@respx.mock
def test_read_truncates_to_max_chars(test_settings):
    long_html = "<html><body><article>" + ("word " * 5000) + "</article></body></html>"
    respx.get("https://example.com/long").mock(return_value=httpx.Response(200, text=long_html))
    tool = ReaderTool(test_settings)

    doc = tool.read("https://example.com/long")

    assert doc.char_count <= test_settings.max_chars_per_source
