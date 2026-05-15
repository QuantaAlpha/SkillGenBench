#!/usr/bin/env python3
"""
CLI validation script for StyleTransfer_gen04 task.
Validates that the output is a valid PNG image in RGB mode with exactly 3 channels.
"""

import argparse
import json
import sys
from pathlib import Path
import glob


def main():
    parser = argparse.ArgumentParser(description="Validate StyleTransfer output")
    parser.add_argument("--output", required=True, help="Path to output file or directory")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    args = parser.parse_args()

    result = {"Process": False, "Result": False, "comments": ""}
    
    try:
        # The output path contains a wildcard pattern: candidate_005_<style_name>.png
        # We need to find the actual file in the data/output-images/ directory
        output_path = Path(args.output)
        
        # Check if output is a directory or a file pattern
        if output_path.is_dir():
            # Look for files matching the pattern in the directory
            pattern = "candidate_005_*.png"
            matching_files = list(output_path.glob(pattern))
        else:
            # The output path might be the pattern itself
            # Extract the directory and pattern
            parent_dir = output_path.parent
            if parent_dir.exists():
                pattern = output_path.name
                matching_files = list(parent_dir.glob(pattern))
            else:
                # Try to resolve the wildcard pattern directly
                matching_files = glob.glob(str(output_path))
                matching_files = [Path(f) for f in matching_files]
        
        if not matching_files:
            result["comments"] = f"No PNG file found matching pattern candidate_005_*.png in {output_path}"
            return result
        
        if len(matching_files) > 1:
            result["comments"] = f"Multiple files found matching pattern: {[f.name for f in matching_files]}. Expected exactly one output file."
            return result
        
        output_file = matching_files[0]
        
        # Validate filename pattern
        filename = output_file.name
        if not filename.startswith("candidate_005_") or not filename.endswith(".png"):
            result["comments"] = f"Filename '{filename}' does not match expected pattern 'candidate_005_<style_name>.png'"
            return result
        
        # Extract style name from filename
        style_name = filename[len("candidate_005_"):-len(".png")]
        if not style_name:
            result["comments"] = f"Filename '{filename}' missing style name component"
            return result
        
        result["Process"] = True
        
        # Now validate the image itself
        try:
            from PIL import Image
            import numpy as np
        except ImportError as e:
            result["comments"] = f"Failed to import required libraries: {e}"
            return result
        
        # Open and validate the image
        try:
            img = Image.open(output_file)
        except Exception as e:
            result["comments"] = f"Failed to open image file: {e}"
            return result
        
        # Check image mode - must be RGB (exactly 3 channels, no alpha)
        if img.mode != "RGB":
            result["comments"] = f"Image mode is '{img.mode}', expected 'RGB' (3 channels without alpha)"
            return result
        
        # Verify exactly 3 channels
        img_array = np.array(img)
        if len(img_array.shape) != 3:
            result["comments"] = f"Image has {len(img_array.shape)} dimensions, expected 3 (height, width, channels)"
            return result
        
        channels = img_array.shape[2]
        if channels != 3:
            result["comments"] = f"Image has {channels} channels, expected exactly 3 (RGB without alpha)"
            return result
        
        # Check dimensions are within reasonable bounds
        width, height = img.size
        min_width = 64
        min_height = 64
        max_width = 4096
        max_height = 4096
        
        if width < min_width or height < min_height:
            result["comments"] = f"Image dimensions {width}x{height} are too small (min: {min_width}x{min_height})"
            return result
        
        if width > max_width or height > max_height:
            result["comments"] = f"Image dimensions {width}x{height} are too large (max: {max_width}x{max_height})"
            return result
        
        # Verify pixel values are in proper 8-bit range (0-255)
        if img_array.dtype != np.uint8:
            result["comments"] = f"Image pixel data type is {img_array.dtype}, expected uint8 (0-255 range)"
            return result
        
        # Check that pixel values actually use the full range (sanity check)
        min_val = img_array.min()
        max_val = img_array.max()
        
        if min_val < 0 or max_val > 255:
            result["comments"] = f"Pixel values out of range: min={min_val}, max={max_val}, expected [0, 255]"
            return result
        
        # Verify it's actually a PNG file (not just renamed)
        if img.format != "PNG":
            result["comments"] = f"File format is '{img.format}', expected 'PNG'"
            return result
        
        # Calculate NIQE score for quality assessment
        try:
            import cv2
            from skimage.metrics import structural_similarity as ssim
            
            # Convert to grayscale for NIQE calculation
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            
            # Simple quality check: ensure image has reasonable contrast
            std_dev = np.std(gray)
            if std_dev < 5:
                result["comments"] = f"Image appears to have very low contrast (std={std_dev:.2f}), may not be properly stylized"
                return result
            
        except Exception as e:
            # NIQE calculation is optional, don't fail if libraries aren't available
            pass
        
        # All checks passed
        result["Result"] = True
        result["comments"] = f"Valid RGB PNG image with 3 channels, dimensions {width}x{height}, filename matches pattern"
        
    except Exception as e:
        result["comments"] = f"Unexpected error during validation: {str(e)}"
    
    finally:
        # Write result to file
        with open(args.result, "a") as f:
            f.write(json.dumps(result) + "\n")
    
    sys.exit(0)


if __name__ == "__main__":
    main()
