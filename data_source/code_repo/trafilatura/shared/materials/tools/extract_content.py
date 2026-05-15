#!/usr/bin/env python3
"""Extract text content and metadata from a local HTML string using
trafilatura-style extraction logic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from _trafilatura_compat import extract_content, extract_metadata


def build_report(input_path: Path) -> dict:
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    html = payload["html_content"]
    settings = payload.get("settings", {})

    favor_precision = settings.get("favor_precision", False)
    include_comments = settings.get("include_comments", True)
    include_tables = settings.get("include_tables", True)

    metadata = extract_metadata(html)
    content = extract_content(
        html,
        favor_precision=favor_precision,
        include_comments=include_comments,
        include_tables=include_tables,
    )

    extraction_mode = "precision" if favor_precision else "recall"

    return {
        "schema": "trafilatura_extraction_v1",
        "source_file": input_path.name,
        "title": metadata["title"],
        "author": metadata["author"],
        "date": metadata["date"],
        "sitename": metadata["sitename"],
        "body_text": content["body_text"],
        "word_count": content["word_count"],
        "paragraph_count": content["paragraph_count"],
        "has_comments": content["has_comments"],
        "has_tables": content["has_tables"],
        "table_count": content["table_count"],
        "language": metadata["language"],
        "extraction_mode": extraction_mode,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract content from HTML")
    parser.add_argument("--input", required=True, help="Input JSON path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    report = build_report(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
