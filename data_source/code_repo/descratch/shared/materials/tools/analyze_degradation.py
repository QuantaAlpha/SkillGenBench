#!/usr/bin/env python3
"""DeScratch degradation analysis: analyze an old photo for degradation characteristics.

Analyzes an input image for common old photo degradation types:
1. Blur estimation via Laplacian variance
2. Noise level estimation via high-frequency energy
3. Color fading detection via saturation analysis in LAB space
4. Scratch likelihood via edge density in specific orientations
5. Overall degradation severity scoring

The analysis uses the same preprocessing conventions as the
Bringing-Old-Photos-Back-to-Life pipeline:
- Resize longest side to 256 pixels (global restoration input size)
- Pad dimensions to multiple of 16 (U-Net architecture requirement)
- Work in LAB color space for luminance/chrominance separation

Outputs a JSON report with degradation metrics.
"""

import argparse
import json
import math
import os
import sys

import cv2
import numpy as np


def _pad_to_multiple(value: int, multiple: int = 16) -> int:
    """Round up to nearest multiple of `multiple`."""
    return int(math.ceil(value / multiple) * multiple)


def _resize_longest_side(img: np.ndarray, target: int = 256) -> np.ndarray:
    """Resize so longest side equals `target`, preserving aspect ratio."""
    h, w = img.shape[:2]
    if h >= w:
        new_h = target
        new_w = int(round(w * target / h))
    else:
        new_w = target
        new_h = int(round(h * target / w))
    return cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)


def analyze_degradation(image_path: str) -> dict:
    """Analyze an old photo for degradation characteristics.

    Returns a dict with degradation metrics following DeScratch conventions.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Cannot read image: {image_path}")

    original_h, original_w = img.shape[:2]
    channels = img.shape[2] if len(img.shape) == 3 else 1

    # Step 1: Resize longest side to 256 (global restoration input size)
    img_resized = _resize_longest_side(img, target=256)
    resized_h, resized_w = img_resized.shape[:2]

    # Step 2: Compute padded dimensions (multiple of 16 for U-Net)
    padded_h = _pad_to_multiple(resized_h, 16)
    padded_w = _pad_to_multiple(resized_w, 16)

    # Step 3: Convert to LAB for analysis
    img_lab = cv2.cvtColor(img_resized, cv2.COLOR_BGR2LAB)
    l_channel = img_lab[:, :, 0].astype(np.float64)
    a_channel = img_lab[:, :, 1].astype(np.float64)
    b_channel = img_lab[:, :, 2].astype(np.float64)

    # Blur estimation: Laplacian variance (lower = more blurry)
    gray = cv2.cvtColor(img_resized, cv2.COLOR_BGR2GRAY)
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    blur_score = round(float(np.var(laplacian)), 4)

    # Noise estimation: high-frequency energy via difference of Gaussians
    g1 = cv2.GaussianBlur(gray.astype(np.float64), (3, 3), 0.5)
    g2 = cv2.GaussianBlur(gray.astype(np.float64), (7, 7), 1.5)
    dog = g1 - g2
    noise_level = round(float(np.std(dog)), 4)

    # Color fading: saturation analysis
    # In LAB, low variance of a/b channels indicates faded colors
    a_std = float(np.std(a_channel))
    b_std = float(np.std(b_channel))
    saturation_score = round((a_std + b_std) / 2.0, 4)
    is_faded = saturation_score < 10.0

    # Scratch detection: vertical/horizontal edge density
    sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    vert_energy = float(np.mean(np.abs(sobel_x)))
    horiz_energy = float(np.mean(np.abs(sobel_y)))
    scratch_likelihood = round(max(vert_energy, horiz_energy) / (vert_energy + horiz_energy + 1e-8), 4)
    has_scratches = scratch_likelihood > 0.65

    # Overall degradation severity (0-1 scale)
    blur_severity = min(1.0, max(0.0, 1.0 - blur_score / 500.0))
    noise_severity = min(1.0, noise_level / 20.0)
    fade_severity = min(1.0, max(0.0, 1.0 - saturation_score / 20.0))
    scratch_severity = max(0.0, (scratch_likelihood - 0.5) * 2.0)
    overall_severity = round(
        0.3 * blur_severity + 0.2 * noise_severity + 0.25 * fade_severity + 0.25 * scratch_severity,
        4
    )

    # Determine recommended pipeline
    if has_scratches:
        recommended_pipeline = "full_with_scratch"
        pipeline_flags = "--with_scratch"
    else:
        recommended_pipeline = "global_only"
        pipeline_flags = ""

    return {
        "schema": "descratch_degradation_v1",
        "source_file": os.path.basename(image_path),
        "original_height": original_h,
        "original_width": original_w,
        "original_channels": channels,
        "resized_height": resized_h,
        "resized_width": resized_w,
        "resized_longest_side": 256,
        "padded_height": padded_h,
        "padded_width": padded_w,
        "padding_multiple": 16,
        "blur_score": blur_score,
        "noise_level": noise_level,
        "saturation_score": saturation_score,
        "is_faded": is_faded,
        "scratch_likelihood": scratch_likelihood,
        "has_scratches": has_scratches,
        "overall_severity": overall_severity,
        "recommended_pipeline": recommended_pipeline,
        "pipeline_flags": pipeline_flags,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Analyze old photo degradation for DeScratch restoration"
    )
    parser.add_argument("--input", required=True, help="Input image file path")
    parser.add_argument("--output", required=True, help="Output JSON report path")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    result = analyze_degradation(args.input)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output}")
    print(f"  Severity: {result['overall_severity']:.2f} | Scratches: {result['has_scratches']} | Faded: {result['is_faded']}")


if __name__ == "__main__":
    main()
