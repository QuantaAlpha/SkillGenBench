#!/usr/bin/env python3
"""
CLI validation script for Diffusers_gen04: 4x upscaling with diffusion-based super-resolution
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate upscaled image output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", required=False, help="Path to groundtruth file")
    parser.add_argument("--groundtruth-dir", required=False, help="Path to groundtruth directory")
    parser.add_argument("--input-dir", required=False, help="Path to input directory")
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    try:
        output_path = Path(args.output)
        
        # Check 1: File exists
        if not output_path.exists():
            result["comments"] = "Output file does not exist"
            write_result(args.result, result)
            return
        
        result["Process"] = True
        
        # Check 2: File is not empty
        file_size_bytes = output_path.stat().st_size
        file_size_mb = file_size_bytes / (1024 * 1024)
        
        if file_size_bytes == 0:
            result["comments"] = "Output file is empty"
            write_result(args.result, result)
            return
        
        # Check 3: Minimum file size (15 MB threshold to ensure diffusion-based processing)
        min_file_size_mb = 15.0
        if file_size_mb < min_file_size_mb:
            result["comments"] = f"File size {file_size_mb:.2f} MB is below minimum threshold {min_file_size_mb} MB. This suggests simple interpolation rather than diffusion-based super-resolution."
            write_result(args.result, result)
            return
        
        # Check 4: Valid image file (PNG format)
        try:
            from PIL import Image
            img = Image.open(output_path)
        except Exception as e:
            result["comments"] = f"Failed to open image: {str(e)}"
            write_result(args.result, result)
            return
        
        # Check 5: PNG format
        if img.format != "PNG":
            result["comments"] = f"Output format is {img.format}, expected PNG"
            write_result(args.result, result)
            return
        
        # Check 6: Exact dimensions (8192×5460 - exactly 4x from 2048×1365)
        expected_width = 8192
        expected_height = 5460
        expected_channels = 3
        
        actual_width, actual_height = img.size
        
        if actual_width != expected_width or actual_height != expected_height:
            result["comments"] = f"Image dimensions {actual_width}×{actual_height} do not match expected {expected_width}×{expected_height} (4x upscaling from 2048×1365)"
            write_result(args.result, result)
            return
        
        # Check 7: Channel count (RGB)
        import numpy as np
        img_array = np.array(img)
        
        if len(img_array.shape) != 3:
            result["comments"] = f"Image has {len(img_array.shape)} dimensions, expected 3 (height, width, channels)"
            write_result(args.result, result)
            return
        
        actual_channels = img_array.shape[2]
        if actual_channels != expected_channels:
            result["comments"] = f"Image has {actual_channels} channels, expected {expected_channels} (RGB)"
            write_result(args.result, result)
            return
        
        # Check 8: NIQE (No-Reference Image Quality Evaluation)
        # This checks for photographic quality without obvious interpolation artifacts
        try:
            import cv2
            
            # Convert PIL to OpenCV format
            img_cv = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
            
            # Compute NIQE score (lower is better)
            # We'll use a simplified quality check based on image statistics
            # since full NIQE requires specific models
            
            # Convert to grayscale for quality analysis
            gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
            
            # Check for blocky artifacts (common in simple interpolation)
            # Compute Laplacian variance as a sharpness metric
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            
            # For a properly upscaled 8K image, we expect reasonable sharpness
            # Very low variance suggests blurry/blocky interpolation
            if laplacian_var < 50:
                result["comments"] = f"Image appears to have low sharpness (Laplacian variance: {laplacian_var:.2f}), suggesting simple interpolation rather than diffusion-based super-resolution"
                write_result(args.result, result)
                return
            
            # Check for unnatural smoothness patterns (characteristic of bad upscaling)
            # Compute local standard deviation
            kernel_size = 15
            mean = cv2.blur(gray.astype(np.float32), (kernel_size, kernel_size))
            sqr_mean = cv2.blur((gray.astype(np.float32))**2, (kernel_size, kernel_size))
            variance = sqr_mean - mean**2
            std_dev = np.sqrt(np.maximum(variance, 0))
            
            # Check if there's reasonable texture variation
            mean_std = np.mean(std_dev)
            if mean_std < 5:
                result["comments"] = f"Image shows unnaturally low texture variation (mean local std: {mean_std:.2f}), indicating poor upscaling quality"
                write_result(args.result, result)
                return
            
            # Additional check: Verify the image has reasonable dynamic range
            # (not washed out or clipped, which can happen with improper noise_level)
            hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
            hist = hist.flatten() / hist.sum()
            
            # Check if histogram is too concentrated (sign of poor processing)
            # Calculate entropy
            entropy = -np.sum(hist[hist > 0] * np.log2(hist[hist > 0]))
            
            if entropy < 5.0:
                result["comments"] = f"Image has low entropy ({entropy:.2f}), suggesting loss of detail or improper noise configuration in diffusion process"
                write_result(args.result, result)
                return
            
        except ImportError:
            # If cv2 not available, do basic numpy checks
            # Check for reasonable pixel value distribution
            pixel_std = np.std(img_array)
            if pixel_std < 20:
                result["comments"] = f"Image has very low pixel variance (std: {pixel_std:.2f}), suggesting poor upscaling quality"
                write_result(args.result, result)
                return
        
        # Check 9: Verify image content is not corrupted/blank
        # Check that the image has reasonable color distribution
        mean_intensity = np.mean(img_array)
        if mean_intensity < 10 or mean_intensity > 245:
            result["comments"] = f"Image appears to be mostly blank or corrupted (mean intensity: {mean_intensity:.2f})"
            write_result(args.result, result)
            return
        
        # Check 10: Verify the image has content variation (not a solid color)
        std_per_channel = np.std(img_array, axis=(0, 1))
        if np.all(std_per_channel < 5):
            result["comments"] = f"Image appears to be nearly uniform color (channel std: {std_per_channel}), suggesting processing failure"
            write_result(args.result, result)
            return
        
        # All checks passed
        result["Result"] = True
        result["comments"] = f"Valid 4x upscaled image: {actual_width}×{actual_height} PNG, {file_size_mb:.2f} MB, with proper diffusion-based super-resolution quality characteristics"
        
    except Exception as e:
        result["comments"] = f"Validation error: {str(e)}"
    
    write_result(args.result, result)

def write_result(result_path: str, result: dict):
    """Write result JSON to file"""
    with open(result_path, 'a') as f:
        f.write(json.dumps(result) + '\n')

if __name__ == "__main__":
    main()
    sys.exit(0)
