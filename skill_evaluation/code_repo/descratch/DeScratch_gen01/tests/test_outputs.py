#!/usr/bin/env python3
"""
CLI validation script for DeScratch_gen01 task.
Validates that the restored photograph meets all requirements.
"""

import argparse
import json
import sys
from pathlib import Path
from PIL import Image
import numpy as np


def calculate_niqe(image_array):
    """
    Calculate NIQE (Natural Image Quality Evaluator) score.
    Lower scores indicate better perceptual quality.
    This is a simplified approximation of NIQE.
    """
    try:
        # Convert to grayscale for analysis
        if len(image_array.shape) == 3:
            gray = np.mean(image_array, axis=2)
        else:
            gray = image_array
        
        # Calculate local statistics
        # Use patches to compute mean and variance
        patch_size = 96
        h, w = gray.shape
        
        means = []
        variances = []
        
        for i in range(0, h - patch_size + 1, patch_size // 2):
            for j in range(0, w - patch_size + 1, patch_size // 2):
                patch = gray[i:i+patch_size, j:j+patch_size]
                means.append(np.mean(patch))
                variances.append(np.var(patch))
        
        if not means or not variances:
            return 10.0  # Return high score if calculation fails
        
        # Simplified NIQE approximation based on variance of local statistics
        mean_variance = np.var(means)
        variance_variance = np.var(variances)
        
        # Normalize and combine (simplified model)
        niqe_score = np.sqrt(mean_variance / 1000.0 + variance_variance / 10000.0)
        
        return float(niqe_score)
    except Exception as e:
        print(f"Warning: NIQE calculation failed: {e}", file=sys.stderr)
        return 10.0  # Return high score on error


def validate_output(output_path, result_path):
    """
    Validate the restored photograph output.
    
    Critical checks:
    1. File exists and is valid PNG
    2. Exact dimensions: 3008×2000 pixels (tests DeScratch pipeline handling)
    3. RGB color mode with 3 channels
    4. Reasonable file size (2-15 MB)
    5. NIQE perceptual quality score
    """
    comments = []
    process_success = True
    result_success = True
    
    try:
        # Check 1: File exists
        if not Path(output_path).exists():
            comments.append("Output file does not exist")
            process_success = False
            result_success = False
            return process_success, result_success, comments
        
        # Check 2: File size validation
        file_size_mb = Path(output_path).stat().st_size / (1024 * 1024)
        if file_size_mb < 2.0:
            comments.append(f"File size too small: {file_size_mb:.2f}MB (expected 2-15MB)")
            result_success = False
        elif file_size_mb > 15.0:
            comments.append(f"File size too large: {file_size_mb:.2f}MB (expected 2-15MB)")
            result_success = False
        else:
            comments.append(f"File size valid: {file_size_mb:.2f}MB")
        
        # Check 3: Valid PNG and can be opened
        try:
            img = Image.open(output_path)
        except Exception as e:
            comments.append(f"Failed to open image: {str(e)}")
            process_success = False
            result_success = False
            return process_success, result_success, comments
        
        comments.append("Image successfully opened")
        
        # Check 4: Image format is PNG
        if img.format != 'PNG':
            comments.append(f"Invalid format: {img.format} (expected PNG)")
            result_success = False
        else:
            comments.append("Format is PNG")
        
        # Check 5: CRITICAL - Exact dimensions (3008×2000)
        # This validates that the agent correctly handled DeScratch's patch-based
        # processing without introducing padding or resizing artifacts
        width, height = img.size
        if width != 3008 or height != 2000:
            comments.append(
                f"CRITICAL: Dimension mismatch - got {width}×{height}, "
                f"expected 3008×2000. This indicates incorrect handling of "
                f"DeScratch's patch-based processing pipeline."
            )
            result_success = False
        else:
            comments.append("Dimensions correct: 3008×2000 pixels")
        
        # Check 6: RGB color mode
        if img.mode != 'RGB':
            comments.append(f"Invalid color mode: {img.mode} (expected RGB)")
            result_success = False
        else:
            comments.append("Color mode is RGB")
        
        # Check 7: Number of channels
        img_array = np.array(img)
        if len(img_array.shape) != 3 or img_array.shape[2] != 3:
            comments.append(
                f"Invalid channel count: {img_array.shape} (expected 3 channels)"
            )
            result_success = False
        else:
            comments.append("Channel count is 3")
        
        # Check 8: Image is not blank or severely degraded
        # Check if image has reasonable variance (not all black/white)
        pixel_std = np.std(img_array)
        if pixel_std < 5.0:
            comments.append(
                f"Image appears blank or severely degraded (std={pixel_std:.2f})"
            )
            result_success = False
        else:
            comments.append(f"Image has reasonable variance (std={pixel_std:.2f})")
        
        # Check 9: NIQE perceptual quality score
        niqe_score = calculate_niqe(img_array)
        if niqe_score > 8.0:
            comments.append(
                f"NIQE score too high: {niqe_score:.2f} (threshold: 8.0). "
                f"Image quality may be degraded."
            )
            result_success = False
        else:
            comments.append(f"NIQE score acceptable: {niqe_score:.2f}")
        
        # Check 10: Verify image contains actual content (not uniform)
        # Check multiple regions to ensure content preservation
        h, w = img_array.shape[:2]
        regions_checked = 0
        regions_with_content = 0
        
        for i in range(0, h, h // 4):
            for j in range(0, w, w // 4):
                region = img_array[i:min(i+100, h), j:min(j+100, w)]
                if region.size > 0 and np.std(region) > 10.0:
                    regions_with_content += 1
                regions_checked += 1
        
        if regions_with_content < regions_checked * 0.5:
            comments.append(
                f"Image may be blank or severely degraded "
                f"({regions_with_content}/{regions_checked} regions have content)"
            )
            result_success = False
        else:
            comments.append(
                f"Image contains content in {regions_with_content}/{regions_checked} regions"
            )
        
    except Exception as e:
        comments.append(f"Unexpected error during validation: {str(e)}")
        process_success = False
        result_success = False
    
    return process_success, result_success, comments


def main():
    parser = argparse.ArgumentParser(
        description="Validate DeScratch restoration output"
    )
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    
    args = parser.parse_args()
    
    process_success, result_success, comments = validate_output(
        args.output, args.result
    )
    
    # Write result as JSON line
    result_data = {
        "Process": process_success,
        "Result": result_success,
        "comments": " | ".join(comments)
    }
    
    with open(args.result, "a") as f:
        f.write(json.dumps(result_data) + "\n")
    
    sys.exit(0)


if __name__ == "__main__":
    main()
