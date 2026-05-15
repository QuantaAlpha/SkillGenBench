#!/usr/bin/env python3
"""Build strict summary JSON from ScrapeGraphAI HTML processing utilities."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from scrapegraphai.utils.cleanup_html import cleanup_html
from scrapegraphai.utils.convert_to_md import convert_to_md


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


def build_summary(input_path: Path, base_url: str, preview_chars: int) -> dict:
    html_content = input_path.read_text(encoding="utf-8")

    # Use cleanup_html for metadata
    title, minimized_body, link_urls, image_urls, script_content = cleanup_html(
        html_content, base_url
    )

    # Use convert_to_md for markdown conversion
    markdown_raw = convert_to_md(html_content)
    markdown = normalize_markdown(markdown_raw)

    headings = extract_headings(markdown)
    first_heading = headings[0][1] if headings else ""

    compact = re.sub(r"\s+", " ", markdown).strip()
    preview = compact[:preview_chars]

    summary = {
        "source_file": input_path.name,
        "title": title,
        "content_format": "scrapegraphai_md_v1",
        "markdown_sha256": hashlib.sha256(markdown.encode("utf-8")).hexdigest(),
        "heading_count": len(headings),
        "first_heading": first_heading,
        "bullet_item_count": count_bullets(markdown),
        "table_row_count": count_table_rows(markdown),
        "link_count": len(link_urls),
        "image_count": len(image_urls),
        "char_count": len(markdown),
        "line_count": len(markdown.splitlines()),
        "text_preview": preview,
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Build ScrapeGraphAI summary JSON")
    parser.add_argument("--input", required=True, help="Input HTML file path")
    parser.add_argument("--output", required=True, help="Output JSON file path")
    parser.add_argument(
        "--base-url",
        default="https://example.com",
        help="Base URL for resolving relative links (default: https://example.com)",
    )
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

    summary = build_summary(
        input_path=input_path, base_url=args.base_url, preview_chars=args.preview_chars
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
