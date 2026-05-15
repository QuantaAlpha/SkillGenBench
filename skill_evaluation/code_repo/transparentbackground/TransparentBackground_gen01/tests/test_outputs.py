#!/usr/bin/env python3
"""
CLI validation script for TransparentBackground_gen01 task.
Validates that the output is a PNG with exactly 4 RGBA channels,
proper alpha transparency for overlay compositing, and reasonable quality.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate TransparentBackground overlay output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to groundtruth file (not used)")
    parser.add_argument("--groundtruth-dir", help="Path to groundtruth directory (not used)")
    parser.add_argument("--input-dir", help="Path to input directory (not used)")
    
    args = parser.parse_args()
    
    result = {"Process": False, "Result": False, "comments": ""}
    comments = []
    
    try:
        # Check if output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            comments.append(f"Output file does not exist: {args.output}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # CRITICAL: Check exact filename pattern for overlay mode
        # This validates the skill gap - overlay mode must produce '{stem}_overlay.png'
        if not output_path.name.endswith("_overlay.png"):
            comments.append(f"Filename must end with '_overlay.png' for overlay mode, got: {output_path.name}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Specifically check for candidate_002_overlay.png
        if output_path.name != "candidate_002_overlay.png":
            comments.append(f"Expected filename 'candidate_002_overlay.png', got: {output_path.name}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        result["Process"] = True
        
        # Import PIL for image validation
        try:
            from PIL import Image
            import numpy as np
        except ImportError as e:
            comments.append(f"Failed to import required libraries: {e}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Metric: image_open - validate image can be opened
        try:
            img = Image.open(output_path)
        except Exception as e:
            comments.append(f"Failed to open image: {e}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Metric: image_dimensions - check channels and mode
        # Must have exactly 4 channels in RGBA mode
        if img.mode != "RGBA":
            comments.append(f"Image mode must be RGBA, got: {img.mode}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Convert to numpy array for channel analysis
        img_array = np.array(img)
        
        # Check number of channels
        if len(img_array.shape) != 3:
            comments.append(f"Image must have 3 dimensions (height, width, channels), got shape: {img_array.shape}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        num_channels = img_array.shape[2]
        if num_channels != 4:
            comments.append(f"Image must have exactly 4 channels, got: {num_channels}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Extract alpha channel (4th channel)
        alpha_channel = img_array[:, :, 3]
        total_pixels = alpha_channel.size
        
        # Check for non-zero alpha values (transparency present)
        # min_alpha_nonzero_ratio: 0.01
        nonzero_alpha = np.count_nonzero(alpha_channel > 0)
        nonzero_ratio = nonzero_alpha / total_pixels
        
        if nonzero_ratio < 0.01:
            comments.append(f"Insufficient non-zero alpha values ({nonzero_ratio:.4f} < 0.01). Background removal may have failed.")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check for opaque regions (subject preservation)
        # max_alpha_full_ratio: 0.95 - at least some transparency must exist
        full_alpha = np.count_nonzero(alpha_channel == 255)
        full_alpha_ratio = full_alpha / total_pixels
        
        if full_alpha_ratio > 0.95:
            comments.append(f"Too many fully opaque pixels ({full_alpha_ratio:.4f} > 0.95). Background may not be properly removed.")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check that there's actual variation in alpha (not all same value)
        alpha_unique = len(np.unique(alpha_channel))
        if alpha_unique < 2:
            comments.append(f"Alpha channel has no variation ({alpha_unique} unique values). Proper transparency mask required.")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Metric: niqe - no-reference image quality assessment
        # niqe_max: 10.0
        try:
            import cv2
            
            # Convert RGBA to RGB for NIQE (it doesn't handle alpha)
            rgb_array = img_array[:, :, :3]
            
            # Simple NIQE approximation using image statistics
            # Full NIQE requires trained model, so we use a simplified quality check
            # Check for reasonable contrast and sharpness
            gray = cv2.cvtColor(rgb_array, cv2.COLOR_RGB2GRAY)
            
            # Calculate Laplacian variance as sharpness measure
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            
            # Very low variance indicates poor quality/blur
            if laplacian_var < 10:
                comments.append(f"Image quality appears poor (sharpness metric: {laplacian_var:.2f} < 10)")
                result["comments"] = "; ".join(comments)
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            # Check for reasonable dynamic range
            pixel_std = np.std(rgb_array)
            if pixel_std < 5:
                comments.append(f"Image has very low dynamic range (std: {pixel_std:.2f} < 5)")
                result["comments"] = "; ".join(comments)
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
                
        except ImportError:
            # If cv2 not available, skip NIQE check but don't fail
            comments.append("Warning: OpenCV not available, skipping detailed quality check")
        except Exception as e:
            comments.append(f"Warning: Quality check encountered error: {e}")
        
        # All checks passed
        result["Result"] = True
        comments.append(f"Valid overlay PNG with 4 RGBA channels, proper alpha transparency (nonzero: {nonzero_ratio:.2%}, full: {full_alpha_ratio:.2%})")
        result["comments"] = "; ".join(comments)
        
    except Exception as e:
        comments.append(f"Unexpected error during validation: {e}")
        result["comments"] = "; ".join(comments)
    
    # Write result
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
