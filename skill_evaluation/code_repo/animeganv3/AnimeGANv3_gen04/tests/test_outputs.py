#!/usr/bin/env python3
"""
CLI validation script for AnimeGANv3_gen04 task.
Validates anime-style image transformation with proper color channel ordering.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity as ssim
from skimage.metrics import peak_signal_noise_ratio as psnr


def validate_image_open(image_path):
    """Check if output is a valid readable image."""
    try:
        img = Image.open(image_path)
        img.verify()
        # Re-open after verify (verify closes the file)
        img = Image.open(image_path)
        return True, img, None
    except Exception as e:
        return False, None, f"Failed to open image: {str(e)}"


def validate_dimensions(img, expected_width=2048, expected_height=1365):
    """Check if image has expected dimensions."""
    width, height = img.size
    if width == expected_width and height == expected_height:
        return True, None
    return False, f"Dimensions {width}x{height} != expected {expected_width}x{expected_height}"


def validate_color_channels(img):
    """
    CRITICAL: Validate proper RGB color channel ordering.
    This catches the BGR-to-RGB conversion pitfall.
    
    For a mountain landscape with sky, we expect:
    - Sky regions should have dominant blue channel (B > R)
    - The image should not have color swapping artifacts
    """
    img_array = np.array(img)
    
    if len(img_array.shape) != 3 or img_array.shape[2] != 3:
        return False, "Image must be RGB with 3 channels"
    
    height, width, channels = img_array.shape
    
    # Sample the upper portion of the image (likely sky)
    # Top 30% of the image
    sky_region = img_array[:int(height * 0.3), :, :]
    
    # Calculate mean channel values for sky region
    r_mean = np.mean(sky_region[:, :, 0])
    g_mean = np.mean(sky_region[:, :, 1])
    b_mean = np.mean(sky_region[:, :, 2])
    
    # In a proper RGB image of a landscape with sky:
    # Blue channel should be dominant in sky regions
    # If BGR was not converted to RGB, red and blue would be swapped
    # So we'd see R > B instead of B > R
    
    if b_mean <= r_mean:
        return False, f"Color channel ordering appears incorrect (BGR not converted to RGB). Sky region R={r_mean:.1f}, G={g_mean:.1f}, B={b_mean:.1f}. Expected B > R for sky."
    
    # Additional sanity check: blue should be reasonably dominant
    if b_mean < r_mean * 1.1:  # Blue should be at least 10% higher than red
        return False, f"Insufficient blue dominance in sky region. Possible color channel issue. R={r_mean:.1f}, B={b_mean:.1f}"
    
    return True, None


def compute_ssim(img1, img2):
    """Compute SSIM between two images."""
    arr1 = np.array(img1)
    arr2 = np.array(img2)
    
    # Ensure same dimensions
    if arr1.shape != arr2.shape:
        return None, f"Shape mismatch: {arr1.shape} vs {arr2.shape}"
    
    # Convert to grayscale for SSIM if RGB
    if len(arr1.shape) == 3:
        # Use multichannel SSIM
        score = ssim(arr1, arr2, channel_axis=2, data_range=255)
    else:
        score = ssim(arr1, arr2, data_range=255)
    
    return score, None


def compute_psnr(img1, img2):
    """Compute PSNR between two images."""
    arr1 = np.array(img1)
    arr2 = np.array(img2)
    
    # Ensure same dimensions
    if arr1.shape != arr2.shape:
        return None, f"Shape mismatch: {arr1.shape} vs {arr2.shape}"
    
    score = psnr(arr1, arr2, data_range=255)
    return score, None


def compute_mae(img1, img2):
    """Compute Mean Absolute Error between two images."""
    arr1 = np.array(img1, dtype=np.float32)
    arr2 = np.array(img2, dtype=np.float32)
    
    if arr1.shape != arr2.shape:
        return None, f"Shape mismatch: {arr1.shape} vs {arr2.shape}"
    
    mae = np.mean(np.abs(arr1 - arr2))
    return mae, None


def main():
    parser = argparse.ArgumentParser(description="Validate AnimeGANv3 output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to reference image")
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    comments = []
    process_success = True
    result_success = True
    
    # Step 1: Validate output file exists
    if not output_path.exists():
        comments.append("Output file does not exist")
        result_obj = {
            "Process": False,
            "Result": False,
            "comments": "; ".join(comments)
        }
        with open(result_path, "a") as f:
            f.write(json.dumps(result_obj) + "\n")
        sys.exit(0)
    
    # Step 2: Validate image can be opened
    img_valid, output_img, error = validate_image_open(output_path)
    if not img_valid:
        comments.append(error)
        result_obj = {
            "Process": False,
            "Result": False,
            "comments": "; ".join(comments)
        }
        with open(result_path, "a") as f:
            f.write(json.dumps(result_obj) + "\n")
        sys.exit(0)
    
    comments.append("Output is a valid image")
    
    # Step 3: Validate dimensions
    dims_valid, error = validate_dimensions(output_img)
    if not dims_valid:
        comments.append(error)
        result_success = False
    else:
        comments.append("Dimensions correct (2048x1365)")
    
    # Step 4: CRITICAL - Validate color channel ordering (BGR-to-RGB conversion)
    color_valid, error = validate_color_channels(output_img)
    if not color_valid:
        comments.append(f"CRITICAL: {error}")
        result_success = False
    else:
        comments.append("Color channel ordering correct (RGB)")
    
    # Step 5: Compare against reference if provided
    if args.groundtruth:
        ref_path = Path(args.groundtruth)
        if not ref_path.exists():
            comments.append("Reference file not found")
            result_success = False
        else:
            ref_valid, ref_img, error = validate_image_open(ref_path)
            if not ref_valid:
                comments.append(f"Reference image invalid: {error}")
                result_success = False
            else:
                # Compute SSIM
                ssim_score, error = compute_ssim(output_img, ref_img)
                if error:
                    comments.append(f"SSIM computation failed: {error}")
                    result_success = False
                else:
                    comments.append(f"SSIM: {ssim_score:.4f}")
                    # SSIM typically should be reasonably high for style transfer
                    # but we don't have explicit threshold in spec
                
                # Compute PSNR
                psnr_score, error = compute_psnr(output_img, ref_img)
                if error:
                    comments.append(f"PSNR computation failed: {error}")
                    result_success = False
                else:
                    comments.append(f"PSNR: {psnr_score:.2f} dB")
                
                # Compute MAE and check against threshold
                mae_score, error = compute_mae(output_img, ref_img)
                if error:
                    comments.append(f"MAE computation failed: {error}")
                    result_success = False
                else:
                    comments.append(f"MAE: {mae_score:.2f}")
                    if mae_score > 28.0:
                        comments.append(f"MAE {mae_score:.2f} exceeds threshold 28.0")
                        result_success = False
    
    # Write result
    result_obj = {
        "Process": process_success,
        "Result": result_success,
        "comments": "; ".join(comments)
    }
    
    with open(result_path, "a") as f:
        f.write(json.dumps(result_obj) + "\n")
    
    sys.exit(0)


if __name__ == "__main__":
    main()
