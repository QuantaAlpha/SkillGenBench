#!/usr/bin/env python3
"""Coqui TTS Model Info Extractor: load a TTS model and output its metadata as JSON.

Extracts model properties without generating audio.
"""

import argparse
import json
import os
import sys


def main():
    parser = argparse.ArgumentParser(description="Coqui TTS model info extraction")
    parser.add_argument("--input", required=True, help="Input text file path")
    parser.add_argument("--output", required=True, help="Output JSON file path")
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

    result = {
        "source_file": os.path.basename(args.input),
        "model_name": args.model,
        "sample_rate": tts.synthesizer.output_sample_rate,
        "is_multi_speaker": tts.is_multi_speaker,
        "is_multi_lingual": tts.is_multi_lingual,
        "speakers": tts.speakers,
        "languages": tts.languages,
        "text_char_count": len(text),
        "text_word_count": len(text.split()),
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
