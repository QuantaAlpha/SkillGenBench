#!/usr/bin/env python3
"""Rewrite a PDF with reordered pages and exact metadata."""

from __future__ import annotations

import argparse
from pathlib import Path

from pypdf import PdfReader, PdfWriter


def rewrite_pdf(input_path: Path, output_path: Path) -> None:
    reader = PdfReader(str(input_path))
    writer = PdfWriter()

    writer.add_page(reader.pages[1])
    writer.add_page(reader.pages[0])
    writer.add_metadata(
        {
            "/Title": "PyPDF2 Skill Demo",
            "/Producer": "code_repo",
            "/Subject": "metadata-roundtrip",
        }
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("wb") as f:
        writer.write(f)


def main() -> None:
    parser = argparse.ArgumentParser(description="Rewrite PDF with page reordering and metadata")
    parser.add_argument("--input", required=True, help="Input PDF path")
    parser.add_argument("--output", required=True, help="Output PDF path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    rewrite_pdf(input_path, output_path)


if __name__ == "__main__":
    main()
