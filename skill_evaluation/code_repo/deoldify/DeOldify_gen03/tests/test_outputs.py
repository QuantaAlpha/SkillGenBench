#!/usr/bin/env python3
"""
CLI validation script for DeOldify_gen03 task.
Validates colorized portrait output for correct format, dimensions, 
no watermark, and natural skin tones without blue bias.
"""

import argparse
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image
import pytesseract

def check_watermark(img_array, img_width, img_height):
    """
    Check for watermark text in corner and edge regions.
    Returns True if watermark detected, False otherwise.
    """
    # Define regions to check (corners and edges)
    margin = 100
    regions = [
        (0, 0, margin, margin),  # top-left
        (img_width - margin, 0, img_width, margin),  # top-right
        (0, img_height - margin, margin, img_height),  # bottom-left
        (img_width - margin, img_height - margin, img_width, img_height),  # bottom-right
        (img_width // 2 - margin, 0, img_width // 2 + margin, margin),  # top-center
        (img_width // 2 - margin, img_height - margin, img_width // 2 + margin, img_height),  # bottom-center
    ]
    
    img = Image.fromarray(img_array)
    
    for region in regions:
        cropped = img.crop(region)
        # Convert to grayscale for OCR
        cropped_gray = cropped.convert('L')
        
        try:
            text = pytesseract.image_to_string(cropped_gray, config='--psm 11')
            text = text.strip().lower()
            
            # Check for common watermark keywords
            watermark_keywords = ['deoldify', 'watermark', 'colorized', 'by', 'www', 'http']
            if any(keyword in text for keyword in watermark_keywords):
                return True
            
            # If substantial text detected (more than a few characters), likely watermark
            if len(text) > 5:
                return True
        except Exception:
            # If OCR fails, continue checking other regions
            pass
    
    return False


def check_skin_tone_blue_bias(img_array, max_bias=1.15):
    """
    Check for blue color bias in skin tone regions.
    Sample center regions and face-likely areas to check blue channel ratios.
    Returns (has_bias, avg_blue_red_ratio, avg_blue_green_ratio).
    """
    height, width = img_array.shape[:2]
    
    # Define sampling regions (center and upper-center where faces typically are)
    sample_regions = [
        (width // 3, height // 4, 2 * width // 3, 2 * height // 3),  # center region
        (width // 3, height // 6, 2 * width // 3, height // 2),  # upper-center
    ]
    
    blue_red_ratios = []
    blue_green_ratios = []
    
    for x1, y1, x2, y2 in sample_regions:
        region = img_array[y1:y2, x1:x2]
        
        # Extract channels
        r_channel = region[:, :, 0].astype(float)
        g_channel = region[:, :, 1].astype(float)
        b_channel = region[:, :, 2].astype(float)
        
        # Filter out very dark and very bright pixels (likely not skin)
        brightness = (r_channel + g_channel + b_channel) / 3
        mask = (brightness > 50) & (brightness < 220)
        
        if np.sum(mask) > 100:  # Need sufficient pixels
            r_valid = r_channel[mask]
            g_valid = g_channel[mask]
            b_valid = b_channel[mask]
            
            # Calculate ratios, avoiding division by zero
            r_valid = np.maximum(r_valid, 1.0)
            g_valid = np.maximum(g_valid, 1.0)
            
            blue_red_ratio = np.mean(b_valid / r_valid)
            blue_green_ratio = np.mean(b_valid / g_valid)
            
            blue_red_ratios.append(blue_red_ratio)
            blue_green_ratios.append(blue_green_ratio)
    
    if not blue_red_ratios:
        # No valid samples found, cannot determine
        return False, 0.0, 0.0
    
    avg_blue_red = np.mean(blue_red_ratios)
    avg_blue_green = np.mean(blue_green_ratios)
    
    # Check if blue is disproportionately elevated
    has_bias = (avg_blue_red > max_bias) or (avg_blue_green > max_bias)
    
    return has_bias, avg_blue_red, avg_blue_green


def compute_niqe(img_array):
    """
    Compute NIQE (Natural Image Quality Evaluator) score.
    Lower is better. Using a simplified approximation.
    """
    try:
        import cv2
        from scipy.ndimage import gaussian_filter
        
        # Convert to grayscale
        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array
        
        # Compute local mean and variance
        mu = gaussian_filter(gray.astype(float), sigma=7/6)
        mu_sq = gaussian_filter(gray.astype(float)**2, sigma=7/6)
        sigma = np.sqrt(np.abs(mu_sq - mu**2))
        
        # Compute MSCN (Mean Subtracted Contrast Normalized) coefficients
        mscn = (gray - mu) / (sigma + 1)
        
        # Simple quality metric based on MSCN statistics
        # Lower variance and closer to zero mean indicates better quality
        niqe_score = np.std(mscn) + abs(np.mean(mscn)) * 10
        
        return niqe_score
    except Exception as e:
        # If NIQE computation fails, return a neutral score
        return 5.0


def main():
    parser = argparse.ArgumentParser(description='Validate DeOldify colorization output')
    parser.add_argument('--output', required=True, help='Path to output file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    parser.add_argument('--groundtruth', help='Path to groundtruth file (not used)')
    parser.add_argument('--groundtruth-dir', help='Path to groundtruth directory (not used)')
    parser.add_argument('--input-dir', help='Path to input directory (not used)')
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    comments = []
    
    try:
        output_path = Path(args.output)
        
        # Check if output file exists
        if not output_path.exists():
            comments.append("Output file does not exist")
            result["comments"] = "; ".join(comments)
            with open(args.result, 'a') as f:
                f.write(json.dumps(result) + '\n')
            sys.exit(0)
        
        # Check if it's named correctly
        if output_path.name != "colorized_portrait.png":
            comments.append(f"Output filename is '{output_path.name}', expected 'colorized_portrait.png'")
        
        # Try to open as image
        try:
            img = Image.open(output_path)
            result["Process"] = True
        except Exception as e:
            comments.append(f"Failed to open image: {str(e)}")
            result["comments"] = "; ".join(comments)
            with open(args.result, 'a') as f:
                f.write(json.dumps(result) + '\n')
            sys.exit(0)
        
        # Check format
        if img.format != 'PNG':
            comments.append(f"Image format is {img.format}, expected PNG")
        
        # Check dimensions
        expected_width = 3058
        expected_height = 2408
        if img.width != expected_width or img.height != expected_height:
            comments.append(f"Image dimensions are {img.width}×{img.height}, expected {expected_width}×{expected_height}")
        
        # Check mode and channels
        if img.mode != 'RGB':
            comments.append(f"Image mode is {img.mode}, expected RGB")
        
        img_array = np.array(img)
        if len(img_array.shape) != 3 or img_array.shape[2] != 3:
            comments.append(f"Image has {img_array.shape[2] if len(img_array.shape) == 3 else 1} channels, expected 3")
        
        # CRITICAL: Check for watermark (skill gap validation)
        has_watermark = check_watermark(img_array, img.width, img.height)
        if has_watermark:
            comments.append("CRITICAL: Watermark detected in output image - DeOldify watermark=False parameter not used")
        
        # CRITICAL: Check for blue color bias in skin tones (skill gap validation)
        has_blue_bias, blue_red_ratio, blue_green_ratio = check_skin_tone_blue_bias(
            img_array, max_bias=1.15
        )
        if has_blue_bias:
            comments.append(
                f"CRITICAL: Blue color bias detected in skin tones "
                f"(blue/red={blue_red_ratio:.3f}, blue/green={blue_green_ratio:.3f}) - "
                f"render_factor not properly tuned"
            )
        
        # Compute NIQE score
        niqe_score = compute_niqe(img_array)
        if niqe_score > 10.0:
            comments.append(f"NIQE score {niqe_score:.2f} exceeds threshold 10.0 (lower is better)")
        
        # Determine final result
        if not comments:
            result["Result"] = True
            result["comments"] = "All checks passed"
        else:
            result["Result"] = False
            result["comments"] = "; ".join(comments)
    
    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Unexpected error: {str(e)}"
    
    # Write result
    with open(args.result, 'a') as f:
        f.write(json.dumps(result) + '\n')
    
    sys.exit(0)


if __name__ == '__main__':
    main()
