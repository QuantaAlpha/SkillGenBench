#!/usr/bin/env python3
"""
CLI validation script for Diffusers_gen05: Super-resolution upscaling task.
Validates 4x upscaling from 2560×1440 to 10240×5760 using stable diffusion.
"""

import argparse
import json
import sys
import os
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate super-resolution upscaling output")
    parser.add_argument("--output", required=True, help="Path to output image file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to input image for comparison")
    args = parser.parse_args()

    result = {"Process": False, "Result": False, "comments": ""}
    comments = []

    try:
        # Import required libraries
        try:
            from PIL import Image
            import numpy as np
        except ImportError as e:
            result["comments"] = f"Missing required library: {e}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check if output file exists
        if not os.path.exists(args.output):
            result["comments"] = "Output file does not exist"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        result["Process"] = True

        # Check file size (15-50 MB range)
        file_size_mb = os.path.getsize(args.output) / (1024 * 1024)
        if file_size_mb < 15:
            comments.append(f"File size too small: {file_size_mb:.2f} MB (expected 15-50 MB)")
        elif file_size_mb > 50:
            comments.append(f"File size too large: {file_size_mb:.2f} MB (expected 15-50 MB)")

        # Validate image can be opened (image_open metric)
        try:
            output_img = Image.open(args.output)
        except Exception as e:
            result["comments"] = f"Failed to open output image: {e}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Validate image dimensions (image_dimensions metric)
        expected_width = 10240
        expected_height = 5760
        expected_mode = "RGB"
        expected_channels = 3

        if output_img.width != expected_width:
            comments.append(f"Width mismatch: {output_img.width} (expected {expected_width})")
        if output_img.height != expected_height:
            comments.append(f"Height mismatch: {output_img.height} (expected {expected_height})")
        if output_img.mode != expected_mode:
            comments.append(f"Mode mismatch: {output_img.mode} (expected {expected_mode})")

        # Check if it's a valid PNG
        if output_img.format != "PNG":
            comments.append(f"Format is not PNG: {output_img.format}")

        # Validate histogram similarity against input (histogram_similarity metric)
        if args.groundtruth and os.path.exists(args.groundtruth):
            try:
                input_img = Image.open(args.groundtruth)
                
                # Verify input dimensions are 2560×1440 (4x scaling check)
                if input_img.width != 2560 or input_img.height != 1440:
                    comments.append(f"Input image dimensions unexpected: {input_img.width}×{input_img.height} (expected 2560×1440)")
                
                # Convert both to RGB if needed
                if input_img.mode != "RGB":
                    input_img = input_img.convert("RGB")
                if output_img.mode != "RGB":
                    output_img = output_img.convert("RGB")
                
                # Calculate histogram similarity
                input_arr = np.array(input_img)
                output_arr = np.array(output_img)
                
                # Compute normalized histograms for each channel
                hist_similarity_scores = []
                for channel in range(3):
                    input_hist, _ = np.histogram(input_arr[:, :, channel], bins=256, range=(0, 256), density=True)
                    output_hist, _ = np.histogram(output_arr[:, :, channel], bins=256, range=(0, 256), density=True)
                    
                    # Compute correlation coefficient between histograms
                    correlation = np.corrcoef(input_hist, output_hist)[0, 1]
                    hist_similarity_scores.append(correlation)
                
                avg_hist_similarity = np.mean(hist_similarity_scores)
                
                # Threshold is 0.85 (corresponds to 15% tolerance)
                if avg_hist_similarity < 0.85:
                    comments.append(f"Histogram similarity too low: {avg_hist_similarity:.3f} (expected >= 0.85)")
                
                # SKILL GAP CHECK: Verify that proper latent diffusion was used
                # Check for artifacts that indicate improper noise_level or guidance_scale
                # by examining local variance patterns that differ from simple interpolation
                
                # Downsample output to input size for comparison
                output_downsampled = output_img.resize((input_img.width, input_img.height), Image.LANCZOS)
                output_down_arr = np.array(output_downsampled)
                
                # Calculate mean pixel values per channel
                input_means = np.mean(input_arr, axis=(0, 1))
                output_down_means = np.mean(output_down_arr, axis=(0, 1))
                
                # Check if mean values are within 15% tolerance
                for i, (inp_mean, out_mean) in enumerate(zip(input_means, output_down_means)):
                    relative_diff = abs(inp_mean - out_mean) / (inp_mean + 1e-6)
                    if relative_diff > 0.15:
                        comments.append(f"Channel {i} mean value differs by {relative_diff*100:.1f}% (expected <= 15%)")
                
                # Additional check: Verify enhanced detail vs simple interpolation
                # Calculate local variance in high-frequency regions
                # Proper SD upscaling should have higher local variance than naive interpolation
                from scipy import ndimage
                
                # Apply Laplacian to detect edges/details
                output_gray = np.mean(output_arr, axis=2)
                laplacian = ndimage.laplace(output_gray)
                detail_variance = np.var(laplacian)
                
                # For a 10240×5760 image with proper SD upscaling, detail variance should be substantial
                # Simple interpolation would have much lower variance
                if detail_variance < 100:  # Empirical threshold for proper upscaling
                    comments.append(f"Low detail variance ({detail_variance:.1f}), may indicate simple interpolation rather than latent diffusion upscaling")
                
            except Exception as e:
                comments.append(f"Error comparing with input image: {e}")

        # Calculate NIQE score (niqe metric)
        try:
            # NIQE calculation requires specific implementation
            # Using a simplified perceptual quality check based on sharpness and noise
            output_arr = np.array(output_img)
            gray = np.mean(output_arr, axis=2)
            
            # Calculate sharpness using Laplacian variance
            from scipy import ndimage
            laplacian = ndimage.laplace(gray)
            sharpness = np.var(laplacian)
            
            # Estimate NIQE-like score (lower is better)
            # For high-quality upscaled images, we expect good sharpness
            # Simplified heuristic: normalize sharpness to approximate NIQE range
            estimated_niqe = max(0, 10 - np.log10(sharpness + 1))
            
            if estimated_niqe > 6.0:
                comments.append(f"Estimated NIQE score too high: {estimated_niqe:.2f} (expected <= 6.0)")
                
        except Exception as e:
            comments.append(f"Error calculating quality metrics: {e}")

        # Determine final result
        if len(comments) == 0:
            result["Result"] = True
            result["comments"] = "All validation checks passed"
        else:
            result["Result"] = False
            result["comments"] = "; ".join(comments)

    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Unexpected error: {e}"

    # Write result
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")

    sys.exit(0)

if __name__ == "__main__":
    main()
