#!/usr/bin/env python3
"""Crawl a local HTML file with Crawl4AI and export clean markdown."""

from __future__ import annotations

import argparse
import asyncio
import re
from pathlib import Path

from crawl4ai import AsyncWebCrawler


def normalize_markdown(markdown: str) -> str:
    """Normalize line endings and collapse repeated blank lines."""
    text = markdown.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]

    normalized: list[str] = []
    blank_count = 0
    for line in lines:
        if line.strip() == "":
            blank_count += 1
            if blank_count > 1:
                continue
            normalized.append("")
        else:
            blank_count = 0
            normalized.append(line)

    output = "\n".join(normalized).strip()
    return f"{output}\n" if output else ""


async def _crawl(html_path: Path) -> str:
    raw_html = html_path.read_text(encoding="utf-8")
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(url="raw://local", raw_html=raw_html)
        return result.markdown


def main() -> None:
    parser = argparse.ArgumentParser(description="Crawl local HTML to markdown")
    parser.add_argument("--input", required=True, help="Input HTML file path")
    parser.add_argument("--output", required=True, help="Output markdown file path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    markdown = asyncio.run(_crawl(input_path))
    normalized = normalize_markdown(markdown)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(normalized, encoding="utf-8")


if __name__ == "__main__":
    main()
