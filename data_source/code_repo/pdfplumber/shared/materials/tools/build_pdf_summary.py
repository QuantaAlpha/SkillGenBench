#!/usr/bin/env python3
"""Build strict summary JSON from a PDF using pdfplumber."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import pdfplumber


def build_summary(input_path: Path) -> dict:
    with pdfplumber.open(input_path) as pdf:
        texts = [page.extract_text() or "" for page in pdf.pages]
        words = [page.extract_words() for page in pdf.pages]

    combined_text = "\n\n".join(texts)
    compact = re.sub(r"\s+", " ", combined_text).strip()

    return {
        "source_file": input_path.name,
        "page_count": len(texts),
        "first_page_first_line": texts[0].splitlines()[0] if texts and texts[0] else "",
        "second_page_first_word": words[1][0]["text"] if len(words) > 1 and words[1] else "",
        "first_page_word_count": len(words[0]) if words else 0,
        "second_page_word_count": len(words[1]) if len(words) > 1 else 0,
        "total_word_count": sum(len(page_words) for page_words in words),
        "combined_char_count": len(combined_text),
        "combined_text_sha256": hashlib.sha256(combined_text.encode("utf-8")).hexdigest(),
        "combined_text_preview": compact[:80],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build PDFPlumber summary JSON")
    parser.add_argument("--input", required=True, help="Input PDF path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    summary = build_summary(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
