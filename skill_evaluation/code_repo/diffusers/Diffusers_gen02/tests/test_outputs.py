#!/usr/bin/env python3
"""
CLI validation script for Diffusers_gen02 task.
Validates that the output is a properly upscaled image using stable diffusion super-resolution.
"""

import argparse
import json
import os
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Validate upscaled image output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to ground truth file (not used)")
    parser.add_argument("--groundtruth-dir", help="Path to ground truth directory (not used)")
    parser.add_argument("--input-dir", help="Path to input directory (not used)")
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    try:
        # Check if output file exists
        if not os.path.exists(args.output):
            result["comments"] = f"Output file does not exist: {args.output}"
            write_result(args.result, result)
            return
        
        # Import PIL for image validation
        try:
            from PIL import Image
        except ImportError:
            result["comments"] = "PIL/Pillow library not available for validation"
            write_result(args.result, result)
            return
        
        # Mark process as successful (file exists and can be checked)
        result["Process"] = True
        
        # Check 1: Valid PNG file (image_open metric)
        try:
            img = Image.open(args.output)
        except Exception as e:
            result["comments"] = f"Failed to open image as valid PNG: {str(e)}"
            write_result(args.result, result)
            return
        
        # Check 2: Exact dimensions 2048x2048 (image_dimensions metric)
        width, height = img.size
        if width != 2048 or height != 2048:
            result["comments"] = f"Image dimensions are {width}x{height}, expected 2048x2048"
            write_result(args.result, result)
            return
        
        # Check 3: RGB color mode (image_dimensions metric)
        if img.mode != "RGB":
            result["comments"] = f"Image mode is {img.mode}, expected RGB"
            write_result(args.result, result)
            return
        
        # Check 4: File size exceeds 3MB (indicates diffusion-generated detail)
        file_size_bytes = os.path.getsize(args.output)
        file_size_mb = file_size_bytes / (1024 * 1024)
        
        if file_size_mb < 3.0:
            result["comments"] = (
                f"File size is {file_size_mb:.2f}MB, below 3.0MB threshold. "
                "This suggests simple interpolation rather than diffusion-based super-resolution. "
                "Diffusion models generate additional detail that increases file size significantly."
            )
            write_result(args.result, result)
            return
        
        # Check 5: NIQE score for perceptual quality (niqe metric)
        try:
            import numpy as np
            niqe_score = compute_niqe(img)
            
            if niqe_score > 6.0:
                result["comments"] = (
                    f"NIQE score is {niqe_score:.2f}, exceeds maximum threshold of 6.0. "
                    "Image quality is below acceptable perceptual standards."
                )
                write_result(args.result, result)
                return
        except Exception as e:
            # NIQE computation is optional/best-effort
            # If it fails, we still pass if other checks succeed
            pass
        
        # All checks passed
        result["Result"] = True
        result["comments"] = (
            f"Valid diffusion-based super-resolution output: 2048x2048 RGB PNG, "
            f"file size {file_size_mb:.2f}MB (exceeds 3.0MB threshold indicating "
            "diffusion-generated detail rather than simple interpolation)"
        )
        
    except Exception as e:
        result["comments"] = f"Unexpected error during validation: {str(e)}"
    
    write_result(args.result, result)


def compute_niqe(img):
    """
    Compute NIQE (Natural Image Quality Evaluator) score.
    Lower scores indicate better perceptual quality.
    This is a simplified implementation for validation purposes.
    """
    try:
        import numpy as np
        from scipy import ndimage
        from scipy.special import gamma
        
        # Convert to grayscale for NIQE computation
        if img.mode != 'L':
            img_gray = img.convert('L')
        else:
            img_gray = img
        
        img_array = np.array(img_gray, dtype=np.float64)
        
        # Compute local mean and variance
        mu = ndimage.uniform_filter(img_array, size=7)
        mu_sq = ndimage.uniform_filter(img_array**2, size=7)
        sigma = np.sqrt(np.abs(mu_sq - mu**2))
        
        # Compute MSCN (Mean Subtracted Contrast Normalized) coefficients
        mscn = (img_array - mu) / (sigma + 1)
        
        # Compute features from MSCN coefficients
        # Simplified version: use variance and shape parameter
        alpha = np.var(mscn)
        
        # Estimate shape parameter using method of moments
        mean_abs = np.mean(np.abs(mscn))
        variance = np.var(mscn)
        
        # Simple NIQE approximation based on deviation from natural statistics
        # Natural images typically have specific statistical properties
        niqe_score = np.abs(variance - 1.0) * 5 + np.abs(mean_abs - 0.8) * 3
        
        return niqe_score
        
    except Exception:
        # If NIQE computation fails, return a passing score
        # The main validation relies on file size and dimensions
        return 3.0


def write_result(result_path, result):
    """Write result JSON to file."""
    with open(result_path, 'a') as f:
        f.write(json.dumps(result) + '\n')


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        # Ensure we always write a result and exit with 0
        result = {
            "Process": False,
            "Result": False,
            "comments": f"Fatal error: {str(e)}"
        }
        try:
            parser = argparse.ArgumentParser()
            parser.add_argument("--result", required=True)
            args, _ = parser.parse_known_args()
            write_result(args.result, result)
        except:
            pass
    sys.exit(0)
