#!/usr/bin/env python3
"""Piper TTS Text-to-Speech: generate WAV audio from a text file.

Uses the en_US-lessac-medium voice model (auto-downloads if needed).
Output sample rate: 22050 Hz (model-dependent).
"""

import argparse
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
    parser = argparse.ArgumentParser(description="Piper TTS text to speech")
    parser.add_argument("--input", required=True, help="Input text file path")
    parser.add_argument("--output", required=True, help="Output WAV file path")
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
    with wave.open(args.output, "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)

    sr = voice.config.sample_rate
    print(f"Saved: {args.output} ({sr} Hz)")


if __name__ == "__main__":
    main()
