#!/usr/bin/env python3
"""Extract phoneme transcriptions from text using Kokoro KPipeline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from kokoro import KPipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract phonemes via Kokoro")
    parser.add_argument("--input", required=True, help="Input text file path")
    parser.add_argument("--output", required=True, help="Output JSON file path")
    parser.add_argument("--voice", default="af_heart", help="Voice name (default: af_heart)")
    parser.add_argument("--lang", default="a", help="Language code (default: a = American English)")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    text = input_path.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError("Input text file is empty")

    pipeline = KPipeline(lang_code=args.lang)
    generator = pipeline(text, voice=args.voice)

    segments: list[dict] = []
    for i, (gs, ps, audio) in enumerate(generator):
        segments.append({
            "index": i,
            "graphemes": gs,
            "phonemes": ps,
            "audio_samples": len(audio),
        })

    result = {
        "source_file": input_path.name,
        "lang_code": args.lang,
        "voice": args.voice,
        "segment_count": len(segments),
        "segments": segments,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
