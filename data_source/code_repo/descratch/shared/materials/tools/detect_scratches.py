#!/usr/bin/env python3
"""DeScratch scratch detection: detect and mask scratches in old photos.

Implements a scratch detection pipeline following the conventions used by
Bringing-Old-Photos-Back-to-Life:
1. Convert to grayscale
2. Apply morphological gradient to highlight thin structures
3. Directional filtering to find elongated scratches
4. Threshold at 0.5 (the pipeline's default binarization threshold)
5. Morphological cleanup: close(k=3) → open(k=3)
6. Generate binary scratch mask and statistics

The actual model uses a U-Net with input_size=full_size, but this script
replicates the preprocessing and postprocessing logic without the model.

Outputs a JSON report with scratch detection metrics.
"""

import argparse
import json
import math
import os
import sys

import cv2
import numpy as np


def _pad_to_multiple(value: int, multiple: int = 16) -> int:
    """Round up to nearest multiple."""
    return int(math.ceil(value / multiple) * multiple)


def detect_scratches(
    image_path: str,
    binarize_threshold: float = 0.5,
    morph_close_kernel: int = 3,
    morph_open_kernel: int = 3,
    min_scratch_length: int = 20,
) -> dict:
    """Detect scratches in an old photo.

    Uses edge-based heuristics to estimate scratch locations.
    Returns a dict with scratch detection metrics.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Cannot read image: {image_path}")

    original_h, original_w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Step 1: Morphological gradient to highlight thin structures
    morph_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    gradient = cv2.morphologyEx(gray, cv2.MORPH_GRADIENT, morph_kernel)

    # Step 2: Directional filtering — scratches are typically elongated
    # Vertical scratch kernel
    vert_kernel = np.zeros((15, 3), dtype=np.float32)
    vert_kernel[:, 1] = 1.0 / 15.0
    vert_response = cv2.filter2D(gradient.astype(np.float32), -1, vert_kernel)

    # Horizontal scratch kernel
    horiz_kernel = np.zeros((3, 15), dtype=np.float32)
    horiz_kernel[1, :] = 1.0 / 15.0
    horiz_response = cv2.filter2D(gradient.astype(np.float32), -1, horiz_kernel)

    # Combined scratch response (max of directional responses)
    scratch_response = np.maximum(vert_response, horiz_response)

    # Normalize to [0, 1]
    sr_min, sr_max = float(np.min(scratch_response)), float(np.max(scratch_response))
    if sr_max - sr_min > 1e-6:
        scratch_normalized = (scratch_response - sr_min) / (sr_max - sr_min)
    else:
        scratch_normalized = np.zeros_like(scratch_response)

    # Step 3: Binarize at threshold (default 0.5 — same as pipeline)
    scratch_binary = (scratch_normalized >= binarize_threshold).astype(np.uint8) * 255

    # Step 4: Morphological cleanup — close then open (same as pipeline postprocessing)
    close_kern = np.ones((morph_close_kernel, morph_close_kernel), np.uint8)
    open_kern = np.ones((morph_open_kernel, morph_open_kernel), np.uint8)
    scratch_cleaned = cv2.morphologyEx(scratch_binary, cv2.MORPH_CLOSE, close_kern)
    scratch_cleaned = cv2.morphologyEx(scratch_cleaned, cv2.MORPH_OPEN, open_kern)

    # Step 5: Statistics
    total_pixels = original_h * original_w
    scratch_pixels = int(np.sum(scratch_cleaned > 0))
    scratch_ratio = round(scratch_pixels / total_pixels, 6)

    # Connected components for scratch count
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        scratch_cleaned, connectivity=8
    )
    # Filter by minimum length (area proxy)
    valid_scratches = 0
    scratch_areas = []
    for i in range(1, num_labels):  # skip background
        area = int(stats[i, cv2.CC_STAT_AREA])
        w = int(stats[i, cv2.CC_STAT_WIDTH])
        h = int(stats[i, cv2.CC_STAT_HEIGHT])
        max_dim = max(w, h)
        if max_dim >= min_scratch_length:
            valid_scratches += 1
            scratch_areas.append(area)

    # Padded dimensions for U-Net input
    padded_h = _pad_to_multiple(original_h, 16)
    padded_w = _pad_to_multiple(original_w, 16)

    # Dominant scratch direction
    vert_total = float(np.sum(vert_response))
    horiz_total = float(np.sum(horiz_response))
    if vert_total > horiz_total * 1.2:
        dominant_direction = "vertical"
    elif horiz_total > vert_total * 1.2:
        dominant_direction = "horizontal"
    else:
        dominant_direction = "mixed"

    return {
        "schema": "descratch_scratch_detection_v1",
        "source_file": os.path.basename(image_path),
        "image_height": original_h,
        "image_width": original_w,
        "padded_height": padded_h,
        "padded_width": padded_w,
        "padding_multiple": 16,
        "binarize_threshold": binarize_threshold,
        "morph_close_kernel": morph_close_kernel,
        "morph_open_kernel": morph_open_kernel,
        "scratch_pixel_count": scratch_pixels,
        "total_pixels": total_pixels,
        "scratch_ratio": scratch_ratio,
        "num_scratches": valid_scratches,
        "min_scratch_length": min_scratch_length,
        "scratch_areas": scratch_areas[:20],  # top 20
        "dominant_direction": dominant_direction,
        "has_significant_scratches": scratch_ratio > 0.005,
        "recommended_input_size": "full_size",
        "morph_cleanup_sequence": "close_then_open",
    }


def main():
    parser = argparse.ArgumentParser(
        description="Detect scratches in old photos for DeScratch restoration"
    )
    parser.add_argument("--input", required=True, help="Input image file path")
    parser.add_argument("--output", required=True, help="Output JSON report path")
    parser.add_argument(
        "--threshold", type=float, default=0.5,
        help="Binarization threshold (default: 0.5)"
    )
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    result = detect_scratches(args.input, binarize_threshold=args.threshold)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output}")
    print(f"  Scratches: {result['num_scratches']} | Ratio: {result['scratch_ratio']:.4f} | Direction: {result['dominant_direction']}")


if __name__ == "__main__":
    main()
