#!/usr/bin/env python3
"""DeOldify grayscale image analysis: analyze an input image and produce a colorization readiness report.

Extracts luminance statistics, estimates image quality, and recommends the
appropriate DeOldify model and render_factor for optimal colorization.

Key implementation detail: render_factor maps to actual processing resolution
via the formula: processing_size = render_factor * 16.
"""

import argparse
import json
import os
import sys

import cv2
import numpy as np


def _compute_luminance_histogram(gray: np.ndarray, bins: int = 16) -> list:
    """Compute a normalized luminance histogram."""
    hist, _ = np.histogram(gray, bins=bins, range=(0, 256))
    hist_normalized = (hist / hist.sum()).tolist()
    return [round(v, 6) for v in hist_normalized]


def _estimate_noise_level(gray: np.ndarray) -> float:
    """Estimate noise level using Laplacian variance."""
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    return round(float(laplacian.var()), 4)


def _suggest_model(height: int, width: int, noise_level: float) -> dict:
    """Suggest the best DeOldify model based on image characteristics.

    Returns dict with model_type, render_factor, and processing_size.
    """
    max_dim = max(height, width)

    # Default render_factors per model type
    # processing_size = render_factor * 16
    model_configs = {
        "Artistic": {
            "backbone": "resnet34",
            "render_factor": 35,
            "description": "Highest quality and vibrance, best for individual photos",
        },
        "Stable": {
            "backbone": "resnet101",
            "render_factor": 35,
            "description": "Best for landscapes and portraits, fewer artifacts",
        },
        "Video": {
            "backbone": "resnet101",
            "render_factor": 21,
            "description": "Optimized for temporal consistency in video frames",
        },
    }

    # Selection logic
    if noise_level > 500:
        # Noisy images benefit from Stable model (more conservative)
        model_type = "Stable"
    elif max_dim > 1024:
        # Large images: Artistic for best quality
        model_type = "Artistic"
    else:
        # Default to Stable for general use
        model_type = "Stable"

    config = model_configs[model_type]
    render_factor = config["render_factor"]

    # Adjust render_factor based on image size
    # Larger images can benefit from higher render_factor
    if max_dim > 2000:
        render_factor = min(45, render_factor + 10)
    elif max_dim < 256:
        render_factor = max(10, render_factor - 10)

    processing_size = render_factor * 16

    return {
        "recommended_model": model_type,
        "backbone": config["backbone"],
        "model_description": config["description"],
        "render_factor": render_factor,
        "processing_size": processing_size,
    }


def analyze_image(image_path: str) -> dict:
    """Analyze a grayscale/old image for colorization readiness."""
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Cannot read image: {image_path}")

    height, width, channels = img.shape

    # Convert to grayscale for analysis
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Check if image is already grayscale (all channels similar)
    b, g, r = cv2.split(img)
    channel_diff = float(np.mean(np.abs(b.astype(float) - g.astype(float))) +
                         np.mean(np.abs(g.astype(float) - r.astype(float))))
    is_grayscale = channel_diff < 5.0

    # Convert to LAB color space (this is what DeOldify uses internally)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l_channel, a_channel, b_channel = cv2.split(lab)

    # Luminance statistics (from L channel)
    luminance_mean = round(float(np.mean(l_channel)), 4)
    luminance_std = round(float(np.std(l_channel)), 4)
    luminance_min = int(np.min(l_channel))
    luminance_max = int(np.max(l_channel))

    # Luminance histogram (16 bins)
    luminance_histogram = _compute_luminance_histogram(gray)

    # Noise estimation
    noise_level = _estimate_noise_level(gray)

    # Contrast ratio
    contrast_ratio = round(float(luminance_max) / max(float(luminance_min), 1.0), 4)

    # Model recommendation
    suggestion = _suggest_model(height, width, noise_level)

    return {
        "schema": "deoldify_analysis_v1",
        "source_file": os.path.basename(image_path),
        "image_height": height,
        "image_width": width,
        "image_channels": channels,
        "is_grayscale": is_grayscale,
        "color_space_used": "LAB",
        "luminance_mean": luminance_mean,
        "luminance_std": luminance_std,
        "luminance_min": luminance_min,
        "luminance_max": luminance_max,
        "luminance_histogram_16bin": luminance_histogram,
        "noise_level": noise_level,
        "contrast_ratio": contrast_ratio,
        "recommended_model": suggestion["recommended_model"],
        "model_backbone": suggestion["backbone"],
        "render_factor": suggestion["render_factor"],
        "processing_size": suggestion["processing_size"],
        "render_factor_formula": "processing_size = render_factor * 16",
    }


def main():
    parser = argparse.ArgumentParser(
        description="Analyze grayscale image for DeOldify colorization"
    )
    parser.add_argument("--input", required=True, help="Input image file path")
    parser.add_argument("--output", required=True, help="Output JSON report path")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    result = analyze_image(args.input)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output} (model={result['recommended_model']}, "
          f"render_factor={result['render_factor']})")


if __name__ == "__main__":
    main()
