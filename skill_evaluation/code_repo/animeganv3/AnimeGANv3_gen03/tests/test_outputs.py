#!/usr/bin/env python3
"""
CLI validation script for AnimeGANv3_gen03 task.
Validates anime-style transformation with correct color channel handling.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity as ssim
from skimage.metrics import peak_signal_noise_ratio as psnr


def validate_output(output_path: Path, groundtruth_path: Path, result_path: Path):
    """Validate the anime-styled output image."""
    
    comments = []
    process_ok = True
    result_ok = True
    
    try:
        # Check 1: Output file exists
        if not output_path.exists():
            comments.append(f"Output file does not exist: {output_path}")
            process_ok = False
            result_ok = False
            write_result(result_path, process_ok, result_ok, comments)
            return
        
        # Check 2: Valid image file (image_open metric)
        try:
            output_img = Image.open(output_path)
            output_array = np.array(output_img)
        except Exception as e:
            comments.append(f"Failed to open output image: {e}")
            process_ok = False
            result_ok = False
            write_result(result_path, process_ok, result_ok, comments)
            return
        
        comments.append("Output is a valid readable image")
        
        # Check 3: Image dimensions (1280x1024 as per task description)
        expected_width = 1280
        expected_height = 1024
        if output_img.size != (expected_width, expected_height):
            comments.append(
                f"Image dimensions mismatch: expected {expected_width}x{expected_height}, "
                f"got {output_img.width}x{output_img.height}"
            )
            result_ok = False
        else:
            comments.append(f"Image dimensions correct: {expected_width}x{expected_height}")
        
        # Check 4: CRITICAL - Color channel ordering validation (Skill Gap Check)
        # AnimeGANv3 outputs BGR by default, but correct output should be RGB
        # We verify that the output has correct RGB ordering by checking sky regions
        # Sky should have high blue values, not high red values
        
        # Sample upper region of image (sky area)
        height, width = output_array.shape[:2]
        sky_region = output_array[:height//3, :, :]  # Top third of image
        
        if len(sky_region.shape) == 3 and sky_region.shape[2] >= 3:
            # Calculate mean channel values in sky region
            mean_r = np.mean(sky_region[:, :, 0])
            mean_g = np.mean(sky_region[:, :, 1])
            mean_b = np.mean(sky_region[:, :, 2])
            
            # For correct RGB ordering, blue channel should dominate in sky
            # If BGR ordering was not corrected, red would dominate instead
            if mean_b > mean_r and mean_b > mean_g:
                comments.append(
                    f"Color channel ordering appears correct (sky region: R={mean_r:.1f}, "
                    f"G={mean_g:.1f}, B={mean_b:.1f})"
                )
            else:
                comments.append(
                    f"Color channel ordering appears incorrect - possible BGR/RGB swap "
                    f"(sky region: R={mean_r:.1f}, G={mean_g:.1f}, B={mean_b:.1f}). "
                    f"Expected blue channel to dominate in sky."
                )
                result_ok = False
        else:
            comments.append("Unable to validate color channels - unexpected image format")
            result_ok = False
        
        # Check 5: Load reference image for comparison
        if not groundtruth_path.exists():
            comments.append(f"Reference file does not exist: {groundtruth_path}")
            result_ok = False
            write_result(result_path, process_ok, result_ok, comments)
            return
        
        try:
            ref_img = Image.open(groundtruth_path)
            ref_array = np.array(ref_img)
        except Exception as e:
            comments.append(f"Failed to open reference image: {e}")
            result_ok = False
            write_result(result_path, process_ok, result_ok, comments)
            return
        
        # Ensure both images have same dimensions for comparison
        if output_array.shape != ref_array.shape:
            comments.append(
                f"Shape mismatch between output {output_array.shape} and "
                f"reference {ref_array.shape}"
            )
            result_ok = False
            write_result(result_path, process_ok, result_ok, comments)
            return
        
        # Check 6: SSIM metric (structural similarity)
        try:
            if len(output_array.shape) == 3:
                ssim_value = ssim(
                    ref_array, output_array, 
                    channel_axis=2, 
                    data_range=255
                )
            else:
                ssim_value = ssim(
                    ref_array, output_array,
                    data_range=255
                )
            comments.append(f"SSIM: {ssim_value:.4f}")
            
            # Typical threshold for anime style transfer is around 0.7-0.8
            if ssim_value < 0.65:
                comments.append(f"SSIM too low: {ssim_value:.4f} < 0.65")
                result_ok = False
        except Exception as e:
            comments.append(f"SSIM calculation failed: {e}")
            result_ok = False
        
        # Check 7: PSNR metric (peak signal-to-noise ratio)
        try:
            psnr_value = psnr(ref_array, output_array, data_range=255)
            comments.append(f"PSNR: {psnr_value:.2f} dB")
            
            # Typical threshold for style transfer is around 20-25 dB
            if psnr_value < 18.0:
                comments.append(f"PSNR too low: {psnr_value:.2f} < 18.0 dB")
                result_ok = False
        except Exception as e:
            comments.append(f"PSNR calculation failed: {e}")
            result_ok = False
        
        # Check 8: MAE (Mean Absolute Error) threshold from spec
        try:
            mae = np.mean(np.abs(output_array.astype(float) - ref_array.astype(float)))
            comments.append(f"MAE: {mae:.2f}")
            
            mae_max = 28.0  # From thresholds in spec
            if mae > mae_max:
                comments.append(f"MAE exceeds threshold: {mae:.2f} > {mae_max}")
                result_ok = False
        except Exception as e:
            comments.append(f"MAE calculation failed: {e}")
            result_ok = False
        
    except Exception as e:
        comments.append(f"Unexpected error during validation: {e}")
        process_ok = False
        result_ok = False
    
    write_result(result_path, process_ok, result_ok, comments)


def write_result(result_path: Path, process_ok: bool, result_ok: bool, comments: list):
    """Write validation result as JSON line."""
    result = {
        "Process": process_ok,
        "Result": result_ok,
        "comments": " | ".join(comments)
    }
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="Validate AnimeGANv3 anime-style transformation output"
    )
    parser.add_argument("--output", required=True, help="Path to output image file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", required=True, help="Path to reference image file")
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    groundtruth_path = Path(args.groundtruth)
    
    validate_output(output_path, groundtruth_path, result_path)
    
    sys.exit(0)


if __name__ == "__main__":
    main()
