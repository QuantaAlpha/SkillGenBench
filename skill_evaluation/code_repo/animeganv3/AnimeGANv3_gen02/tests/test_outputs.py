#!/usr/bin/env python3
"""
CLI validation script for AnimeGANv3_gen02 task.
Validates anime-style image transformation with correct color channel ordering.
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
    """
    Validate the anime-style transformed image.
    
    Critical checks:
    1. File exists and is valid PNG
    2. Dimensions match expected (1587x1004)
    3. Three color channels, no alpha
    4. Color channel ordering is correct (RGB not BGR)
    5. SSIM and PSNR against reference
    """
    comments = []
    process_ok = True
    result_ok = True
    
    # Check 1: Output file exists
    if not output_path.exists():
        comments.append(f"Output file does not exist: {output_path}")
        result = {
            "Process": False,
            "Result": False,
            "comments": "; ".join(comments)
        }
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
        return
    
    # Check 2: Valid image file
    try:
        output_img = Image.open(output_path)
    except Exception as e:
        comments.append(f"Failed to open output image: {e}")
        result = {
            "Process": False,
            "Result": False,
            "comments": "; ".join(comments)
        }
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
        return
    
    # Check 3: Image format is PNG
    if output_img.format != 'PNG':
        comments.append(f"Output format is {output_img.format}, expected PNG")
        result_ok = False
    
    # Check 4: Dimensions are exactly 1587x1004
    expected_width, expected_height = 1587, 1004
    if output_img.size != (expected_width, expected_height):
        comments.append(f"Dimensions are {output_img.size}, expected ({expected_width}, {expected_height})")
        result_ok = False
    
    # Check 5: Three color channels, no alpha
    output_array = np.array(output_img)
    if len(output_array.shape) != 3:
        comments.append(f"Image has {len(output_array.shape)} dimensions, expected 3")
        result_ok = False
    elif output_array.shape[2] != 3:
        comments.append(f"Image has {output_array.shape[2]} channels, expected 3 (RGB, no alpha)")
        result_ok = False
    
    # Check 6: CRITICAL - Color channel ordering validation
    # This catches the BGR vs RGB pitfall
    if len(output_array.shape) == 3 and output_array.shape[2] == 3:
        # Sample sky region (upper portion of image)
        sky_region = output_array[0:int(expected_height * 0.3), :, :]
        sky_mean_r = np.mean(sky_region[:, :, 0])
        sky_mean_g = np.mean(sky_region[:, :, 1])
        sky_mean_b = np.mean(sky_region[:, :, 2])
        
        # Sky should have blue dominance (blue > red and blue > green)
        if not (sky_mean_b > sky_mean_r and sky_mean_b > sky_mean_g):
            comments.append(
                f"Sky region color check failed: R={sky_mean_r:.1f}, G={sky_mean_g:.1f}, B={sky_mean_b:.1f}. "
                f"Blue channel should dominate in sky, suggesting BGR/RGB channel swap issue"
            )
            result_ok = False
        
        # Sample vegetation region (lower-middle portion)
        veg_region = output_array[int(expected_height * 0.4):int(expected_height * 0.8), :, :]
        veg_mean_r = np.mean(veg_region[:, :, 0])
        veg_mean_g = np.mean(veg_region[:, :, 1])
        veg_mean_b = np.mean(veg_region[:, :, 2])
        
        # Vegetation should have green dominance (green > red and green > blue)
        if not (veg_mean_g > veg_mean_r and veg_mean_g > veg_mean_b):
            comments.append(
                f"Vegetation region color check failed: R={veg_mean_r:.1f}, G={veg_mean_g:.1f}, B={veg_mean_b:.1f}. "
                f"Green channel should dominate in vegetation, suggesting BGR/RGB channel swap issue"
            )
            result_ok = False
    
    # Check 7: Load reference image
    try:
        ref_img = Image.open(groundtruth_path)
        ref_array = np.array(ref_img)
    except Exception as e:
        comments.append(f"Failed to load reference image: {e}")
        result = {
            "Process": True,
            "Result": False,
            "comments": "; ".join(comments)
        }
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
        return
    
    # Ensure both images are same size for comparison
    if output_array.shape != ref_array.shape:
        comments.append(
            f"Output shape {output_array.shape} does not match reference shape {ref_array.shape}"
        )
        result_ok = False
    else:
        # Check 8: SSIM metric
        try:
            ssim_value = ssim(
                ref_array,
                output_array,
                channel_axis=2,
                data_range=255
            )
            comments.append(f"SSIM: {ssim_value:.4f}")
            
            # SSIM threshold (typical for style transfer: 0.5-0.8)
            if ssim_value < 0.5:
                comments.append(f"SSIM {ssim_value:.4f} is below acceptable threshold 0.5")
                result_ok = False
        except Exception as e:
            comments.append(f"SSIM calculation failed: {e}")
            result_ok = False
        
        # Check 9: PSNR metric
        try:
            psnr_value = psnr(ref_array, output_array, data_range=255)
            comments.append(f"PSNR: {psnr_value:.2f} dB")
            
            # PSNR threshold (typical for style transfer: 20-30 dB)
            if psnr_value < 18.0:
                comments.append(f"PSNR {psnr_value:.2f} dB is below acceptable threshold 18.0 dB")
                result_ok = False
        except Exception as e:
            comments.append(f"PSNR calculation failed: {e}")
            result_ok = False
        
        # Check 10: MAE (Mean Absolute Error) threshold from spec
        try:
            mae = np.mean(np.abs(ref_array.astype(float) - output_array.astype(float)))
            comments.append(f"MAE: {mae:.2f}")
            
            mae_max = 28.0
            if mae > mae_max:
                comments.append(f"MAE {mae:.2f} exceeds maximum threshold {mae_max}")
                result_ok = False
        except Exception as e:
            comments.append(f"MAE calculation failed: {e}")
            result_ok = False
    
    # Final result
    if not comments:
        comments.append("All validation checks passed")
    
    result = {
        "Process": process_ok,
        "Result": result_ok,
        "comments": "; ".join(comments)
    }
    
    with open(result_path, 'a') as f:
        f.write(json.dumps(result) + '\n')


def main():
    parser = argparse.ArgumentParser(
        description="Validate AnimeGANv3 style transfer output"
    )
    parser.add_argument('--output', required=True, help='Path to output image file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    parser.add_argument('--groundtruth', required=True, help='Path to reference image file')
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    groundtruth_path = Path(args.groundtruth)
    
    validate_output(output_path, groundtruth_path, result_path)
    
    sys.exit(0)


if __name__ == '__main__':
    main()
