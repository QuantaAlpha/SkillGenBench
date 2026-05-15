#!/usr/bin/env python3
"""
CLI validation script for Pillow_gen01 task.
Validates a binary segmentation mask generated from HSV color range filtering.
"""

import argparse
import json
import sys
from pathlib import Path

try:
    from PIL import Image
    import numpy as np
except ImportError as e:
    print(json.dumps({
        "Process": False,
        "Result": False,
        "comments": f"Missing required package: {e}"
    }))
    sys.exit(0)


def validate_output(output_path: Path) -> dict:
    """
    Validate the binary segmentation mask output.
    
    Returns:
        dict with Process, Result, and comments keys
    """
    comments = []
    
    # Check 1: File exists
    if not output_path.exists():
        return {
            "Process": False,
            "Result": False,
            "comments": f"Output file not found: {output_path}"
        }
    
    # Check 2: Valid image file (image_open metric)
    try:
        img = Image.open(output_path)
    except Exception as e:
        return {
            "Process": False,
            "Result": False,
            "comments": f"Failed to open image: {e}"
        }
    
    # Check 3: Image mode must be 'L' (grayscale/single-channel)
    if img.mode != 'L':
        return {
            "Process": True,
            "Result": False,
            "comments": f"Image mode is '{img.mode}', expected 'L' (single-channel grayscale)"
        }
    comments.append(f"✓ Image mode is 'L'")
    
    # Check 4: Image dimensions must be exactly 1200×837
    expected_width = 1200
    expected_height = 837
    if img.size != (expected_width, expected_height):
        return {
            "Process": True,
            "Result": False,
            "comments": f"Image dimensions are {img.size}, expected ({expected_width}, {expected_height})"
        }
    comments.append(f"✓ Dimensions are {expected_width}×{expected_height}")
    
    # Convert to numpy array for pixel analysis
    img_array = np.array(img)
    
    # Check 5: CRITICAL - Binary values only (0 and 255), no intermediate grayscale
    # This catches the skill gap where agents produce soft masks instead of binary masks
    unique_values = np.unique(img_array)
    allowed_values = {0, 255}
    
    if not set(unique_values).issubset(allowed_values):
        invalid_values = set(unique_values) - allowed_values
        return {
            "Process": True,
            "Result": False,
            "comments": f"Image contains non-binary values: {sorted(invalid_values)}. Only 0 and 255 are allowed for a binary mask."
        }
    comments.append(f"✓ Image contains only binary values (0 and 255)")
    
    # Check 6: White pixel percentage must be between 5% and 50%
    # This ensures plausible HSV range selection
    total_pixels = img_array.size
    white_pixels = np.sum(img_array == 255)
    white_percentage = (white_pixels / total_pixels) * 100
    
    min_white_pct = 5.0
    max_white_pct = 50.0
    
    if white_percentage < min_white_pct:
        return {
            "Process": True,
            "Result": False,
            "comments": f"White pixel percentage is {white_percentage:.2f}%, below minimum {min_white_pct}%. Mask appears too restrictive or incorrect."
        }
    
    if white_percentage > max_white_pct:
        return {
            "Process": True,
            "Result": False,
            "comments": f"White pixel percentage is {white_percentage:.2f}%, above maximum {max_white_pct}%. Mask appears too permissive or incorrect."
        }
    
    comments.append(f"✓ White pixel percentage is {white_percentage:.2f}% (within 5-50% range)")
    
    # Check 7: File format is PNG
    if img.format != 'PNG':
        return {
            "Process": True,
            "Result": False,
            "comments": f"Image format is '{img.format}', expected 'PNG'"
        }
    comments.append(f"✓ Image format is PNG")
    
    # Check 8: Verify it's truly single-channel (not RGB saved as grayscale)
    if len(img_array.shape) != 2:
        return {
            "Process": True,
            "Result": False,
            "comments": f"Image array has shape {img_array.shape}, expected 2D array for single-channel image"
        }
    comments.append(f"✓ Image is truly single-channel (2D array)")
    
    # All checks passed
    return {
        "Process": True,
        "Result": True,
        "comments": "; ".join(comments)
    }


def main():
    parser = argparse.ArgumentParser(
        description="Validate binary segmentation mask for Pillow_gen01"
    )
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to ground truth file (not used)")
    parser.add_argument("--groundtruth-dir", help="Path to ground truth directory (not used)")
    parser.add_argument("--input-dir", help="Path to input directory (not used)")
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    # Validate the output
    result = validate_output(output_path)
    
    # Write result to file
    try:
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
    except Exception as e:
        # Fallback: print to stdout if file write fails
        print(json.dumps({
            "Process": False,
            "Result": False,
            "comments": f"Failed to write result file: {e}"
        }))
    
    sys.exit(0)


if __name__ == "__main__":
    main()
