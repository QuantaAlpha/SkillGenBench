#!/usr/bin/env python3
"""
CLI validation script for ScikitImage_gen05: Connected Components Colorization
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from skimage import measure


def main():
    parser = argparse.ArgumentParser(
        description="Validate connected components colorization output"
    )
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--input-dir", help="Path to input directory")
    
    args = parser.parse_args()
    
    result = {"Process": False, "Result": False, "comments": ""}
    
    try:
        # Check output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            result["comments"] = f"Output file not found: {args.output}"
            write_result(args.result, result)
            return
        
        # Load and validate output image
        try:
            output_img = Image.open(output_path)
        except Exception as e:
            result["comments"] = f"Failed to open output image: {str(e)}"
            write_result(args.result, result)
            return
        
        result["Process"] = True
        
        # Check if output is RGB
        if output_img.mode != "RGB":
            result["comments"] = f"Output must be RGB mode, got: {output_img.mode}"
            write_result(args.result, result)
            return
        
        output_array = np.array(output_img)
        
        # Find input mask to validate dimensions and component count
        if not args.input_dir:
            result["comments"] = "Input directory not provided for validation"
            write_result(args.result, result)
            return
        
        input_dir = Path(args.input_dir)
        
        # Find the input mask (look for common image extensions)
        input_mask_path = None
        for ext in [".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"]:
            candidates = list(input_dir.glob(f"*{ext}"))
            if candidates:
                input_mask_path = candidates[0]
                break
        
        if not input_mask_path:
            result["comments"] = "No input mask image found in input directory"
            write_result(args.result, result)
            return
        
        # Load input mask
        try:
            input_mask = Image.open(input_mask_path)
            input_array = np.array(input_mask)
            
            # Convert to binary if needed
            if len(input_array.shape) == 3:
                input_array = input_array[:, :, 0]
            
            # Binarize the mask
            binary_mask = input_array > 0
            
        except Exception as e:
            result["comments"] = f"Failed to load input mask: {str(e)}"
            write_result(args.result, result)
            return
        
        # Check dimensions match
        if output_array.shape[:2] != binary_mask.shape:
            result["comments"] = (
                f"Dimension mismatch: output {output_array.shape[:2]} "
                f"vs input {binary_mask.shape}"
            )
            write_result(args.result, result)
            return
        
        # CRITICAL: Label connected components using 4-connectivity (connectivity=1)
        # This is the skill gap validation - must use connectivity=1 (4-connectivity)
        labeled_mask = measure.label(binary_mask, connectivity=1)
        expected_num_components = labeled_mask.max()
        
        # Check background pixels are black (0, 0, 0)
        background_pixels = output_array[~binary_mask]
        if len(background_pixels) > 0:
            if not np.all(background_pixels == 0):
                max_deviation = np.max(np.abs(background_pixels))
                result["comments"] = (
                    f"Background pixels must be black (0,0,0), "
                    f"found max deviation: {max_deviation}"
                )
                write_result(args.result, result)
                return
        
        # Extract foreground pixels
        foreground_pixels = output_array[binary_mask]
        
        if len(foreground_pixels) == 0:
            if expected_num_components > 0:
                result["comments"] = "No foreground pixels found but input has components"
                write_result(args.result, result)
                return
            else:
                # Empty mask case - valid
                result["Result"] = True
                result["comments"] = "Valid output for empty mask"
                write_result(args.result, result)
                return
        
        # Check that foreground pixels are non-black
        black_foreground = np.all(foreground_pixels == 0, axis=1)
        if np.any(black_foreground):
            result["comments"] = "Foreground pixels must be non-black (not 0,0,0)"
            write_result(args.result, result)
            return
        
        # Count unique colors in output (excluding black background)
        unique_colors = set()
        for label_id in range(1, expected_num_components + 1):
            component_mask = labeled_mask == label_id
            component_pixels = output_array[component_mask]
            
            if len(component_pixels) == 0:
                continue
            
            # Check that all pixels in this component have the same color
            unique_in_component = np.unique(component_pixels.reshape(-1, 3), axis=0)
            if len(unique_in_component) != 1:
                result["comments"] = (
                    f"Component {label_id} has multiple colors "
                    f"({len(unique_in_component)}), should have uniform color"
                )
                write_result(args.result, result)
                return
            
            color_tuple = tuple(unique_in_component[0])
            unique_colors.add(color_tuple)
        
        num_unique_colors = len(unique_colors)
        
        # Verify number of unique colors matches number of components
        if num_unique_colors != expected_num_components:
            result["comments"] = (
                f"Number of unique colors ({num_unique_colors}) does not match "
                f"number of connected components ({expected_num_components}) "
                f"using 4-connectivity"
            )
            write_result(args.result, result)
            return
        
        # Check minimum unique colors threshold
        min_unique_colors = 2  # From thresholds
        if expected_num_components > 0 and num_unique_colors < min_unique_colors:
            result["comments"] = (
                f"Expected at least {min_unique_colors} unique colors, "
                f"found {num_unique_colors}"
            )
            write_result(args.result, result)
            return
        
        # Verify that spatially separated components have different colors
        # (already validated by checking each component has uniform color
        # and total unique colors matches component count)
        
        # All checks passed
        result["Result"] = True
        result["comments"] = (
            f"Valid colorized output: {expected_num_components} components "
            f"with {num_unique_colors} distinct colors, "
            f"dimensions {output_array.shape[:2]}, "
            f"background black, 4-connectivity validated"
        )
        
    except Exception as e:
        result["comments"] = f"Validation error: {str(e)}"
    
    write_result(args.result, result)


def write_result(result_path: str, result: dict):
    """Write result JSON to file."""
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")


if __name__ == "__main__":
    main()
    sys.exit(0)
