#!/usr/bin/env python3
"""Extract per-page text from a PDF with pdfplumber."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pdfplumber


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract page text from a PDF")
    parser.add_argument("--input", required=True, help="Input PDF path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    with pdfplumber.open(input_path) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]

    payload = {
        "source_file": input_path.name,
        "page_count": len(pages),
        "pages": pages,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
