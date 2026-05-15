#!/usr/bin/env python3
"""F5-TTS Audio Info Extractor: generate speech and output audio metadata as JSON.

Extracts sample rate, duration, total samples, and text statistics.
"""

import argparse
import json
import os
import sys


def main():
    parser = argparse.ArgumentParser(description="F5-TTS audio info extraction")
    parser.add_argument("--input", required=True, help="Input text file path")
    parser.add_argument("--output", required=True, help="Output JSON file path")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    with open(args.input, "r", encoding="utf-8") as f:
        gen_text = f.read().strip()

    if not gen_text:
        print("Error: input file is empty", file=sys.stderr)
        sys.exit(1)

    # Locate built-in reference audio
    import f5_tts
    ref_audio = os.path.join(os.path.dirname(f5_tts.__file__), "infer", "examples", "basic", "basic_ref_en.wav")
    ref_text = "Some call me nature, others call me mother nature."

    from f5_tts.api import F5TTS
    tts = F5TTS(model="F5TTS_v1_Base")
    wav, sr, spec = tts.infer(
        ref_file=ref_audio,
        ref_text=ref_text,
        gen_text=gen_text,
    )

    total_samples = len(wav)
    duration_seconds = total_samples / sr

    result = {
        "source_file": os.path.basename(args.input),
        "model": "F5TTS_v1_Base",
        "ref_text": ref_text,
        "sample_rate": sr,
        "total_samples": total_samples,
        "duration_seconds": round(duration_seconds, 4),
        "nfe_step": 32,
        "speed": 1.0,
        "text_char_count": len(gen_text),
        "text_word_count": len(gen_text.split()),
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
