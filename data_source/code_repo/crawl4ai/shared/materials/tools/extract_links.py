#!/usr/bin/env python3
"""Extract links from a local HTML file using Crawl4AI and export as JSON."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from crawl4ai import AsyncWebCrawler


async def _crawl(html_path: Path) -> dict:
    raw_html = html_path.read_text(encoding="utf-8")
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(url="raw://local", raw_html=raw_html)
        return result.links


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract links from HTML")
    parser.add_argument("--input", required=True, help="Input HTML file path")
    parser.add_argument("--output", required=True, help="Output JSON file path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    links = asyncio.run(_crawl(input_path))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(links, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
