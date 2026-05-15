#!/usr/bin/env python3
"""Build strict summary JSON from a pypdf rewrite roundtrip."""

from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

from pypdf import PdfReader

from rewrite_pdf_with_metadata import rewrite_pdf


def build_summary(input_path: Path) -> dict:
    with tempfile.TemporaryDirectory() as tmpdir:
        rewritten_path = Path(tmpdir) / "rewritten.pdf"
        rewrite_pdf(input_path, rewritten_path)

        pdf_bytes = rewritten_path.read_bytes()
        reader = PdfReader(str(rewritten_path))
        metadata = reader.metadata or {}

        return {
            "source_file": input_path.name,
            "page_count": len(reader.pages),
            "first_page_text": (reader.pages[0].extract_text() or "").strip(),
            "second_page_text": (reader.pages[1].extract_text() or "").strip(),
            "metadata_title": metadata.get("/Title", ""),
            "metadata_producer": metadata.get("/Producer", ""),
            "metadata_subject": metadata.get("/Subject", ""),
            "output_sha256": hashlib.sha256(pdf_bytes).hexdigest(),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build PyPDF2 rewrite summary JSON")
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
