#!/usr/bin/env python3
"""Build strict summary JSON from Kokoro TTS generation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from kokoro import KPipeline

SAMPLE_RATE = 24000


def build_summary(input_path: Path, voice: str, lang_code: str, speed: float) -> dict:
    text = input_path.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError("Input text file is empty")

    pipeline = KPipeline(lang_code=lang_code)
    generator = pipeline(text, voice=voice, speed=speed)

    audio_segments: list[np.ndarray] = []
    all_graphemes: list[str] = []
    all_phonemes: list[str] = []

    for _i, (gs, ps, audio) in enumerate(generator):
        audio_segments.append(audio)
        all_graphemes.append(gs)
        all_phonemes.append(ps)

    if not audio_segments:
        raise RuntimeError("No audio generated")

    full_audio = np.concatenate(audio_segments)
    total_samples = len(full_audio)
    duration_seconds = round(total_samples / SAMPLE_RATE, 3)

    summary = {
        "source_file": input_path.name,
        "voice": voice,
        "lang_code": lang_code,
        "speed": speed,
        "sample_rate": SAMPLE_RATE,
        "total_samples": total_samples,
        "duration_seconds": duration_seconds,
        "segment_count": len(audio_segments),
        "graphemes": all_graphemes,
        "phonemes": all_phonemes,
        "text_char_count": len(text),
        "text_word_count": len(text.split()),
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Kokoro TTS summary JSON")
    parser.add_argument("--input", required=True, help="Input text file path")
    parser.add_argument("--output", required=True, help="Output JSON file path")
    parser.add_argument("--voice", default="af_heart", help="Voice name (default: af_heart)")
    parser.add_argument("--lang", default="a", help="Language code (default: a = American English)")
    parser.add_argument("--speed", type=float, default=1.0, help="Speech speed (default: 1.0)")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    summary = build_summary(
        input_path=input_path,
        voice=args.voice,
        lang_code=args.lang,
        speed=args.speed,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
