#!/usr/bin/env python3
"""Export DoclingDocument dictionary JSON from a local document."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from docling.document_converter import DocumentConverter


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Docling document dict")
    parser.add_argument("--input", required=True, help="Input document path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    converter = DocumentConverter()
    result = converter.convert(input_path)
    data = result.document.export_to_dict()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
