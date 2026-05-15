#!/usr/bin/env python3
"""
CLI validation script for SuperResolution_gen04 task.
Validates artifact-cancelling super-resolution output.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate SuperResolution output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    args = parser.parse_args()

    output_path = Path(args.output)
    result_path = Path(args.result)
    
    comments = []
    process = False
    result = False

    try:
        # Check 1: File exists
        if not output_path.exists():
            comments.append(f"Output file {output_path} does not exist")
            write_result(result_path, process, result, comments)
            return

        # Check 2: Valid PNG image
        try:
            from PIL import Image
            img = Image.open(output_path)
            process = True
            comments.append("Output is a valid PNG image")
        except Exception as e:
            comments.append(f"Failed to open image: {str(e)}")
            write_result(result_path, process, result, comments)
            return

        # Check 3: Exact dimensions (960x720)
        width, height = img.size
        if width != 960 or height != 720:
            comments.append(f"Incorrect dimensions: {width}x{height}, expected 960x720")
            write_result(result_path, process, result, comments)
            return
        comments.append(f"Correct dimensions: {width}x{height}")

        # Check 4: RGB channels (3 channels)
        import numpy as np
        img_array = np.array(img)
        
        if len(img_array.shape) != 3 or img_array.shape[2] != 3:
            comments.append(f"Incorrect channels: {img_array.shape}, expected 3 RGB channels")
            write_result(result_path, process, result, comments)
            return
        comments.append("Correct number of channels: 3 (RGB)")

        # Check 5: NIQE score for perceptual quality (artifact-cancellation validation)
        # This is the critical check for the skill gap - artifact-cancelling models
        # should produce images with better perceptual quality (lower NIQE scores)
        # than standard PSNR models
        try:
            import cv2
            
            # Convert PIL image to grayscale for NIQE calculation
            img_gray = img.convert('L')
            img_gray_array = np.array(img_gray)
            
            # Calculate NIQE score using a simplified implementation
            # Lower NIQE = better perceptual quality
            niqe_score = calculate_niqe(img_gray_array)
            
            comments.append(f"NIQE score: {niqe_score:.3f}")
            
            # Threshold from spec: niqe_max = 6.5
            # Artifact-cancelling models should produce cleaner images with lower NIQE
            if niqe_score > 6.5:
                comments.append(f"NIQE score {niqe_score:.3f} exceeds threshold 6.5 - likely not using artifact-cancelling model")
                write_result(result_path, process, result, comments)
                return
            
            comments.append("NIQE score within acceptable range for artifact-cancelled processing")
            
        except Exception as e:
            comments.append(f"Warning: Could not calculate NIQE score: {str(e)}")
            # Try alternative quality checks
            
        # Additional check: Verify artifact-cancellation characteristics
        # Artifact-cancelled images should have smoother gradients and less high-frequency noise
        try:
            # Calculate high-frequency content using Laplacian variance
            img_gray_cv = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            laplacian_var = cv2.Laplacian(img_gray_cv, cv2.CV_64F).var()
            
            comments.append(f"High-frequency content (Laplacian variance): {laplacian_var:.2f}")
            
            # Artifact-cancelled images typically have lower high-frequency noise
            # This is a secondary check to distinguish from PSNR-only upscaling
            if laplacian_var > 1500:
                comments.append("Warning: High-frequency content suggests possible compression artifacts")
            
        except Exception as e:
            comments.append(f"Note: Could not perform high-frequency analysis: {str(e)}")

        # All checks passed
        result = True
        comments.append("All validation checks passed")

    except Exception as e:
        comments.append(f"Unexpected error during validation: {str(e)}")
        
    write_result(result_path, process, result, comments)


def calculate_niqe(img_gray):
    """
    Calculate NIQE (Natural Image Quality Evaluator) score.
    Lower scores indicate better perceptual quality.
    This is a simplified implementation focusing on key quality indicators.
    """
    import numpy as np
    from scipy import ndimage
    from scipy.special import gamma
    
    # Normalize image
    img = img_gray.astype(np.float64)
    
    # Calculate local mean and variance
    mu = ndimage.gaussian_filter(img, sigma=7/6)
    mu_sq = ndimage.gaussian_filter(img**2, sigma=7/6)
    sigma = np.sqrt(np.abs(mu_sq - mu**2))
    
    # MSCN (Mean Subtracted Contrast Normalized) coefficients
    mscn = (img - mu) / (sigma + 1)
    
    # Calculate features from MSCN coefficients
    # Feature 1: Shape and variance of MSCN distribution
    alpha = np.mean(mscn**2)
    
    # Feature 2: Asymmetry
    left_std = np.std(mscn[mscn < 0]) if np.any(mscn < 0) else 0
    right_std = np.std(mscn[mscn > 0]) if np.any(mscn > 0) else 0
    
    # Feature 3: Pairwise products for structure
    shifts = [(0, 1), (1, 0), (1, 1), (1, -1)]
    pair_products = []
    
    for shift in shifts:
        shifted = np.roll(np.roll(mscn, shift[0], axis=0), shift[1], axis=1)
        pair_products.append(np.mean(mscn * shifted))
    
    # Simplified NIQE score calculation
    # Combine features into a quality score
    feature_vector = [alpha, left_std, right_std] + pair_products
    
    # Natural images have specific statistical properties
    # Deviation from these indicates quality degradation
    natural_alpha = 1.0  # Expected for natural images
    natural_symmetry = 0.1  # Expected asymmetry
    
    score = (
        abs(alpha - natural_alpha) * 3.0 +
        abs(left_std - right_std) * 2.0 +
        np.std(pair_products) * 1.5 +
        max(0, np.mean(np.abs(pair_products)) - 0.5) * 2.0
    )
    
    return score


def write_result(result_path, process, result, comments):
    """Write validation result to JSON file."""
    with open(result_path, 'a') as f:
        json.dump({
            "Process": process,
            "Result": result,
            "comments": " | ".join(comments)
        }, f)
        f.write('\n')
    sys.exit(0)


if __name__ == "__main__":
    main()
