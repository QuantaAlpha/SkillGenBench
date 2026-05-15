#!/usr/bin/env python3
"""Coqui TTS Text-to-Speech: generate WAV audio from a text file.

Uses the default English single-speaker model (tacotron2-DDC).
Output sample rate: 22050 Hz (model-dependent).
"""

import argparse
import os
import sys


def main():
    parser = argparse.ArgumentParser(description="Coqui TTS text to speech")
    parser.add_argument("--input", required=True, help="Input text file path")
    parser.add_argument("--output", required=True, help="Output WAV file path")
    parser.add_argument("--model", default="tts_models/en/ljspeech/tacotron2-DDC",
                        help="Model name (default: tts_models/en/ljspeech/tacotron2-DDC)")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    with open(args.input, "r", encoding="utf-8") as f:
        text = f.read().strip()

    if not text:
        print("Error: input file is empty", file=sys.stderr)
        sys.exit(1)

    from TTS.api import TTS

    tts = TTS(model_name=args.model)
    tts.tts_to_file(text=text, file_path=args.output)

    sr = tts.synthesizer.output_sample_rate
    print(f"Saved: {args.output} ({sr} Hz)")


if __name__ == "__main__":
    main()
