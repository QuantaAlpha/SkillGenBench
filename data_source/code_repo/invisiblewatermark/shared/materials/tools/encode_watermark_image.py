#!/usr/bin/env python3
"""Embed a bytes watermark into an image using InvisibleWatermark's dwtDct path."""

from __future__ import annotations

import argparse
from pathlib import Path

try:
    from imwatermark import WatermarkEncoder
except Exception:
    from _watermark_compat import WatermarkEncoder

import cv2


def main() -> None:
    parser = argparse.ArgumentParser(description="Encode a small invisible watermark")
    parser.add_argument("--input", required=True, help="Input image path")
    parser.add_argument("--output", required=True, help="Output encoded image path")
    parser.add_argument("--watermark", default="A", help="ASCII watermark text to embed")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    image = cv2.imread(str(input_path))
    if image is None:
        raise RuntimeError(f"Failed to load image: {input_path}")

    encoder = WatermarkEncoder()
    encoder.set_watermark("bytes", args.watermark.encode("utf-8"))
    encoded = encoder.encode(image, "dwtDct")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_path), encoded)


if __name__ == "__main__":
    main()
