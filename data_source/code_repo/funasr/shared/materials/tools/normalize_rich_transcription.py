#!/usr/bin/env python3
"""Normalize a FunASR rich transcription string into readable text."""

from __future__ import annotations

import argparse
from pathlib import Path

try:
    from funasr.utils.postprocess_utils import rich_transcription_postprocess
except Exception:
    from _funasr_postprocess_compat import rich_transcription_postprocess


def main() -> None:
    parser = argparse.ArgumentParser(description="Normalize FunASR rich transcription")
    parser.add_argument("--input", required=True, help="Input text file path")
    parser.add_argument("--output", required=True, help="Output text file path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    raw_text = input_path.read_text(encoding="utf-8").strip()
    normalized = rich_transcription_postprocess(raw_text)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(f"{normalized}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
