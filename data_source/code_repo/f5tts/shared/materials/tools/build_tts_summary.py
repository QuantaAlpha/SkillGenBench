#!/usr/bin/env python3
"""F5-TTS Summary Builder: generate speech and produce comprehensive TTS summary JSON.

Includes audio statistics, spectrogram dimensions, and synthesis parameters.
"""

import argparse
import json
import os
import sys


def main():
    parser = argparse.ArgumentParser(description="F5-TTS TTS summary builder")
    parser.add_argument("--input", required=True, help="Input text file path")
    parser.add_argument("--output", required=True, help="Output JSON file path")
    parser.add_argument("--nfe_step", type=int, default=32, help="Denoising steps (default: 32)")
    parser.add_argument("--speed", type=float, default=1.0, help="Speech speed (default: 1.0)")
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
        nfe_step=args.nfe_step,
        speed=args.speed,
    )

    total_samples = len(wav)
    duration_seconds = total_samples / sr

    result = {
        "schema": "f5tts_summary_v1",
        "source_file": os.path.basename(args.input),
        "model": "F5TTS_v1_Base",
        "ref_text": ref_text,
        "gen_text": gen_text,
        "sample_rate": sr,
        "total_samples": total_samples,
        "duration_seconds": round(duration_seconds, 4),
        "nfe_step": args.nfe_step,
        "cfg_strength": 2,
        "speed": args.speed,
        "spec_shape": list(spec.shape),
        "text_char_count": len(gen_text),
        "text_word_count": len(gen_text.split()),
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
