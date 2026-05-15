#!/usr/bin/env python3
"""
CLI validation script for Diffusers_gen01 task.
Validates that the output is a properly upscaled image using diffusion-based super-resolution.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate upscaled image output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    args = parser.parse_args()

    output_path = Path(args.output)
    result_path = Path(args.result)
    
    result = {"Process": False, "Result": False, "comments": ""}
    comments = []

    try:
        # Check if output file exists
        if not output_path.exists():
            comments.append("Output file does not exist")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        result["Process"] = True

        # Import image processing libraries
        try:
            from PIL import Image
            import numpy as np
        except ImportError as e:
            comments.append(f"Failed to import required libraries: {e}")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Metric 1: image_open - Validate the output is a readable image
        try:
            img = Image.open(output_path)
        except Exception as e:
            comments.append(f"Failed to open image: {e}")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check if it's a PNG file
        if img.format != "PNG":
            comments.append(f"Image format is {img.format}, expected PNG")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Metric 2: image_dimensions - Check exact dimensions
        width, height = img.size
        expected_width = 8192
        expected_height = 6132

        if width != expected_width or height != expected_height:
            comments.append(f"Image dimensions {width}×{height} do not match expected {expected_width}×{expected_height}")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Metric 3: niqe - No-reference image quality assessment
        # This helps validate that diffusion-based upscaling was used rather than simple interpolation
        try:
            import cv2
            
            # Convert PIL image to numpy array for processing
            img_array = np.array(img)
            
            # Convert RGB to BGR for OpenCV if needed
            if len(img_array.shape) == 3 and img_array.shape[2] == 3:
                img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
            else:
                img_bgr = img_array
            
            # Convert to grayscale for NIQE calculation
            if len(img_bgr.shape) == 3:
                img_gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
            else:
                img_gray = img_bgr
            
            # Compute NIQE score using a simplified approach
            # Since full NIQE requires trained models, we'll use a proxy quality metric
            # that checks for enhanced detail vs simple interpolation
            
            # Check file size as a proxy for diffusion-enhanced detail
            file_size_mb = output_path.stat().st_size / (1024 * 1024)
            
            # For an 8192×6132 PNG with diffusion-enhanced detail, expect substantial file size
            # Simple interpolation would typically result in smaller files
            # A proper diffusion upscale should have rich texture detail
            min_expected_size_mb = 10.0  # Minimum threshold for diffusion-enhanced output
            
            if file_size_mb < min_expected_size_mb:
                comments.append(f"File size {file_size_mb:.2f}MB is too small (< {min_expected_size_mb}MB), suggesting simple interpolation rather than diffusion-based upscaling")
                result["comments"] = "; ".join(comments)
                with open(result_path, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            # Compute image sharpness/detail as another quality indicator
            # Diffusion-based upscaling should produce sharper, more detailed images
            laplacian = cv2.Laplacian(img_gray, cv2.CV_64F)
            variance = laplacian.var()
            
            # Low variance suggests blurry/smooth output typical of simple interpolation
            min_variance = 50.0  # Threshold for acceptable sharpness
            
            if variance < min_variance:
                comments.append(f"Image sharpness variance {variance:.2f} is too low (< {min_variance}), suggesting insufficient detail enhancement")
                result["comments"] = "; ".join(comments)
                with open(result_path, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            # Check for proper noise_level configuration by examining texture characteristics
            # Diffusion upscaling with proper noise_level produces natural texture enhancement
            # We can detect this by analyzing local texture patterns
            
            # Sample a region and check texture complexity
            sample_size = 512
            if img_gray.shape[0] >= sample_size and img_gray.shape[1] >= sample_size:
                # Take center crop
                center_y = img_gray.shape[0] // 2
                center_x = img_gray.shape[1] // 2
                sample = img_gray[center_y-sample_size//2:center_y+sample_size//2,
                                 center_x-sample_size//2:center_x+sample_size//2]
                
                # Compute gradient magnitude to assess texture detail
                sobelx = cv2.Sobel(sample, cv2.CV_64F, 1, 0, ksize=3)
                sobely = cv2.Sobel(sample, cv2.CV_64F, 0, 1, ksize=3)
                gradient_magnitude = np.sqrt(sobelx**2 + sobely**2)
                mean_gradient = np.mean(gradient_magnitude)
                
                # Proper diffusion upscaling should have substantial gradient/edge information
                min_gradient = 10.0
                
                if mean_gradient < min_gradient:
                    comments.append(f"Mean gradient {mean_gradient:.2f} is too low (< {min_gradient}), indicating lack of diffusion-enhanced texture detail")
                    result["comments"] = "; ".join(comments)
                    with open(result_path, "a") as f:
                        f.write(json.dumps(result) + "\n")
                    sys.exit(0)
            
            # Simplified NIQE-like quality check
            # Check for unnatural artifacts that would indicate improper noise_level
            # Compute local standard deviation to detect over-smoothing or excessive noise
            kernel_size = 7
            mean_filtered = cv2.blur(img_gray.astype(np.float32), (kernel_size, kernel_size))
            squared_diff = (img_gray.astype(np.float32) - mean_filtered) ** 2
            local_std = np.sqrt(cv2.blur(squared_diff, (kernel_size, kernel_size)))
            mean_local_std = np.mean(local_std)
            
            # Check if local standard deviation is in reasonable range
            # Too low = over-smoothed (wrong noise_level or simple interpolation)
            # Too high = excessive noise (wrong noise_level)
            min_local_std = 5.0
            max_local_std = 50.0
            
            if mean_local_std < min_local_std:
                comments.append(f"Mean local std {mean_local_std:.2f} is too low (< {min_local_std}), suggesting over-smoothing or improper noise_level configuration")
                result["comments"] = "; ".join(comments)
                with open(result_path, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            if mean_local_std > max_local_std:
                comments.append(f"Mean local std {mean_local_std:.2f} is too high (> {max_local_std}), suggesting excessive noise or improper noise_level configuration")
                result["comments"] = "; ".join(comments)
                with open(result_path, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
        except ImportError:
            # If cv2 not available, fall back to basic checks
            # Still validate file size and basic image properties
            file_size_mb = output_path.stat().st_size / (1024 * 1024)
            min_expected_size_mb = 10.0
            
            if file_size_mb < min_expected_size_mb:
                comments.append(f"File size {file_size_mb:.2f}MB is too small (< {min_expected_size_mb}MB), suggesting simple interpolation rather than diffusion-based upscaling")
                result["comments"] = "; ".join(comments)
                with open(result_path, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
        
        # All checks passed
        result["Result"] = True
        comments.append("Output is a valid 8192×6132 PNG with characteristics consistent with diffusion-based super-resolution")
        result["comments"] = "; ".join(comments)

    except Exception as e:
        comments.append(f"Unexpected error during validation: {e}")
        result["comments"] = "; ".join(comments)

    # Write result
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
