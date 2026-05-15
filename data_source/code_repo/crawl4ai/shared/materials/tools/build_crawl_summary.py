#!/usr/bin/env python3
"""Build strict summary JSON from Crawl4AI markdown extraction."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
from pathlib import Path

from crawl4ai import AsyncWebCrawler


HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
BULLET_RE = re.compile(r"^\s*[-*]\s+\S")
ALIGNMENT_ROW_RE = re.compile(r"^\|\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$")


def normalize_markdown(markdown: str) -> str:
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


def extract_headings(markdown: str) -> list[tuple[int, str]]:
    headings: list[tuple[int, str]] = []
    for raw_line in markdown.splitlines():
        line = raw_line.strip()
        match = HEADING_RE.match(line)
        if not match:
            continue
        level = len(match.group(1))
        title = match.group(2).strip().strip("#").strip()
        headings.append((level, title))
    return headings


def count_bullets(markdown: str) -> int:
    count = 0
    for raw_line in markdown.splitlines():
        if BULLET_RE.match(raw_line):
            count += 1
    return count


def count_table_rows(markdown: str) -> int:
    lines = markdown.splitlines()
    blocks: list[list[str]] = []
    current: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|"):
            current.append(stripped)
            continue
        if current:
            blocks.append(current)
            current = []

    if current:
        blocks.append(current)

    total_data_rows = 0
    for block in blocks:
        if len(block) < 2:
            continue
        if not ALIGNMENT_ROW_RE.match(block[1]):
            continue
        total_data_rows += max(0, len(block) - 2)

    return total_data_rows


def count_links_from_markdown(markdown: str) -> dict[str, int]:
    """Count links in markdown text by pattern matching."""
    link_re = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
    total = 0
    external = 0
    internal = 0
    for match in link_re.finditer(markdown):
        url = match.group(2)
        total += 1
        if url.startswith("http://") or url.startswith("https://"):
            external += 1
        else:
            internal += 1
    return {"total": total, "external": external, "internal": internal}


async def _crawl(html_path: Path) -> str:
    raw_html = html_path.read_text(encoding="utf-8")
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(url="raw://local", raw_html=raw_html)
        return result.markdown


def build_summary(input_path: Path, preview_chars: int) -> dict:
    markdown_raw = asyncio.run(_crawl(input_path))
    markdown = normalize_markdown(markdown_raw)

    headings = extract_headings(markdown)
    first_heading = headings[0][1] if headings else ""
    link_stats = count_links_from_markdown(markdown)

    compact = re.sub(r"\s+", " ", markdown).strip()
    preview = compact[:preview_chars]

    summary = {
        "source_file": input_path.name,
        "content_format": "crawl4ai_markdown_v1",
        "markdown_sha256": hashlib.sha256(markdown.encode("utf-8")).hexdigest(),
        "heading_count": len(headings),
        "first_heading": first_heading,
        "bullet_item_count": count_bullets(markdown),
        "table_row_count": count_table_rows(markdown),
        "link_count": link_stats["total"],
        "external_link_count": link_stats["external"],
        "internal_link_count": link_stats["internal"],
        "char_count": len(markdown),
        "line_count": len(markdown.splitlines()),
        "text_preview": preview,
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Crawl4AI summary JSON")
    parser.add_argument("--input", required=True, help="Input HTML file path")
    parser.add_argument("--output", required=True, help="Output JSON file path")
    parser.add_argument(
        "--preview-chars",
        type=int,
        default=120,
        help="Length of text_preview after whitespace normalization",
    )
    args = parser.parse_args()

    if args.preview_chars < 40 or args.preview_chars > 300:
        raise ValueError("--preview-chars must be between 40 and 300")

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    summary = build_summary(input_path=input_path, preview_chars=args.preview_chars)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
