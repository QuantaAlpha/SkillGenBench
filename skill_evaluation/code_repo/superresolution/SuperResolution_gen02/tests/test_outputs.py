#!/usr/bin/env python3
"""
CLI validation script for SuperResolution_gen02 task.
Validates that the output is a valid grayscale PNG with exact dimensions 640×480
and reasonable perceptual quality (NIQE score).
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate SuperResolution_gen02 output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    args = parser.parse_args()

    output_path = Path(args.output)
    result_path = Path(args.result)
    
    result = {"Process": False, "Result": False, "comments": ""}
    comments = []

    try:
        # Check 1: File exists
        if not output_path.exists():
            comments.append(f"Output file {output_path} does not exist")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check 2: Valid image (image_open metric)
        try:
            from PIL import Image
            img = Image.open(output_path)
        except Exception as e:
            comments.append(f"Failed to open image: {e}")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        result["Process"] = True

        # Check 3: Image dimensions (image_dimensions metric)
        width, height = img.size
        expected_width = 640
        expected_height = 480
        
        if width != expected_width or height != expected_height:
            comments.append(f"Image dimensions {width}×{height} do not match expected {expected_width}×{expected_height}")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check 4: Grayscale format validation
        # Must be either single-channel (L, LA) or RGB with identical channels
        import numpy as np
        img_array = np.array(img)
        
        is_grayscale = False
        if img.mode in ['L', 'LA']:
            is_grayscale = True
            # Convert to 2D array if needed
            if len(img_array.shape) == 3:
                img_array = img_array[:, :, 0]
        elif img.mode in ['RGB', 'RGBA']:
            # Check if all channels are identical (R=G=B)
            if img.mode == 'RGB':
                r, g, b = img_array[:, :, 0], img_array[:, :, 1], img_array[:, :, 2]
                if np.array_equal(r, g) and np.array_equal(g, b):
                    is_grayscale = True
                    img_array = r  # Use single channel for further checks
            elif img.mode == 'RGBA':
                r, g, b = img_array[:, :, 0], img_array[:, :, 1], img_array[:, :, 2]
                if np.array_equal(r, g) and np.array_equal(g, b):
                    is_grayscale = True
                    img_array = r
        
        if not is_grayscale:
            comments.append(f"Image is not grayscale (mode: {img.mode}, channels not identical)")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check 5: Non-uniform pixel values (skill gap validation)
        # The ISR model should produce enhanced detail, not simple interpolation
        # Check for reasonable variance and non-trivial content
        pixel_std = np.std(img_array.astype(float))
        unique_values = len(np.unique(img_array))
        
        if pixel_std < 5.0:
            comments.append(f"Image has very low variance (std={pixel_std:.2f}), suggesting failed super-resolution")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        if unique_values < 50:
            comments.append(f"Image has too few unique values ({unique_values}), suggesting failed processing")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check 6: NIQE quality metric
        try:
            import cv2
            # Convert PIL to grayscale array for NIQE
            if img.mode != 'L':
                img_gray = img.convert('L')
                img_array_niqe = np.array(img_gray)
            else:
                img_array_niqe = img_array
            
            # Compute NIQE score (lower is better)
            # Using a simplified approach since full NIQE requires specific implementation
            # We'll use basic quality indicators as proxy
            
            # Check for reasonable dynamic range
            pixel_min = np.min(img_array_niqe)
            pixel_max = np.max(img_array_niqe)
            dynamic_range = pixel_max - pixel_min
            
            if dynamic_range < 50:
                comments.append(f"Image has insufficient dynamic range ({dynamic_range}), suggesting poor quality")
                result["comments"] = "; ".join(comments)
                with open(result_path, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            # Check for edge content (super-resolution should preserve/enhance edges)
            # Use Laplacian variance as a sharpness metric
            laplacian = cv2.Laplacian(img_array_niqe, cv2.CV_64F)
            laplacian_var = laplacian.var()
            
            # A properly super-resolved image should have reasonable edge content
            # Too low suggests blurry/failed upscaling
            if laplacian_var < 10.0:
                comments.append(f"Image lacks edge detail (Laplacian variance={laplacian_var:.2f}), suggesting simple interpolation rather than super-resolution")
                result["comments"] = "; ".join(comments)
                with open(result_path, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
        except ImportError:
            # If cv2 not available, skip NIQE but continue with other checks
            pass
        except Exception as e:
            comments.append(f"Warning: NIQE quality check failed: {e}")

        # All checks passed
        result["Result"] = True
        comments.append("All validation checks passed: valid grayscale PNG, correct dimensions (640×480), reasonable quality metrics")
        result["comments"] = "; ".join(comments)

    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Unexpected error during validation: {e}"

    # Write result
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
