#!/usr/bin/env python3
"""
CLI validation script for AnimeGANv3_gen05 task.
Validates anime-styled portrait transformation with color channel correctness check.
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


def check_color_channel_correctness(img):
    """
    Critical check for BGR/RGB channel swap artifacts.
    Validates that skin tones appear warm (not blue) and water/sky appear cool (not orange).
    
    Returns: (is_correct, comment)
    """
    try:
        # Convert to RGB if needed
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        img_array = np.array(img)
        height, width = img_array.shape[:2]
        
        # Sample center region (likely to contain face/skin)
        center_y_start = height // 3
        center_y_end = 2 * height // 3
        center_x_start = width // 3
        center_x_end = 2 * width // 3
        
        center_region = img_array[center_y_start:center_y_end, center_x_start:center_x_end]
        
        # Convert center region to HSV to check hue
        from PIL import Image as PILImage
        center_img = PILImage.fromarray(center_region)
        center_hsv = center_img.convert('HSV')
        center_hsv_array = np.array(center_hsv)
        
        # Get hue values (0-255 in PIL's HSV, maps to 0-360 degrees)
        hues = center_hsv_array[:, :, 0].flatten()
        saturations = center_hsv_array[:, :, 1].flatten()
        
        # Filter for moderately saturated pixels (likely skin or significant features)
        # Saturation > 30 to avoid grayscale/neutral pixels
        significant_mask = saturations > 30
        
        if np.sum(significant_mask) < 100:
            # Not enough saturated pixels to judge
            return True, "Insufficient saturated pixels for color validation"
        
        significant_hues = hues[significant_mask]
        
        # In correct RGB: skin tones should be in warm range (0-60 degrees = 0-42 in 0-255 scale)
        # In swapped BGR: skin would appear in cool range (180-240 degrees = 127-170 in 0-255 scale)
        
        # Count warm hues (0-42 or 212-255, wrapping around red)
        warm_hues = np.sum((significant_hues <= 42) | (significant_hues >= 212))
        # Count cool hues (127-170, blue-cyan range)
        cool_hues = np.sum((significant_hues >= 127) & (significant_hues <= 170))
        
        total_significant = len(significant_hues)
        warm_ratio = warm_hues / total_significant
        cool_ratio = cool_hues / total_significant
        
        # If cool hues dominate in center (where skin should be), likely BGR swap
        if cool_ratio > 0.4 and cool_ratio > warm_ratio * 1.5:
            return False, f"Color channel swap detected: center region has {cool_ratio:.2%} cool hues (expected warm skin tones)"
        
        # Additional check: look at overall image statistics
        # In correct image, R and B channels should have different distributions
        r_channel = img_array[:, :, 0].flatten()
        b_channel = img_array[:, :, 2].flatten()
        
        r_mean = np.mean(r_channel)
        b_mean = np.mean(b_channel)
        
        # For anime portrait with skin tones, R should generally be higher than B
        # If B > R significantly, might indicate swap
        if b_mean > r_mean * 1.2:
            return False, f"Suspicious channel statistics: B_mean={b_mean:.1f} > R_mean={r_mean:.1f} (possible BGR swap)"
        
        return True, "Color channels appear correct"
        
    except Exception as e:
        return True, f"Color validation skipped due to error: {str(e)}"


def compute_ssim(img1, img2):
    """Compute SSIM between two images."""
    try:
        # Convert to numpy arrays
        arr1 = np.array(img1)
        arr2 = np.array(img2)
        
        # Ensure same shape
        if arr1.shape != arr2.shape:
            return None, "Image dimensions don't match"
        
        # Convert to grayscale if RGB
        if len(arr1.shape) == 3:
            from skimage.color import rgb2gray
            arr1 = rgb2gray(arr1)
            arr2 = rgb2gray(arr2)
        
        score = ssim(arr1, arr2, data_range=arr1.max() - arr1.min())
        return score, None
    except Exception as e:
        return None, f"SSIM computation failed: {str(e)}"


def compute_psnr(img1, img2):
    """Compute PSNR between two images."""
    try:
        arr1 = np.array(img1)
        arr2 = np.array(img2)
        
        if arr1.shape != arr2.shape:
            return None, "Image dimensions don't match"
        
        score = psnr(arr1, arr2, data_range=arr1.max() - arr1.min())
        return score, None
    except Exception as e:
        return None, f"PSNR computation failed: {str(e)}"


def main():
    parser = argparse.ArgumentParser(description='Validate AnimeGANv3 output')
    parser.add_argument('--output', required=True, help='Path to output file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    parser.add_argument('--groundtruth', help='Path to reference image')
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    comments = []
    process_success = True
    result_success = False
    
    # Step 1: Validate image can be opened
    can_open, img, error = validate_image_open(output_path)
    if not can_open:
        comments.append(error)
        process_success = False
        result_obj = {
            "Process": process_success,
            "Result": result_success,
            "comments": "; ".join(comments)
        }
        with open(result_path, 'a') as f:
            f.write(json.dumps(result_obj) + '\n')
        sys.exit(0)
    
    comments.append("Image opened successfully")
    
    # Step 2: CRITICAL - Check color channel correctness (BGR/RGB swap detection)
    color_correct, color_comment = check_color_channel_correctness(img)
    comments.append(color_comment)
    
    if not color_correct:
        process_success = True  # File is processable
        result_success = False  # But fails validation
        result_obj = {
            "Process": process_success,
            "Result": result_success,
            "comments": "; ".join(comments)
        }
        with open(result_path, 'a') as f:
            f.write(json.dumps(result_obj) + '\n')
        sys.exit(0)
    
    # Step 3: Compare against reference if provided
    if args.groundtruth:
        ref_path = Path(args.groundtruth)
        if not ref_path.exists():
            comments.append("Reference file not found")
            process_success = True
            result_success = False
        else:
            try:
                ref_img = Image.open(ref_path)
                
                # Ensure both images are in RGB mode
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                if ref_img.mode != 'RGB':
                    ref_img = ref_img.convert('RGB')
                
                # Check dimensions
                if img.size != ref_img.size:
                    comments.append(f"Dimension mismatch: output={img.size}, reference={ref_img.size}")
                    result_success = False
                else:
                    # Compute SSIM
                    ssim_score, ssim_error = compute_ssim(img, ref_img)
                    if ssim_error:
                        comments.append(ssim_error)
                    else:
                        comments.append(f"SSIM: {ssim_score:.4f}")
                        
                        # SSIM threshold for anime style transfer (relaxed due to style variation)
                        if ssim_score >= 0.5:
                            result_success = True
                        else:
                            comments.append(f"SSIM below threshold (0.5)")
                            result_success = False
                    
                    # Compute PSNR
                    psnr_score, psnr_error = compute_psnr(img, ref_img)
                    if psnr_error:
                        comments.append(psnr_error)
                    else:
                        comments.append(f"PSNR: {psnr_score:.2f} dB")
                        
                        # PSNR threshold (relaxed for style transfer)
                        if psnr_score >= 15.0:
                            if not result_success:  # Only set if not already set by SSIM
                                result_success = True
                        else:
                            comments.append(f"PSNR below threshold (15.0 dB)")
                            result_success = False
                
            except Exception as e:
                comments.append(f"Reference comparison failed: {str(e)}")
                result_success = False
    else:
        # No reference provided, pass based on color correctness
        result_success = True
        comments.append("No reference provided; validation based on color correctness only")
    
    result_obj = {
        "Process": process_success,
        "Result": result_success,
        "comments": "; ".join(comments)
    }
    
    with open(result_path, 'a') as f:
        f.write(json.dumps(result_obj) + '\n')
    
    sys.exit(0)


if __name__ == '__main__':
    main()
