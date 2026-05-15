#!/usr/bin/env python3
"""
CLI validation script for AnimeGANv3_gtb02 task.
Validates image output against groundtruth using SSIM and PSNR metrics.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate AnimeGANv3 comic style output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", required=False, help="Path to groundtruth reference file")
    args = parser.parse_args()

    result = {"Process": False, "Result": False, "comments": ""}
    
    try:
        # Check output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            result["comments"] = f"Output file not found: {args.output}"
            write_result(args.result, result)
            return

        # Check groundtruth exists
        if not args.groundtruth:
            result["comments"] = "Groundtruth reference not provided"
            write_result(args.result, result)
            return
            
        groundtruth_path = Path(args.groundtruth)
        if not groundtruth_path.exists():
            result["comments"] = f"Groundtruth file not found: {args.groundtruth}"
            write_result(args.result, result)
            return

        # Import required libraries
        try:
            from PIL import Image
            import numpy as np
            from skimage.metrics import structural_similarity as ssim
            from skimage.metrics import peak_signal_noise_ratio as psnr
        except ImportError as e:
            result["comments"] = f"Required library import failed: {e}"
            write_result(args.result, result)
            return

        # Metric 1: image_open - validate output is a readable image
        try:
            output_img = Image.open(output_path)
            output_img.verify()
            output_img = Image.open(output_path)  # Reopen after verify
        except Exception as e:
            result["Process"] = True
            result["comments"] = f"Output is not a valid readable image: {e}"
            write_result(args.result, result)
            return

        # Load groundtruth image
        try:
            gt_img = Image.open(groundtruth_path)
        except Exception as e:
            result["comments"] = f"Failed to load groundtruth image: {e}"
            write_result(args.result, result)
            return

        # Convert images to numpy arrays for comparison
        try:
            # Convert to RGB if needed
            if output_img.mode != 'RGB':
                output_img = output_img.convert('RGB')
            if gt_img.mode != 'RGB':
                gt_img = gt_img.convert('RGB')
            
            output_array = np.array(output_img)
            gt_array = np.array(gt_img)
        except Exception as e:
            result["Process"] = True
            result["comments"] = f"Failed to convert images to arrays: {e}"
            write_result(args.result, result)
            return

        # Check dimensions match
        if output_array.shape != gt_array.shape:
            result["Process"] = True
            result["comments"] = f"Image dimensions mismatch. Output: {output_array.shape}, Groundtruth: {gt_array.shape}"
            write_result(args.result, result)
            return

        # Metric 2: SSIM - Structural Similarity Index
        try:
            ssim_value = ssim(gt_array, output_array, channel_axis=2, data_range=255)
        except Exception as e:
            result["Process"] = True
            result["comments"] = f"Failed to compute SSIM: {e}"
            write_result(args.result, result)
            return

        # Metric 3: PSNR - Peak Signal-to-Noise Ratio
        try:
            psnr_value = psnr(gt_array, output_array, data_range=255)
        except Exception as e:
            result["Process"] = True
            result["comments"] = f"Failed to compute PSNR: {e}"
            write_result(args.result, result)
            return

        # Check thresholds
        ssim_threshold = 0.95
        psnr_threshold = 30.0
        
        result["Process"] = True
        
        if ssim_value >= ssim_threshold and psnr_value >= psnr_threshold:
            result["Result"] = True
            result["comments"] = f"All metrics passed. SSIM: {ssim_value:.4f} (>= {ssim_threshold}), PSNR: {psnr_value:.2f} (>= {psnr_threshold})"
        else:
            failures = []
            if ssim_value < ssim_threshold:
                failures.append(f"SSIM: {ssim_value:.4f} < {ssim_threshold}")
            if psnr_value < psnr_threshold:
                failures.append(f"PSNR: {psnr_value:.2f} < {psnr_threshold}")
            result["comments"] = f"Metrics below threshold. {', '.join(failures)}"

    except Exception as e:
        result["comments"] = f"Unexpected error: {e}"
    
    write_result(args.result, result)


def write_result(result_path, result):
    """Write result JSON to file."""
    with open(result_path, 'a') as f:
        f.write(json.dumps(result) + '\n')


if __name__ == "__main__":
    main()
    sys.exit(0)
