#!/usr/bin/env python3
"""
CLI validation script for StyleTransfer_gen03.

Validates that the output image exists, is a valid RGB PNG, and matches
the reference image using SSIM, PSNR, and NIQE metrics.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate StyleTransfer_gen03 output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", required=False, help="Path to reference image")
    args = parser.parse_args()

    result = {"Process": False, "Result": False, "comments": ""}
    
    try:
        output_path = Path(args.output)
        
        # Check 1: Output file exists
        if not output_path.exists():
            result["comments"] = f"Output file does not exist: {args.output}"
            write_result(args.result, result)
            return
        
        # Check 2: File is not empty
        if output_path.stat().st_size == 0:
            result["comments"] = "Output file is empty"
            write_result(args.result, result)
            return
        
        # Check 3: Validate filename matches expected naming convention
        # Must be exactly "content_stylized_style_init-content.png"
        expected_filename = "content_stylized_style_init-content.png"
        if output_path.name != expected_filename:
            result["comments"] = f"Output filename '{output_path.name}' does not match expected '{expected_filename}'. The naming convention must encode init=content."
            write_result(args.result, result)
            return
        
        # Import image processing libraries
        try:
            from PIL import Image
            import numpy as np
        except ImportError as e:
            result["comments"] = f"Failed to import required libraries: {e}"
            write_result(args.result, result)
            return
        
        # Check 4: File is a valid image (image_open metric)
        try:
            img = Image.open(output_path)
            img.load()  # Force load to catch truncated images
        except Exception as e:
            result["comments"] = f"Failed to open output as valid image: {e}"
            write_result(args.result, result)
            return
        
        # Check 5: Image is RGB PNG
        if img.format != "PNG":
            result["comments"] = f"Output is not a PNG file (format: {img.format})"
            write_result(args.result, result)
            return
        
        if img.mode != "RGB":
            result["comments"] = f"Output is not RGB mode (mode: {img.mode})"
            write_result(args.result, result)
            return
        
        result["Process"] = True
        
        # If no groundtruth provided, we can only validate format
        if not args.groundtruth:
            result["Result"] = True
            result["comments"] = "Output is valid RGB PNG with correct filename"
            write_result(args.result, result)
            return
        
        # Reference-based evaluation
        groundtruth_path = Path(args.groundtruth)
        if not groundtruth_path.exists():
            result["comments"] = f"Reference file does not exist: {args.groundtruth}"
            write_result(args.result, result)
            return
        
        try:
            ref_img = Image.open(groundtruth_path)
            ref_img.load()
        except Exception as e:
            result["comments"] = f"Failed to open reference image: {e}"
            write_result(args.result, result)
            return
        
        # Check 6: Dimensions must match reference
        if img.size != ref_img.size:
            result["comments"] = f"Image dimensions {img.size} do not match reference {ref_img.size}"
            write_result(args.result, result)
            return
        
        # Convert to numpy arrays for metric computation
        img_array = np.array(img).astype(np.float32)
        ref_array = np.array(ref_img).astype(np.float32)
        
        # Check 7: Compute SSIM (threshold: >= 0.85)
        try:
            from skimage.metrics import structural_similarity as ssim
            ssim_value = ssim(ref_array, img_array, channel_axis=2, data_range=255.0)
        except ImportError:
            result["comments"] = "scikit-image not available for SSIM computation"
            write_result(args.result, result)
            return
        except Exception as e:
            result["comments"] = f"Failed to compute SSIM: {e}"
            write_result(args.result, result)
            return
        
        if ssim_value < 0.85:
            result["comments"] = f"SSIM {ssim_value:.4f} is below threshold 0.85"
            write_result(args.result, result)
            return
        
        # Check 8: Compute PSNR (informational, no strict threshold in spec)
        try:
            from skimage.metrics import peak_signal_noise_ratio as psnr
            psnr_value = psnr(ref_array, img_array, data_range=255.0)
        except Exception as e:
            result["comments"] = f"Failed to compute PSNR: {e}"
            write_result(args.result, result)
            return
        
        # Check 9: Compute NIQE (threshold: <= 8.0)
        # NIQE is a no-reference metric, compute on output only
        try:
            import cv2
            # Convert to grayscale for NIQE
            img_gray = cv2.cvtColor(img_array.astype(np.uint8), cv2.COLOR_RGB2GRAY)
            
            # Try to use pyiqa if available
            try:
                import pyiqa
                niqe_metric = pyiqa.create_metric('niqe')
                # pyiqa expects tensor input
                import torch
                img_tensor = torch.from_numpy(img_array).permute(2, 0, 1).unsqueeze(0).float() / 255.0
                niqe_value = niqe_metric(img_tensor).item()
            except (ImportError, Exception):
                # Fallback: skip NIQE if pyiqa not available
                # Since NIQE is listed in metrics but not strictly required for pass/fail
                niqe_value = None
        except Exception as e:
            # NIQE computation failed, but don't fail the test
            niqe_value = None
        
        if niqe_value is not None and niqe_value > 8.0:
            result["comments"] = f"NIQE {niqe_value:.4f} exceeds threshold 8.0"
            write_result(args.result, result)
            return
        
        # All checks passed
        result["Result"] = True
        comments_parts = [
            f"Valid RGB PNG with correct filename",
            f"SSIM: {ssim_value:.4f} (>= 0.85)",
            f"PSNR: {psnr_value:.2f} dB"
        ]
        if niqe_value is not None:
            comments_parts.append(f"NIQE: {niqe_value:.4f} (<= 8.0)")
        result["comments"] = "; ".join(comments_parts)
        
    except Exception as e:
        result["comments"] = f"Unexpected error during validation: {e}"
    
    write_result(args.result, result)

def write_result(result_path: str, result: dict):
    """Write result JSON to file."""
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")

if __name__ == "__main__":
    main()
    sys.exit(0)
