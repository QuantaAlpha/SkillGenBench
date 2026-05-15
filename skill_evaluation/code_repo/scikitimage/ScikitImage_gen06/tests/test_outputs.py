#!/usr/bin/env python3
"""
CLI validation script for ScikitImage_gen06: Binary mask generation using Otsu thresholding.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description="Validate binary mask output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to groundtruth file (not used)")
    parser.add_argument("--groundtruth-dir", help="Path to groundtruth directory (not used)")
    parser.add_argument("--input-dir", help="Path to input directory (not used)")
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    comments = []
    
    try:
        # Check if output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            comments.append("Output file does not exist")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Try to open the image
        try:
            img = Image.open(output_path)
        except Exception as e:
            comments.append(f"Failed to open image: {e}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        result["Process"] = True
        
        # Check image mode (must be 'L' for grayscale)
        if img.mode != "L":
            comments.append(f"Image mode is '{img.mode}', expected 'L' (grayscale)")
        
        # Check dimensions (must be exactly 200x200)
        width, height = img.size
        if width != 200 or height != 200:
            comments.append(f"Image dimensions are {width}×{height}, expected 200×200")
        
        # Convert to numpy array for detailed checks
        img_array = np.array(img)
        
        # Check dtype (must be uint8)
        if img_array.dtype != np.uint8:
            comments.append(f"Image dtype is {img_array.dtype}, expected uint8")
        
        # CRITICAL: Check for exactly two unique values (0 and 255 only)
        # This catches the skill gap where agents may:
        # 1. Produce boolean arrays (True/False or 0/1)
        # 2. Produce float masks (0.0/1.0)
        # 3. Fail to scale to 0/255 range
        # 4. Produce intermediate values
        unique_values = np.unique(img_array)
        num_unique = len(unique_values)
        
        if num_unique != 2:
            comments.append(f"Image has {num_unique} unique values, expected exactly 2")
        
        # Check that the unique values are exactly 0 and 255
        expected_values = {0, 255}
        actual_values = set(unique_values.tolist())
        
        if actual_values != expected_values:
            comments.append(f"Image values are {sorted(actual_values)}, expected [0, 255]")
            # This specifically catches:
            # - Boolean masks: [0, 1] or [False, True]
            # - Unnormalized masks: other value pairs
            # - Reversed convention: if somehow different values are used
        
        # Check foreground ratio (pixels with value 255)
        foreground_pixels = np.sum(img_array == 255)
        total_pixels = img_array.size
        foreground_ratio = foreground_pixels / total_pixels
        
        min_ratio = 0.05
        max_ratio = 0.95
        
        if foreground_ratio < min_ratio:
            comments.append(f"Foreground ratio {foreground_ratio:.3f} is below minimum {min_ratio}")
        elif foreground_ratio > max_ratio:
            comments.append(f"Foreground ratio {foreground_ratio:.3f} is above maximum {max_ratio}")
        
        # Additional check: Verify the image is truly binary (no intermediate values)
        # This is redundant with the unique values check but provides extra validation
        is_binary = np.all((img_array == 0) | (img_array == 255))
        if not is_binary:
            comments.append("Image contains values other than 0 and 255")
        
        # Check PNG format
        if img.format != "PNG":
            comments.append(f"Image format is {img.format}, expected PNG")
        
        # Determine final result
        if len(comments) == 0:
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
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)


if __name__ == "__main__":
    main()
