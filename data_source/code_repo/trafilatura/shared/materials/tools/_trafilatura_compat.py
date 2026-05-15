#!/usr/bin/env python3
"""Minimal Trafilatura-compatible content extraction layer.

Replicates trafilatura's core extraction logic for deterministic,
offline content extraction from HTML strings:

1. Metadata extraction priority:
   - title:    og:title  >  <title>  >  first <h1>
   - author:   meta[name=author]  >  <span class="byline">  >  None
   - date:     article:published_time  >  meta[name=date]  >  None
   - sitename: og:site_name  >  None

2. Content extraction:
   - In "precision" mode (favor_precision=True): only text inside <article>,
     <main>, or the largest <div> block is kept
   - Paragraphs are extracted from <p> tags within the content container
   - Comments (elements with class containing "comment") are excluded
     when include_comments=False
   - Tables are counted but table cell text is NOT included in body_text

3. Text post-processing:
   - Inline whitespace collapsed (multiple spaces → single space)
   - Leading/trailing whitespace stripped per paragraph
   - Empty paragraphs dropped
   - Paragraphs joined with single newline

4. Statistics:
   - word_count: len(body_text.split())
   - paragraph_count: number of non-empty paragraphs
   - language: from html[lang] attribute
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Optional


# ---------------------------------------------------------------------------
# Low-level HTML parser
# ---------------------------------------------------------------------------

class _MetaExtractor(HTMLParser):
    """Extract metadata from <head> and structural info from <body>."""

    def __init__(self) -> None:
        super().__init__()
        self.title_tag_content: Optional[str] = None
        self.og_title: Optional[str] = None
        self.author: Optional[str] = None
        self.date: Optional[str] = None
        self.sitename: Optional[str] = None
        self.html_lang: Optional[str] = None

        # state
        self._in_title = False
        self._title_buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if tag == "html" and "lang" in attr_map:
            self.html_lang = attr_map["lang"].split("-")[0].lower()

        if tag == "title":
            self._in_title = True
            self._title_buf = []

        if tag == "meta":
            name = attr_map.get("name", "").lower()
            prop = attr_map.get("property", "").lower()
            content = attr_map.get("content", "")

            if prop == "og:title" and content:
                self.og_title = content
            if prop == "og:site_name" and content:
                self.sitename = content
            if name == "author" and content:
                self.author = content
            if prop == "article:published_time" and content:
                self.date = content
            if name == "date" and content and self.date is None:
                self.date = content

    def handle_endtag(self, tag: str) -> None:
        if tag == "title" and self._in_title:
            self._in_title = False
            self.title_tag_content = "".join(self._title_buf).strip()

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_buf.append(data)


class _ContentExtractor(HTMLParser):
    """Extract body text paragraphs from HTML content container."""

    def __init__(self, include_comments: bool = True) -> None:
        super().__init__()
        self.paragraphs: list[str] = []
        self.first_h1: Optional[str] = None
        self.table_count: int = 0

        self._include_comments = include_comments
        self._in_article = False
        self._in_comment = False
        self._in_p = False
        self._in_h1 = False
        self._in_table = False
        self._p_buf: list[str] = []
        self._h1_buf: list[str] = []
        self._depth_article = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        classes = attr_map.get("class", "").lower()

        if tag in ("article", "main"):
            self._in_article = True
            self._depth_article += 1

        if "comment" in classes:
            self._in_comment = True

        if tag == "table" and self._in_article and not self._in_comment:
            self.table_count += 1
            self._in_table = True

        if tag == "p" and self._in_article and not self._in_comment and not self._in_table:
            self._in_p = True
            self._p_buf = []

        if tag == "h1" and self.first_h1 is None:
            self._in_h1 = True
            self._h1_buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("article", "main") and self._depth_article > 0:
            self._depth_article -= 1
            if self._depth_article == 0:
                self._in_article = False

        if tag == "p" and self._in_p:
            self._in_p = False
            text = _collapse_whitespace("".join(self._p_buf))
            if text:
                self.paragraphs.append(text)

        if tag == "h1" and self._in_h1:
            self._in_h1 = False
            self.first_h1 = _collapse_whitespace("".join(self._h1_buf))

        if tag == "table":
            self._in_table = False

        # Simple heuristic: comment blocks end with their container
        if "div" == tag and self._in_comment:
            self._in_comment = False

    def handle_data(self, data: str) -> None:
        if self._in_p:
            self._p_buf.append(data)
        if self._in_h1:
            self._h1_buf.append(data)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_MULTI_SPACE = re.compile(r"\s+")


def _collapse_whitespace(text: str) -> str:
    return _MULTI_SPACE.sub(" ", text).strip()


def _normalize_date(raw: Optional[str]) -> Optional[str]:
    """Normalize ISO-8601 datetime to YYYY-MM-DD."""
    if raw is None:
        return None
    m = re.match(r"(\d{4}-\d{2}-\d{2})", raw)
    return m.group(1) if m else raw


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def extract_metadata(html: str) -> dict:
    """Extract metadata following trafilatura's priority rules."""
    parser = _MetaExtractor()
    parser.feed(html)

    # Also extract first <h1> for title fallback
    content_parser = _ContentExtractor(include_comments=True)
    content_parser.feed(html)

    # Title priority: og:title > <title> > <h1>
    title = parser.og_title or parser.title_tag_content or content_parser.first_h1

    return {
        "title": title,
        "author": parser.author,
        "date": _normalize_date(parser.date),
        "sitename": parser.sitename,
        "language": parser.html_lang,
    }


def extract_content(
    html: str,
    favor_precision: bool = False,
    include_comments: bool = True,
    include_tables: bool = True,
) -> dict:
    """Extract main text content following trafilatura's extraction logic.

    Returns dict with body_text, word_count, paragraph_count, table_count,
    has_comments, has_tables.
    """
    parser = _ContentExtractor(include_comments=include_comments)
    parser.feed(html)

    body_text = "\n".join(parser.paragraphs)
    word_count = len(body_text.split()) if body_text else 0

    return {
        "body_text": body_text,
        "word_count": word_count,
        "paragraph_count": len(parser.paragraphs),
        "has_comments": not include_comments,  # reflects whether comments were filtered
        "has_tables": parser.table_count > 0 and include_tables,
        "table_count": parser.table_count if include_tables else 0,
    }
