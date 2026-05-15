#!/usr/bin/env python3
"""
CLI validation script for AnimeGANv3_gtb01 task.
Validates anime_hayao.png against groundtruth using image metrics.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate AnimeGANv3 output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to groundtruth reference file")
    args = parser.parse_args()

    output_path = Path(args.output)
    result_path = Path(args.result)
    groundtruth_path = Path(args.groundtruth) if args.groundtruth else None

    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }

    try:
        # Check if output file exists
        if not output_path.exists():
            result["comments"] = f"Output file not found: {output_path}"
            write_result(result_path, result)
            return

        # Import required libraries
        try:
            from PIL import Image
            import numpy as np
            from skimage.metrics import structural_similarity as ssim
            from skimage.metrics import peak_signal_noise_ratio as psnr
        except ImportError as e:
            result["comments"] = f"Failed to import required libraries: {e}"
            write_result(result_path, result)
            return

        # Metric 1: image_open - validate output is a readable image
        try:
            output_img = Image.open(output_path)
            output_img.load()  # Force load to ensure it's valid
        except Exception as e:
            result["comments"] = f"Failed to open output image: {e}"
            write_result(result_path, result)
            return

        result["Process"] = True

        # Check if groundtruth is provided
        if not groundtruth_path or not groundtruth_path.exists():
            result["comments"] = "Groundtruth file not provided or not found"
            write_result(result_path, result)
            return

        # Load groundtruth image
        try:
            gt_img = Image.open(groundtruth_path)
            gt_img.load()
        except Exception as e:
            result["comments"] = f"Failed to open groundtruth image: {e}"
            write_result(result_path, result)
            return

        # Metric 2: image_dimensions - check dimensions match
        if output_img.size != gt_img.size:
            result["comments"] = f"Image dimensions mismatch. Output: {output_img.size}, Groundtruth: {gt_img.size}"
            write_result(result_path, result)
            return

        if output_img.mode != gt_img.mode:
            result["comments"] = f"Image mode mismatch. Output: {output_img.mode}, Groundtruth: {gt_img.mode}"
            write_result(result_path, result)
            return

        # Convert images to numpy arrays for metric computation
        output_array = np.array(output_img)
        gt_array = np.array(gt_img)

        # Ensure arrays have the same shape
        if output_array.shape != gt_array.shape:
            result["comments"] = f"Image array shape mismatch. Output: {output_array.shape}, Groundtruth: {gt_array.shape}"
            write_result(result_path, result)
            return

        # Metric 3: SSIM - structural similarity
        # For multichannel images, compute SSIM with channel_axis parameter
        if len(output_array.shape) == 3:
            ssim_value = ssim(gt_array, output_array, channel_axis=2, data_range=255)
        else:
            ssim_value = ssim(gt_array, output_array, data_range=255)

        ssim_threshold = 0.95
        if ssim_value < ssim_threshold:
            result["comments"] = f"SSIM {ssim_value:.4f} below threshold {ssim_threshold}"
            write_result(result_path, result)
            return

        # Metric 4: PSNR - peak signal-to-noise ratio
        psnr_value = psnr(gt_array, output_array, data_range=255)
        psnr_threshold = 30.0
        if psnr_value < psnr_threshold:
            result["comments"] = f"PSNR {psnr_value:.4f} below threshold {psnr_threshold}"
            write_result(result_path, result)
            return

        # All checks passed
        result["Result"] = True
        result["comments"] = f"All checks passed. SSIM: {ssim_value:.4f}, PSNR: {psnr_value:.4f}"

    except Exception as e:
        result["comments"] = f"Unexpected error during validation: {e}"

    write_result(result_path, result)


def write_result(result_path: Path, result: dict):
    """Write result JSON to file."""
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")


if __name__ == "__main__":
    main()
    sys.exit(0)
