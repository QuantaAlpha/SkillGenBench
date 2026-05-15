#!/usr/bin/env python3
"""Coqui TTS Summary Builder: generate speech and produce comprehensive TTS summary JSON.

Includes audio statistics, model metadata, and text statistics.
"""

import argparse
import json
import os
import sys

import numpy as np


def main():
    parser = argparse.ArgumentParser(description="Coqui TTS summary builder")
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
    wav = tts.tts(text=text)

    sr = tts.synthesizer.output_sample_rate
    wav_array = np.array(wav)
    total_samples = len(wav_array)
    duration_seconds = total_samples / sr

    speakers = tts.speakers
    languages = tts.languages

    result = {
        "schema": "coqui_tts_summary_v1",
        "source_file": os.path.basename(args.input),
        "model_name": args.model,
        "sample_rate": sr,
        "total_samples": total_samples,
        "duration_seconds": round(duration_seconds, 4),
        "is_multi_speaker": tts.is_multi_speaker,
        "is_multi_lingual": tts.is_multi_lingual,
        "num_speakers": len(speakers) if speakers else 0,
        "num_languages": len(languages) if languages else 0,
        "text_char_count": len(text),
        "text_word_count": len(text.split()),
        "gen_text": text,
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
