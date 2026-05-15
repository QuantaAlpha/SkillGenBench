#!/usr/bin/env python3
"""
CLI validation script for TransparentBackground_gen03.
Validates that the output is a PNG with exact dimensions, RGBA mode,
and genuine transparency in the alpha channel.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate TransparentBackground output")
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
    
    try:
        # Check if output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            result["comments"] = f"Output file does not exist: {args.output}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Import PIL for image processing
        try:
            from PIL import Image
            import numpy as np
        except ImportError:
            result["comments"] = "Failed to import required libraries (PIL, numpy)"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Try to open the image
        try:
            img = Image.open(output_path)
        except Exception as e:
            result["comments"] = f"Failed to open image: {str(e)}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        result["Process"] = True
        
        # Check file format is PNG
        if img.format != "PNG":
            result["comments"] = f"Expected PNG format, got {img.format}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check dimensions
        expected_width = 3008
        expected_height = 2000
        if img.width != expected_width or img.height != expected_height:
            result["comments"] = f"Expected dimensions {expected_width}x{expected_height}, got {img.width}x{img.height}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check mode is RGBA
        if img.mode != "RGBA":
            result["comments"] = f"Expected RGBA mode, got {img.mode}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Convert to numpy array for channel analysis
        img_array = np.array(img)
        
        # Check number of channels
        if img_array.ndim != 3 or img_array.shape[2] != 4:
            result["comments"] = f"Expected 4 channels (RGBA), got shape {img_array.shape}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Extract alpha channel
        alpha_channel = img_array[:, :, 3]
        
        # Check alpha variance (must not be uniform)
        alpha_variance = np.var(alpha_channel)
        min_alpha_variance = 1000
        if alpha_variance < min_alpha_variance:
            result["comments"] = f"Alpha channel variance too low ({alpha_variance:.2f} < {min_alpha_variance}), indicating uniform alpha (not genuine transparency)"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Count transparent pixels (alpha < 128)
        total_pixels = alpha_channel.size
        transparent_pixels = np.sum(alpha_channel < 128)
        transparent_ratio = transparent_pixels / total_pixels
        
        min_transparent_ratio = 0.1
        max_transparent_ratio = 0.9
        if transparent_ratio < min_transparent_ratio:
            result["comments"] = f"Transparent pixel ratio too low ({transparent_ratio:.3f} < {min_transparent_ratio}), background not removed"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        if transparent_ratio > max_transparent_ratio:
            result["comments"] = f"Transparent pixel ratio too high ({transparent_ratio:.3f} > {max_transparent_ratio}), image mostly transparent"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Count opaque pixels (alpha > 200)
        opaque_pixels = np.sum(alpha_channel > 200)
        opaque_ratio = opaque_pixels / total_pixels
        
        min_opaque_ratio = 0.05
        if opaque_ratio < min_opaque_ratio:
            result["comments"] = f"Opaque pixel ratio too low ({opaque_ratio:.3f} < {min_opaque_ratio}), no preserved foreground"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # All checks passed
        result["Result"] = True
        result["comments"] = f"Valid RGBA PNG with dimensions {expected_width}x{expected_height}, genuine transparency (alpha variance: {alpha_variance:.2f}, transparent ratio: {transparent_ratio:.3f}, opaque ratio: {opaque_ratio:.3f})"
        
    except Exception as e:
        result["comments"] = f"Unexpected error during validation: {str(e)}"
    
    # Write result
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
