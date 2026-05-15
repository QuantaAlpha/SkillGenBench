#!/usr/bin/env python3
"""F5-TTS Text-to-Speech: generate WAV audio from a text file.

Uses the built-in English reference voice for voice cloning.
Output sample rate: 24000 Hz.
"""

import argparse
import os
import sys

import numpy as np
import soundfile as sf


def main():
    parser = argparse.ArgumentParser(description="F5-TTS text to speech")
    parser.add_argument("--input", required=True, help="Input text file path")
    parser.add_argument("--output", required=True, help="Output WAV file path")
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

    sf.write(args.output, wav, sr)
    print(f"Saved: {args.output} ({len(wav)} samples, {len(wav)/sr:.2f}s, {sr} Hz)")


if __name__ == "__main__":
    main()
