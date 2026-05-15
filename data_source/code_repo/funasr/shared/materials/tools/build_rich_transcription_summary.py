#!/usr/bin/env python3
"""Build strict summary JSON from a FunASR rich transcription string."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

try:
    from funasr.utils.postprocess_utils import rich_transcription_postprocess
except Exception:
    from _funasr_postprocess_compat import EMO_SET, rich_transcription_postprocess
else:
    from _funasr_postprocess_compat import EMO_SET


def build_summary(input_path: Path) -> dict:
    raw_text = input_path.read_text(encoding="utf-8").strip()
    normalized = rich_transcription_postprocess(raw_text)

    final_emotion_symbol = normalized[-1] if normalized and normalized[-1] in EMO_SET else ""

    return {
        "source_file": input_path.name,
        "postprocess_function": "rich_transcription_postprocess",
        "normalized_text": normalized,
        "normalized_sha256": hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
        "normalized_length": len(normalized),
        "language_token_count": sum(raw_text.count(token) for token in ("<|zh|>", "<|en|>", "<|yue|>", "<|ja|>", "<|ko|>", "<|nospeech|>")),
        "applause_token_count": raw_text.count("<|Applause|>"),
        "happy_token_count": raw_text.count("<|HAPPY|>"),
        "unknown_event_count": raw_text.count("<|Event_UNK|>"),
        "applause_emoji_count": normalized.count("👏"),
        "final_emotion_symbol": final_emotion_symbol,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build FunASR rich transcription summary")
    parser.add_argument("--input", required=True, help="Input text file path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    summary = build_summary(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
