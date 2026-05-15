#!/usr/bin/env python3
"""
CLI validation script for TransparentBackground_gen04 task.
Validates landscape_transparent.png output against reference with alpha channel.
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
        "comments": f"Missing required package: {e}"
    }))
    sys.exit(0)


def calculate_ssim(img1, img2):
    """Calculate SSIM between two images with alpha channel."""
    # Convert to numpy arrays
    arr1 = np.array(img1)
    arr2 = np.array(img2)
    
    # Calculate SSIM for each channel separately, then average
    # This handles RGBA properly
    if arr1.shape != arr2.shape:
        return 0.0
    
    # Use multichannel SSIM
    return ssim(arr1, arr2, channel_axis=2, data_range=255)


def calculate_psnr(img1, img2):
    """Calculate PSNR between two images with alpha channel."""
    arr1 = np.array(img1)
    arr2 = np.array(img2)
    
    if arr1.shape != arr2.shape:
        return 0.0
    
    return psnr(arr1, arr2, data_range=255)


def main():
    parser = argparse.ArgumentParser(description="Validate TransparentBackground output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to reference image")
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    comments = []
    process_ok = True
    result_ok = True
    
    # Check 1: Output file exists
    if not output_path.exists():
        process_ok = False
        result_ok = False
        comments.append(f"Output file not found: {output_path}")
        with open(result_path, "a") as f:
            json.dump({"Process": process_ok, "Result": result_ok, "comments": "; ".join(comments)}, f)
            f.write("\n")
        sys.exit(0)
    
    # Check 2: Output is a valid image
    try:
        output_img = Image.open(output_path)
    except Exception as e:
        process_ok = False
        result_ok = False
        comments.append(f"Failed to open output image: {e}")
        with open(result_path, "a") as f:
            json.dump({"Process": process_ok, "Result": result_ok, "comments": "; ".join(comments)}, f)
            f.write("\n")
        sys.exit(0)
    
    # Check 3: Image dimensions must be exactly 2048×1365
    expected_width = 2048
    expected_height = 1365
    actual_width, actual_height = output_img.size
    
    if actual_width != expected_width or actual_height != expected_height:
        result_ok = False
        comments.append(f"Incorrect dimensions: expected {expected_width}×{expected_height}, got {actual_width}×{actual_height}")
    
    # Check 4: Aspect ratio validation (critical skill gap check)
    # Original aspect ratio is approximately 1.5005 (2048/1365)
    expected_aspect_ratio = expected_width / expected_height
    actual_aspect_ratio = actual_width / actual_height if actual_height > 0 else 0
    aspect_ratio_tolerance = 0.01
    
    if abs(actual_aspect_ratio - expected_aspect_ratio) > aspect_ratio_tolerance:
        result_ok = False
        comments.append(f"Aspect ratio not preserved: expected ~{expected_aspect_ratio:.4f}, got {actual_aspect_ratio:.4f}")
    
    # Check 5: Image mode must be RGBA (4 channels)
    expected_mode = "RGBA"
    actual_mode = output_img.mode
    
    if actual_mode != expected_mode:
        result_ok = False
        comments.append(f"Incorrect image mode: expected {expected_mode}, got {actual_mode}")
    
    # Check 6: Number of channels must be 4
    if actual_mode == "RGBA":
        actual_channels = 4
    elif actual_mode == "RGB":
        actual_channels = 3
    elif actual_mode == "L":
        actual_channels = 1
    else:
        actual_channels = len(output_img.getbands())
    
    expected_channels = 4
    if actual_channels != expected_channels:
        result_ok = False
        comments.append(f"Incorrect number of channels: expected {expected_channels}, got {actual_channels}")
    
    # Check 7: Verify alpha channel exists and has transparency
    if actual_mode == "RGBA":
        alpha_channel = output_img.split()[3]
        alpha_array = np.array(alpha_channel)
        
        # Check that there are some transparent pixels (alpha < 255)
        has_transparency = np.any(alpha_array < 255)
        if not has_transparency:
            result_ok = False
            comments.append("Alpha channel exists but no transparent pixels found")
        
        # Check that there are some opaque pixels (alpha == 255)
        has_opaque = np.any(alpha_array == 255)
        if not has_opaque:
            result_ok = False
            comments.append("Alpha channel exists but no opaque pixels found")
    
    # Check 8: File format is PNG
    if output_img.format != "PNG":
        result_ok = False
        comments.append(f"Incorrect file format: expected PNG, got {output_img.format}")
    
    # Check 9: Compare against reference if provided
    if args.groundtruth:
        groundtruth_path = Path(args.groundtruth)
        
        if not groundtruth_path.exists():
            result_ok = False
            comments.append(f"Reference file not found: {groundtruth_path}")
        else:
            try:
                ref_img = Image.open(groundtruth_path)
                
                # Ensure both images are in RGBA mode for comparison
                if output_img.mode != "RGBA":
                    output_img_rgba = output_img.convert("RGBA")
                else:
                    output_img_rgba = output_img
                
                if ref_img.mode != "RGBA":
                    ref_img_rgba = ref_img.convert("RGBA")
                else:
                    ref_img_rgba = ref_img
                
                # Check dimensions match
                if output_img_rgba.size != ref_img_rgba.size:
                    result_ok = False
                    comments.append(f"Dimension mismatch with reference: output {output_img_rgba.size}, reference {ref_img_rgba.size}")
                else:
                    # Calculate SSIM
                    ssim_value = calculate_ssim(output_img_rgba, ref_img_rgba)
                    ssim_threshold = 0.85
                    
                    if ssim_value < ssim_threshold:
                        result_ok = False
                        comments.append(f"SSIM too low: {ssim_value:.4f} < {ssim_threshold}")
                    else:
                        comments.append(f"SSIM: {ssim_value:.4f}")
                    
                    # Calculate PSNR
                    psnr_value = calculate_psnr(output_img_rgba, ref_img_rgba)
                    comments.append(f"PSNR: {psnr_value:.2f} dB")
                    
            except Exception as e:
                result_ok = False
                comments.append(f"Error comparing with reference: {e}")
    
    # Final result
    if not comments:
        comments.append("All checks passed")
    
    with open(result_path, "a") as f:
        json.dump({
            "Process": process_ok,
            "Result": result_ok,
            "comments": "; ".join(comments)
        }, f)
        f.write("\n")
    
    sys.exit(0)


if __name__ == "__main__":
    main()
