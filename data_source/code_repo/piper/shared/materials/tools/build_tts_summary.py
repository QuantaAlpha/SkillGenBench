#!/usr/bin/env python3
"""Piper TTS Summary Builder: generate speech and produce comprehensive TTS summary JSON.

Includes audio statistics, voice config metadata, and text statistics.
"""

import argparse
import json
import os
import subprocess
import sys
import wave
from pathlib import Path


def ensure_voice(voice_name: str, download_dir: str) -> str:
    """Ensure voice model is downloaded, return path to .onnx file."""
    onnx_path = os.path.join(download_dir, f"{voice_name}.onnx")
    if not os.path.isfile(onnx_path):
        subprocess.run(
            [sys.executable, "-m", "piper.download_voices",
             "--download-dir", download_dir, voice_name],
            check=True,
        )
    return onnx_path


def main():
    parser = argparse.ArgumentParser(description="Piper TTS summary builder")
    parser.add_argument("--input", required=True, help="Input text file path")
    parser.add_argument("--output", required=True, help="Output JSON file path")
    parser.add_argument("--voice", default="en_US-lessac-medium",
                        help="Voice name (default: en_US-lessac-medium)")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    with open(args.input, "r", encoding="utf-8") as f:
        text = f.read().strip()

    if not text:
        print("Error: input file is empty", file=sys.stderr)
        sys.exit(1)

    download_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".voices")
    os.makedirs(download_dir, exist_ok=True)
    model_path = ensure_voice(args.voice, download_dir)

    from piper import PiperVoice

    voice = PiperVoice.load(model_path)

    # Generate audio to a temp WAV to measure samples/duration
    tmp_wav = args.output + ".tmp.wav"
    with wave.open(tmp_wav, "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)

    with wave.open(tmp_wav, "rb") as wav_file:
        frames = wav_file.getnframes()
        sr = wav_file.getframerate()
        duration = frames / sr if sr > 0 else 0

    os.remove(tmp_wav)

    result = {
        "schema": "piper_tts_summary_v1",
        "source_file": os.path.basename(args.input),
        "voice_name": args.voice,
        "sample_rate": voice.config.sample_rate,
        "total_samples": frames,
        "duration_seconds": round(duration, 4),
        "num_speakers": voice.config.num_speakers,
        "espeak_voice": voice.config.espeak_voice,
        "length_scale": voice.config.length_scale,
        "noise_scale": voice.config.noise_scale,
        "noise_w_scale": voice.config.noise_w_scale,
        "text_char_count": len(text),
        "text_word_count": len(text.split()),
        "gen_text": text,
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
