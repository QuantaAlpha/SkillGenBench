#!/usr/bin/env python3
"""
CLI validation script for TransparentBackground_gen02.
Validates that cutout_fast.png is a proper RGBA PNG with transparent background.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate TransparentBackground output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to groundtruth file (not used)")
    parser.add_argument("--groundtruth-dir", help="Path to groundtruth directory (not used)")
    parser.add_argument("--input-dir", help="Path to input directory (not used)")
    
    args = parser.parse_args()
    
    result = {"Process": False, "Result": False, "comments": ""}
    
    try:
        # Check if output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            result["comments"] = f"Output file {args.output} does not exist"
            write_result(args.result, result)
            return
        
        # Import PIL for image processing
        try:
            from PIL import Image
            import numpy as np
        except ImportError as e:
            result["comments"] = f"Failed to import required libraries: {e}"
            write_result(args.result, result)
            return
        
        result["Process"] = True
        
        # Try to open the image
        try:
            img = Image.open(output_path)
        except Exception as e:
            result["comments"] = f"Failed to open image: {e}"
            write_result(args.result, result)
            return
        
        # Check dimensions
        width, height = img.size
        expected_width = 1275
        expected_height = 925
        
        if width != expected_width or height != expected_height:
            result["comments"] = f"Image dimensions {width}x{height} do not match expected {expected_width}x{expected_height}"
            write_result(args.result, result)
            return
        
        # Check mode is RGBA
        if img.mode != "RGBA":
            result["comments"] = f"Image mode is '{img.mode}', expected 'RGBA'. This indicates the output is not a proper transparent PNG."
            write_result(args.result, result)
            return
        
        # Convert to numpy array for channel analysis
        img_array = np.array(img)
        
        # Verify 4 channels
        if img_array.ndim != 3 or img_array.shape[2] != 4:
            result["comments"] = f"Image does not have 4 channels (RGBA). Shape: {img_array.shape}"
            write_result(args.result, result)
            return
        
        # Extract channels
        r_channel = img_array[:, :, 0]
        g_channel = img_array[:, :, 1]
        b_channel = img_array[:, :, 2]
        alpha_channel = img_array[:, :, 3]
        
        # Check alpha channel has meaningful transparency
        alpha_min = alpha_channel.min()
        alpha_max = alpha_channel.max()
        
        # Alpha min should be < 255 (some transparency exists)
        if alpha_min >= 255:
            result["comments"] = f"Alpha channel is uniformly opaque (min={alpha_min}). No transparency detected - likely a flattened RGB export with solid background."
            write_result(args.result, result)
            return
        
        # Alpha max should be > 0 (some opaque pixels exist)
        if alpha_max < 1:
            result["comments"] = f"Alpha channel is uniformly transparent (max={alpha_max}). Output appears to be all-transparent."
            write_result(args.result, result)
            return
        
        # Verify RGB content is present (not a single-channel mask)
        # Check that RGB channels are not all identical
        rgb_all_identical = np.array_equal(r_channel, g_channel) and np.array_equal(g_channel, b_channel)
        
        if rgb_all_identical:
            result["comments"] = "RGB channels are all identical - output appears to be a grayscale mask rather than a true-color RGBA cutout."
            write_result(args.result, result)
            return
        
        # Additional check: verify there's actual variation in RGB (not just a solid color)
        # This catches cases where the output might be a single solid color with alpha
        rgb_has_variation = (r_channel.std() > 0 or g_channel.std() > 0 or b_channel.std() > 0)
        
        if not rgb_has_variation:
            result["comments"] = "RGB channels have no variation - output appears to be a solid color rather than actual image content."
            write_result(args.result, result)
            return
        
        # Check that transparency is meaningful (not just a few edge pixels)
        # At least some pixels should be semi-transparent or fully transparent
        transparent_pixels = np.sum(alpha_channel < 255)
        total_pixels = alpha_channel.size
        transparency_ratio = transparent_pixels / total_pixels
        
        if transparency_ratio < 0.01:  # Less than 1% transparent
            result["comments"] = f"Very few transparent pixels ({transparency_ratio*100:.2f}%). Background removal may not have worked properly."
            write_result(args.result, result)
            return
        
        # All checks passed
        result["Result"] = True
        result["comments"] = f"Valid RGBA PNG with dimensions {width}x{height}, meaningful transparency (alpha range: {alpha_min}-{alpha_max}), and true-color RGB content."
        
    except Exception as e:
        result["comments"] = f"Unexpected error during validation: {e}"
    
    write_result(args.result, result)

def write_result(result_path, result):
    """Write result JSON to file."""
    with open(result_path, 'a') as f:
        f.write(json.dumps(result) + '\n')

if __name__ == "__main__":
    main()
    sys.exit(0)
