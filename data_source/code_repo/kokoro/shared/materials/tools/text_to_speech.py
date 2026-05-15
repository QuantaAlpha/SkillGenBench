#!/usr/bin/env python3
"""Generate speech audio from text using Kokoro KPipeline."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import soundfile as sf

from kokoro import KPipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Text-to-speech via Kokoro")
    parser.add_argument("--input", required=True, help="Input text file path")
    parser.add_argument("--output", required=True, help="Output WAV file path")
    parser.add_argument("--voice", default="af_heart", help="Voice name (default: af_heart)")
    parser.add_argument("--lang", default="a", help="Language code (default: a = American English)")
    parser.add_argument("--speed", type=float, default=1.0, help="Speech speed (default: 1.0)")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    text = input_path.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError("Input text file is empty")

    pipeline = KPipeline(lang_code=args.lang)
    generator = pipeline(text, voice=args.voice, speed=args.speed)

    audio_segments: list[np.ndarray] = []
    for _i, (_gs, _ps, audio) in enumerate(generator):
        audio_segments.append(audio)

    if not audio_segments:
        raise RuntimeError("No audio generated")

    full_audio = np.concatenate(audio_segments)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(output_path), full_audio, 24000)


if __name__ == "__main__":
    main()
