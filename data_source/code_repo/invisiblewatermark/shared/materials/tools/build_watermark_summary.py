#!/usr/bin/env python3
"""Build strict summary JSON from an InvisibleWatermark roundtrip."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

try:
    from imwatermark import WatermarkDecoder, WatermarkEncoder
except Exception:
    from _watermark_compat import WatermarkDecoder, WatermarkEncoder

import cv2
import numpy as np


def build_summary(input_path: Path, watermark_text: str = "A") -> dict:
    image = cv2.imread(str(input_path))
    if image is None:
        raise RuntimeError(f"Failed to load image: {input_path}")

    encoder = WatermarkEncoder()
    watermark_bytes = watermark_text.encode("utf-8")
    encoder.set_watermark("bytes", watermark_bytes)
    encoded = encoder.encode(image, "dwtDct")

    decoder = WatermarkDecoder("bytes", 8 * len(watermark_bytes))
    decoded = decoder.decode(encoded, "dwtDct").decode("utf-8")

    diff = np.abs(encoded.astype(np.int16) - image.astype(np.int16))
    height, width = image.shape[:2]

    return {
        "source_file": input_path.name,
        "watermark_method": "dwtDct",
        "watermark_type": "bytes",
        "embedded_text": watermark_text,
        "decoded_text": decoded,
        "watermark_bit_length": int(encoder.get_length()),
        "carrier_width": int(width),
        "carrier_height": int(height),
        "mean_abs_pixel_diff": round(float(diff.mean()), 6),
        "max_abs_pixel_diff": int(diff.max()),
        "encoded_sha256": hashlib.sha256(encoded.tobytes()).hexdigest(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build InvisibleWatermark summary JSON")
    parser.add_argument("--input", required=True, help="Input image path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    parser.add_argument("--watermark", default="A", help="ASCII watermark text to embed")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    summary = build_summary(input_path=input_path, watermark_text=args.watermark)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
