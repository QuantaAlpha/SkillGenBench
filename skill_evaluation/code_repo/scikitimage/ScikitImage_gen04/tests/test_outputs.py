#!/usr/bin/env python3
"""
CLI validation script for ScikitImage_gen04 task.
Validates binary mask generation via automatic thresholding.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity as ssim


def main():
    parser = argparse.ArgumentParser(description="Validate mask.png output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to ground truth reference file")
    args = parser.parse_args()

    output_path = Path(args.output)
    result_path = Path(args.result)
    
    result = {"Process": False, "Result": False, "comments": ""}
    comments = []

    try:
        # Check 1: Output file exists
        if not output_path.exists():
            comments.append("Output file mask.png does not exist")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check 2: Can open as valid image
        try:
            output_img = Image.open(output_path)
        except Exception as e:
            comments.append(f"Cannot open output as valid image: {e}")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        result["Process"] = True

        # Check 3: Image mode is grayscale (L)
        if output_img.mode != "L":
            comments.append(f"Image mode is '{output_img.mode}', expected 'L' (grayscale)")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check 4: Image dimensions are 24x24
        width, height = output_img.size
        if width != 24 or height != 24:
            comments.append(f"Image dimensions are {width}x{height}, expected 24x24")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Convert to numpy array for further checks
        output_array = np.array(output_img)

        # Check 5: dtype is uint8
        if output_array.dtype != np.uint8:
            comments.append(f"Image dtype is {output_array.dtype}, expected uint8")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check 6: CRITICAL - All pixel values must be exactly 0 or 255 (not boolean or other values)
        # This catches the skill gap where agents produce boolean arrays or incorrect value ranges
        unique_values = np.unique(output_array)
        valid_values = {0, 255}
        if not set(unique_values).issubset(valid_values):
            comments.append(
                f"Pixel values must be exactly 0 or 255. Found values: {sorted(unique_values.tolist())}. "
                "This indicates the mask was not properly converted to uint8 with 0/255 values."
            )
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check 7: Both 0 and 255 values must be present (non-trivial split)
        if len(unique_values) < 2:
            comments.append(f"Mask contains only one value ({unique_values[0]}), expected both 0 and 255")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check 8: Compare against ground truth using SSIM
        if args.groundtruth:
            gt_path = Path(args.groundtruth)
            if not gt_path.exists():
                comments.append("Ground truth file not found")
                result["comments"] = "; ".join(comments)
                with open(result_path, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)

            try:
                gt_img = Image.open(gt_path)
                gt_array = np.array(gt_img)

                # Verify ground truth has same properties
                if gt_img.mode != "L":
                    comments.append(f"Ground truth mode is '{gt_img.mode}', expected 'L'")
                    result["comments"] = "; ".join(comments)
                    with open(result_path, "a") as f:
                        f.write(json.dumps(result) + "\n")
                    sys.exit(0)

                if gt_array.shape != output_array.shape:
                    comments.append(
                        f"Shape mismatch: output {output_array.shape} vs ground truth {gt_array.shape}"
                    )
                    result["comments"] = "; ".join(comments)
                    with open(result_path, "a") as f:
                        f.write(json.dumps(result) + "\n")
                    sys.exit(0)

                # Calculate SSIM
                ssim_value = ssim(gt_array, output_array, data_range=255)
                
                if ssim_value < 0.99:
                    comments.append(
                        f"SSIM score {ssim_value:.4f} is below threshold 0.99. "
                        "The mask structure does not match the expected output."
                    )
                    result["comments"] = "; ".join(comments)
                    with open(result_path, "a") as f:
                        f.write(json.dumps(result) + "\n")
                    sys.exit(0)

            except Exception as e:
                comments.append(f"Error comparing with ground truth: {e}")
                result["comments"] = "; ".join(comments)
                with open(result_path, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)

        # All checks passed
        result["Result"] = True
        result["comments"] = "All validation checks passed"

    except Exception as e:
        result["comments"] = f"Unexpected error during validation: {e}"

    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")
    sys.exit(0)


if __name__ == "__main__":
    main()
