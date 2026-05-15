#!/usr/bin/env python3
"""
CLI validation script for Pillow_gen04: Image downscaling task
Validates output image dimensions, format, and pixel-level similarity to reference.
"""

import argparse
import json
import sys
from pathlib import Path

try:
    from PIL import Image
    import numpy as np
    from skimage.metrics import structural_similarity as ssim
    from skimage.metrics import peak_signal_noise_ratio as psnr
except ImportError as e:
    print(json.dumps({
        "Process": False,
        "Result": False,
        "comments": f"Missing required dependency: {e}"
    }))
    sys.exit(0)


def calculate_ssim(img1_array, img2_array):
    """Calculate SSIM between two images."""
    # Convert to float for calculation
    img1_float = img1_array.astype(np.float64)
    img2_float = img2_array.astype(np.float64)
    
    # Calculate SSIM for each channel and average
    if len(img1_float.shape) == 3:
        ssim_values = []
        for i in range(img1_float.shape[2]):
            s = ssim(img1_float[:, :, i], img2_float[:, :, i], data_range=255.0)
            ssim_values.append(s)
        return np.mean(ssim_values)
    else:
        return ssim(img1_float, img2_float, data_range=255.0)


def calculate_psnr(img1_array, img2_array):
    """Calculate PSNR between two images."""
    return psnr(img1_array, img2_array, data_range=255)


def validate_output(output_path, groundtruth_path):
    """
    Validate the output image against specifications and reference.
    
    Returns:
        tuple: (process_success: bool, result_success: bool, comments: str)
    """
    # Check if output file exists
    if not output_path.exists():
        return False, False, f"Output file not found: {output_path}"
    
    # Check if groundtruth exists
    if not groundtruth_path.exists():
        return False, False, f"Groundtruth file not found: {groundtruth_path}"
    
    try:
        # Load output image
        output_img = Image.open(output_path)
    except Exception as e:
        return False, False, f"Failed to open output image: {e}"
    
    try:
        # Load reference image
        ref_img = Image.open(groundtruth_path)
    except Exception as e:
        return False, False, f"Failed to open reference image: {e}"
    
    # Validate image format
    if output_img.format != 'PNG':
        return True, False, f"Output format is {output_img.format}, expected PNG"
    
    # Validate dimensions
    expected_width = 512
    expected_height = 512
    if output_img.size != (expected_width, expected_height):
        return True, False, f"Output dimensions {output_img.size}, expected ({expected_width}, {expected_height})"
    
    # Validate color mode
    expected_mode = 'RGB'
    if output_img.mode != expected_mode:
        return True, False, f"Output mode is {output_img.mode}, expected {expected_mode}"
    
    # Validate reference dimensions match
    if ref_img.size != (expected_width, expected_height):
        return True, False, f"Reference dimensions {ref_img.size} don't match expected ({expected_width}, {expected_height})"
    
    # Ensure reference is in RGB mode
    if ref_img.mode != expected_mode:
        ref_img = ref_img.convert(expected_mode)
    
    # Convert images to numpy arrays for comparison
    output_array = np.array(output_img)
    ref_array = np.array(ref_img)
    
    # Check for non-uniform pixel data (not blank or corrupted)
    if np.std(output_array) < 1.0:
        return True, False, "Output image appears to be blank or uniform (std < 1.0)"
    
    # Calculate SSIM
    try:
        ssim_value = calculate_ssim(output_array, ref_array)
    except Exception as e:
        return True, False, f"Failed to calculate SSIM: {e}"
    
    # Calculate PSNR
    try:
        psnr_value = calculate_psnr(output_array, ref_array)
    except Exception as e:
        return True, False, f"Failed to calculate PSNR: {e}"
    
    # Validate against thresholds
    ssim_min = 0.98
    psnr_min = 35.0
    
    if ssim_value < ssim_min:
        return True, False, f"SSIM {ssim_value:.4f} below threshold {ssim_min} - likely incorrect resampling filter (use BICUBIC/thumbnail method)"
    
    if psnr_value < psnr_min:
        return True, False, f"PSNR {psnr_value:.2f} dB below threshold {psnr_min} dB - pixel values differ significantly from reference"
    
    # Additional check: Verify pixel-level similarity at sample coordinates
    # This catches cases where wrong resampling filter is used
    sample_coords = [(100, 100), (256, 256), (400, 400), (50, 450)]
    max_channel_diff = 2  # Allow ±2 per channel as per spec
    
    for x, y in sample_coords:
        if x < output_array.shape[1] and y < output_array.shape[0]:
            output_pixel = output_array[y, x]
            ref_pixel = ref_array[y, x]
            diff = np.abs(output_pixel.astype(int) - ref_pixel.astype(int))
            if np.any(diff > max_channel_diff):
                return True, False, f"Pixel at ({x},{y}) differs by {diff.tolist()} (max allowed: {max_channel_diff}) - incorrect resampling method"
    
    # All checks passed
    return True, True, f"Output valid: dimensions={output_img.size}, mode={output_img.mode}, SSIM={ssim_value:.4f}, PSNR={psnr_value:.2f}dB"


def main():
    parser = argparse.ArgumentParser(description='Validate Pillow downscaling output')
    parser.add_argument('--output', required=True, help='Path to output file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    parser.add_argument('--groundtruth', required=True, help='Path to groundtruth reference file')
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    groundtruth_path = Path(args.groundtruth)
    
    # Validate output
    process_success, result_success, comments = validate_output(output_path, groundtruth_path)
    
    # Write result
    result_data = {
        "Process": process_success,
        "Result": result_success,
        "comments": comments
    }
    
    with open(result_path, 'a') as f:
        f.write(json.dumps(result_data) + '\n')
    
    sys.exit(0)


if __name__ == '__main__':
    main()
