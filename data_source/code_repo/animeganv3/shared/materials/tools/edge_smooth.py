#!/usr/bin/env python3
"""AnimeGANv3 edge smoothing: smooth edges in anime-style images for training data.

Implements the edge_smooth preprocessing used by AnimeGANv3's training pipeline:
1. Convert to grayscale
2. Apply Gaussian blur (kernel_size=5)
3. Canny edge detection (threshold1=100, threshold2=150)
4. Dilate edges (kernel_size=3, iterations=1)
5. Apply bilateral filter to smooth non-edge regions
6. Composite: keep original pixels at edges, smoothed elsewhere

Outputs the edge-smoothed image and a JSON metadata report.
"""

import argparse
import json
import os
import sys

import cv2
import numpy as np


def edge_smooth(
    image_path: str,
    gaussian_kernel: int = 5,
    canny_low: int = 100,
    canny_high: int = 150,
    dilate_kernel: int = 3,
    dilate_iterations: int = 1,
    bilateral_d: int = 9,
    bilateral_sigma_color: float = 75.0,
    bilateral_sigma_space: float = 75.0,
    img_size: int = 256,
) -> tuple:
    """Apply edge smoothing to an image.

    Returns (smoothed_image, metadata_dict).
    """
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Cannot read image: {image_path}")

    original_h, original_w = img.shape[:2]

    # Resize to target size (square)
    img_resized = cv2.resize(img, (img_size, img_size), interpolation=cv2.INTER_AREA)

    # Step 1: Convert to grayscale
    gray = cv2.cvtColor(img_resized, cv2.COLOR_BGR2GRAY)

    # Step 2: Gaussian blur
    blurred = cv2.GaussianBlur(gray, (gaussian_kernel, gaussian_kernel), 0)

    # Step 3: Canny edge detection
    edges = cv2.Canny(blurred, canny_low, canny_high)

    # Step 4: Dilate edges
    dilate_kern = np.ones((dilate_kernel, dilate_kernel), np.uint8)
    edges_dilated = cv2.dilate(edges, dilate_kern, iterations=dilate_iterations)

    # Step 5: Bilateral filter on color image
    smoothed = cv2.bilateralFilter(
        img_resized, bilateral_d, bilateral_sigma_color, bilateral_sigma_space
    )

    # Step 6: Composite — edges from original, rest from smoothed
    edge_mask = edges_dilated[:, :, np.newaxis] / 255.0
    result = (img_resized * edge_mask + smoothed * (1 - edge_mask)).astype(np.uint8)

    edge_pixel_count = int(np.sum(edges_dilated > 0))
    total_pixels = img_size * img_size
    edge_ratio = round(edge_pixel_count / total_pixels, 6)

    metadata = {
        "schema": "animeganv3_edge_smooth_v1",
        "source_file": os.path.basename(image_path),
        "original_height": original_h,
        "original_width": original_w,
        "output_size": img_size,
        "gaussian_kernel": gaussian_kernel,
        "canny_threshold_low": canny_low,
        "canny_threshold_high": canny_high,
        "dilate_kernel": dilate_kernel,
        "dilate_iterations": dilate_iterations,
        "bilateral_d": bilateral_d,
        "bilateral_sigma_color": bilateral_sigma_color,
        "bilateral_sigma_space": bilateral_sigma_space,
        "edge_pixel_count": edge_pixel_count,
        "total_pixels": total_pixels,
        "edge_ratio": edge_ratio,
    }

    return result, metadata


def main():
    parser = argparse.ArgumentParser(
        description="Edge smoothing for AnimeGANv3 training data"
    )
    parser.add_argument("--input", required=True, help="Input image file path")
    parser.add_argument("--output", required=True, help="Output smoothed image path")
    parser.add_argument(
        "--report", default=None,
        help="Output JSON report path (default: <output>_report.json)"
    )
    parser.add_argument("--img_size", type=int, default=256, help="Target size (default: 256)")
    parser.add_argument("--canny_low", type=int, default=100, help="Canny low threshold (default: 100)")
    parser.add_argument("--canny_high", type=int, default=150, help="Canny high threshold (default: 150)")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    result_img, metadata = edge_smooth(
        args.input,
        canny_low=args.canny_low,
        canny_high=args.canny_high,
        img_size=args.img_size,
    )

    cv2.imwrite(args.output, result_img)

    report_path = args.report or (os.path.splitext(args.output)[0] + "_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    print(f"Saved: {args.output} (edge_ratio={metadata['edge_ratio']:.4f})")
    print(f"Report: {report_path}")


if __name__ == "__main__":
    main()
