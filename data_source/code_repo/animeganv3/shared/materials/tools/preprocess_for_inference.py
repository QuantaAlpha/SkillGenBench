#!/usr/bin/env python3
"""AnimeGANv3 image preprocessing: prepare an image for ONNX model inference.

Applies the exact preprocessing pipeline used by AnimeGANv3:
1. Resize so both dimensions are divisible by 8 (keeps aspect ratio)
2. Convert from RGB to BGR color space
3. Normalize pixel values from [0, 255] to [-1, 1]
4. Transpose to NCHW layout (batch, channels, height, width)

Outputs a JSON report with preprocessing statistics.
"""

import argparse
import json
import os
import sys

import cv2
import numpy as np


def _align_to_multiple(value: int, multiple: int = 8) -> int:
    """Round up to nearest multiple."""
    return int(np.ceil(value / multiple) * multiple)


def preprocess_image(image_path: str) -> dict:
    """Preprocess an image following AnimeGANv3 conventions.

    Returns a dict with preprocessing statistics.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Cannot read image: {image_path}")

    original_h, original_w = img.shape[:2]

    # Step 1: Align dimensions to multiple of 8
    new_h = _align_to_multiple(original_h, 8)
    new_w = _align_to_multiple(original_w, 8)
    img_resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)

    # Step 2: img is already BGR (cv2 default) — this is what AnimeGANv3 expects
    # NOTE: No RGB conversion; the ONNX model expects BGR input

    # Step 3: Normalize to [-1, 1]
    img_float = img_resized.astype(np.float32) / 127.5 - 1.0

    # Step 4: Transpose to NCHW (1, 3, H, W)
    img_transposed = np.transpose(img_float, (2, 0, 1))
    img_batch = np.expand_dims(img_transposed, axis=0)

    return {
        "schema": "animeganv3_preprocess_v1",
        "source_file": os.path.basename(image_path),
        "original_height": original_h,
        "original_width": original_w,
        "aligned_height": new_h,
        "aligned_width": new_w,
        "alignment_multiple": 8,
        "color_space": "BGR",
        "normalization_range": [-1.0, 1.0],
        "tensor_layout": "NCHW",
        "tensor_shape": list(img_batch.shape),
        "tensor_dtype": "float32",
        "pixel_mean": round(float(np.mean(img_batch)), 6),
        "pixel_std": round(float(np.std(img_batch)), 6),
        "pixel_min": round(float(np.min(img_batch)), 6),
        "pixel_max": round(float(np.max(img_batch)), 6),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Preprocess image for AnimeGANv3 inference"
    )
    parser.add_argument("--input", required=True, help="Input image file path")
    parser.add_argument("--output", required=True, help="Output JSON report path")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    result = preprocess_image(args.input)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output} (aligned {result['original_height']}x{result['original_width']}"
          f" -> {result['aligned_height']}x{result['aligned_width']})")


if __name__ == "__main__":
    main()
