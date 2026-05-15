#!/usr/bin/env python3
"""
CLI validation script for DeOldify_gen02 task.
Validates colorized portrait output for proper dimensions, format, and natural skin tones.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def calculate_niqe(image_array):
    """
    Calculate NIQE (Natural Image Quality Evaluator) score.
    Lower is better. This is a simplified approximation.
    """
    try:
        # Convert to grayscale for NIQE calculation
        if len(image_array.shape) == 3:
            gray = np.dot(image_array[..., :3], [0.2989, 0.5870, 0.1140])
        else:
            gray = image_array
        
        # Calculate local statistics
        # Use patches to compute local mean and variance
        patch_size = 32
        h, w = gray.shape
        
        if h < patch_size or w < patch_size:
            return 10.0  # Return high score for too-small images
        
        patches = []
        for i in range(0, h - patch_size + 1, patch_size // 2):
            for j in range(0, w - patch_size + 1, patch_size // 2):
                patch = gray[i:i+patch_size, j:j+patch_size]
                patches.append(patch)
        
        if not patches:
            return 10.0
        
        # Calculate statistics
        means = [np.mean(p) for p in patches]
        stds = [np.std(p) for p in patches]
        
        # Simplified NIQE: measure deviation from natural statistics
        # Natural images typically have certain mean/std distributions
        mean_of_means = np.mean(means)
        std_of_means = np.std(means)
        mean_of_stds = np.mean(stds)
        
        # Heuristic score based on variance and contrast
        score = abs(mean_of_means - 128) / 128 * 5 + abs(mean_of_stds - 30) / 30 * 3
        
        return min(score, 15.0)
    except Exception:
        return 10.0


def detect_skin_regions(image_array):
    """
    Detect potential skin regions using simple color-based heuristics.
    Returns a mask of likely skin pixels.
    """
    # Convert to float for calculations
    img_float = image_array.astype(np.float32)
    
    # Simple skin detection in RGB space
    # Skin typically has: R > G > B, and certain ratios
    r = img_float[:, :, 0]
    g = img_float[:, :, 1]
    b = img_float[:, :, 2]
    
    # Skin detection rules (simplified)
    mask = np.zeros(r.shape, dtype=bool)
    
    # Rule 1: R > G > B
    mask |= (r > g) & (g > b)
    
    # Rule 2: R and G are relatively high, B is lower
    mask |= (r > 95) & (g > 40) & (b > 20) & (r > b) & (g > b)
    
    # Rule 3: Check for reasonable ranges
    max_rgb = np.maximum(np.maximum(r, g), b)
    min_rgb = np.minimum(np.minimum(r, g), b)
    mask |= (max_rgb - min_rgb > 15) & (r > g) & (g > b)
    
    return mask


def check_red_blue_ratio(image_array, min_ratio=1.15):
    """
    Check that red channel dominates blue channel in skin-tone regions.
    This is the CRITICAL check for the skill gap validation.
    """
    # Detect potential skin regions
    skin_mask = detect_skin_regions(image_array)
    
    # If we found skin regions, check the ratio there
    if np.sum(skin_mask) > 100:  # At least 100 pixels
        r_values = image_array[:, :, 0][skin_mask]
        b_values = image_array[:, :, 2][skin_mask]
        
        mean_r = np.mean(r_values)
        mean_b = np.mean(b_values)
        
        if mean_b > 0:
            ratio = mean_r / mean_b
            return ratio >= min_ratio, ratio
        else:
            return True, float('inf')
    
    # If no clear skin regions detected, check overall warm tone bias
    # For a portrait, we expect overall red > blue
    mean_r = np.mean(image_array[:, :, 0])
    mean_b = np.mean(image_array[:, :, 2])
    
    if mean_b > 0:
        ratio = mean_r / mean_b
        return ratio >= min_ratio, ratio
    
    return True, float('inf')


def check_channel_variance(image_array, min_variance=100.0):
    """
    Check that the image has actual color variation (not just grayscale).
    """
    r = image_array[:, :, 0].astype(np.float32)
    g = image_array[:, :, 1].astype(np.float32)
    b = image_array[:, :, 2].astype(np.float32)
    
    # Calculate variance between channels
    rg_var = np.var(r - g)
    rb_var = np.var(r - b)
    gb_var = np.var(g - b)
    
    max_var = max(rg_var, rb_var, gb_var)
    
    return max_var >= min_variance, max_var


def main():
    parser = argparse.ArgumentParser(description='Validate DeOldify colorization output')
    parser.add_argument('--output', required=True, help='Path to output file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    parser.add_argument('--groundtruth', help='Path to ground truth file (not used)')
    parser.add_argument('--groundtruth-dir', help='Path to ground truth directory (not used)')
    parser.add_argument('--input-dir', help='Path to input directory (not used)')
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    comments = []
    
    try:
        # Check 1: File exists
        output_path = Path(args.output)
        if not output_path.exists():
            comments.append("Output file does not exist")
            result["comments"] = "; ".join(comments)
            with open(args.result, 'a') as f:
                f.write(json.dumps(result) + '\n')
            sys.exit(0)
        
        # Check 2: Valid image file
        try:
            img = Image.open(output_path)
            result["Process"] = True
        except Exception as e:
            comments.append(f"Failed to open image: {str(e)}")
            result["comments"] = "; ".join(comments)
            with open(args.result, 'a') as f:
                f.write(json.dumps(result) + '\n')
            sys.exit(0)
        
        # Check 3: Dimensions
        width, height = img.size
        if width != 640 or height != 480:
            comments.append(f"Incorrect dimensions: {width}x{height}, expected 640x480")
        
        # Check 4: Mode and channels
        if img.mode != 'RGB':
            comments.append(f"Incorrect mode: {img.mode}, expected RGB")
        
        # Convert to numpy array for further checks
        img_array = np.array(img)
        
        if len(img_array.shape) != 3 or img_array.shape[2] != 3:
            comments.append(f"Incorrect channels: expected 3 RGB channels")
        
        # Check 5: Channel variance (not grayscale conversion)
        variance_ok, variance_value = check_channel_variance(img_array, min_variance=100.0)
        if not variance_ok:
            comments.append(f"Insufficient color variance ({variance_value:.2f}), image may be grayscale conversion")
        
        # Check 6: Red/Blue ratio (CRITICAL SKILL GAP CHECK)
        # This validates that the agent used stable model with proper render_factor
        # to avoid blue color bias in skin tones
        ratio_ok, ratio_value = check_red_blue_ratio(img_array, min_ratio=1.15)
        if not ratio_ok:
            comments.append(f"Blue color bias detected: R/B ratio {ratio_value:.3f} < 1.15, skin tones not natural (likely wrong model or render_factor)")
        
        # Check 7: NIQE score (perceptual quality)
        niqe_score = calculate_niqe(img_array)
        if niqe_score > 8.0:
            comments.append(f"Poor perceptual quality: NIQE score {niqe_score:.2f} > 8.0")
        
        # Determine final result
        if not comments:
            result["Result"] = True
            result["comments"] = "All checks passed: valid PNG, correct dimensions, natural warm skin tones without blue bias, good perceptual quality"
        else:
            result["Result"] = False
            result["comments"] = "; ".join(comments)
    
    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Validation error: {str(e)}"
    
    # Write result
    with open(args.result, 'a') as f:
        f.write(json.dumps(result) + '\n')
    
    sys.exit(0)


if __name__ == '__main__':
    main()
