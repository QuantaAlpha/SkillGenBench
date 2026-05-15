#!/usr/bin/env python3
"""Convert a local HTML file to Markdown using ScrapeGraphAI's convert_to_md utility."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from scrapegraphai.utils.convert_to_md import convert_to_md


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


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert HTML to Markdown via ScrapeGraphAI")
    parser.add_argument("--input", required=True, help="Input HTML file path")
    parser.add_argument("--output", required=True, help="Output markdown file path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    html_content = input_path.read_text(encoding="utf-8")
    markdown = convert_to_md(html_content)
    normalized = normalize_markdown(markdown)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(normalized, encoding="utf-8")


if __name__ == "__main__":
    main()
