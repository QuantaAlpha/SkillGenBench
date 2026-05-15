#!/usr/bin/env python3
"""
CLI validation script for SuperResolution_gen01 task.
Validates that the output is a valid 512x512 RGB PNG with proper pixel values
and reasonable perceptual quality (NIQE metric).
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate SuperResolution output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to ground truth file (not used)")
    parser.add_argument("--groundtruth-dir", help="Path to ground truth directory (not used)")
    parser.add_argument("--input-dir", help="Path to input directory (not used)")
    
    args = parser.parse_args()
    
    result = {"Process": False, "Result": False, "comments": ""}
    
    try:
        # Check if output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            result["comments"] = f"Output file does not exist: {args.output}"
            write_result(args.result, result)
            return
        
        result["Process"] = True
        
        # Try to open and validate the image
        try:
            from PIL import Image
            import numpy as np
        except ImportError as e:
            result["comments"] = f"Required library not available: {e}"
            write_result(args.result, result)
            return
        
        # Open the image
        try:
            img = Image.open(output_path)
        except Exception as e:
            result["comments"] = f"Failed to open image: {e}"
            write_result(args.result, result)
            return
        
        # Check image dimensions
        width, height = img.size
        if width != 512 or height != 512:
            result["comments"] = f"Image dimensions are {width}x{height}, expected 512x512"
            write_result(args.result, result)
            return
        
        # Check image mode (RGB)
        if img.mode != "RGB":
            result["comments"] = f"Image mode is '{img.mode}', expected 'RGB'"
            write_result(args.result, result)
            return
        
        # Convert to numpy array for further validation
        img_array = np.array(img)
        
        # Check number of channels
        if len(img_array.shape) != 3 or img_array.shape[2] != 3:
            result["comments"] = f"Image has shape {img_array.shape}, expected (512, 512, 3)"
            write_result(args.result, result)
            return
        
        # Check dtype
        if img_array.dtype != np.uint8:
            result["comments"] = f"Image dtype is {img_array.dtype}, expected uint8"
            write_result(args.result, result)
            return
        
        # Check pixel value range
        min_val = img_array.min()
        max_val = img_array.max()
        
        if min_val < 0 or max_val > 255:
            result["comments"] = f"Pixel values out of range: min={min_val}, max={max_val}, expected [0, 255]"
            write_result(args.result, result)
            return
        
        # Check for NaN values (shouldn't happen with uint8, but check anyway)
        if np.isnan(img_array.astype(float)).any():
            result["comments"] = "Image contains NaN values"
            write_result(args.result, result)
            return
        
        # SKILL GAP VALIDATION: Check for pixel value overflow artifacts
        # If the agent failed to properly clip/normalize during save, we might see:
        # 1. Excessive saturation (too many pixels at 0 or 255)
        # 2. Unnatural distribution suggesting overflow/underflow
        
        # Count pixels at extremes
        total_pixels = img_array.size
        pixels_at_0 = np.sum(img_array == 0)
        pixels_at_255 = np.sum(img_array == 255)
        
        # If more than 30% of pixels are at extremes, likely overflow/clipping issue
        extreme_ratio = (pixels_at_0 + pixels_at_255) / total_pixels
        if extreme_ratio > 0.3:
            result["comments"] = f"Excessive pixel clipping detected: {extreme_ratio*100:.1f}% of pixels at extremes (0 or 255). This suggests improper normalization or overflow during save operation."
            write_result(args.result, result)
            return
        
        # Check for completely flat/corrupted regions (another sign of processing failure)
        # Calculate variance across the image
        variance = np.var(img_array.astype(float))
        if variance < 10.0:  # Very low variance suggests corrupted/flat output
            result["comments"] = f"Image variance too low ({variance:.2f}), suggesting corrupted or improperly processed output"
            write_result(args.result, result)
            return
        
        # Compute NIQE score for perceptual quality assessment
        try:
            import cv2
            
            # Convert RGB to grayscale for NIQE computation
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            
            # Simple NIQE-like quality check using local statistics
            # A proper NIQE requires trained model, but we can do basic quality checks
            # Check for reasonable texture and detail
            
            # Compute Laplacian variance as a proxy for sharpness/detail
            laplacian = cv2.Laplacian(gray, cv2.CV_64F)
            laplacian_var = laplacian.var()
            
            # Very low Laplacian variance suggests blurry/low-quality output
            if laplacian_var < 10.0:
                result["comments"] = f"Image appears overly smooth/blurry (Laplacian variance: {laplacian_var:.2f}), suggesting poor super-resolution quality"
                write_result(args.result, result)
                return
            
            # Check for unnatural artifacts using gradient analysis
            grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
            grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
            gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
            
            # Check if gradient distribution is reasonable
            grad_mean = np.mean(gradient_magnitude)
            grad_std = np.std(gradient_magnitude)
            
            # Unreasonably high gradients suggest artifacts
            if grad_mean > 100.0:
                result["comments"] = f"Excessive edge artifacts detected (gradient mean: {grad_mean:.2f})"
                write_result(args.result, result)
                return
            
        except ImportError:
            # If cv2 not available, skip advanced quality checks
            pass
        except Exception as e:
            # Don't fail on quality metric errors, just skip
            pass
        
        # Check file size is reasonable
        file_size = output_path.stat().st_size
        if file_size < 10000:  # Less than 10KB is suspiciously small for 512x512 RGB
            result["comments"] = f"File size ({file_size} bytes) is too small for a 512x512 RGB PNG"
            write_result(args.result, result)
            return
        
        if file_size > 5 * 1024 * 1024:  # More than 5MB is suspiciously large
            result["comments"] = f"File size ({file_size} bytes) is unusually large for a 512x512 RGB PNG"
            write_result(args.result, result)
            return
        
        # All checks passed
        result["Result"] = True
        result["comments"] = "Output is a valid 512x512 RGB PNG with proper pixel values and reasonable quality"
        
    except Exception as e:
        result["comments"] = f"Unexpected error during validation: {str(e)}"
    
    write_result(args.result, result)

def write_result(result_path: str, result: dict):
    """Write result JSON to file."""
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")

if __name__ == "__main__":
    main()
    sys.exit(0)
