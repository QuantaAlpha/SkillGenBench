#!/usr/bin/env python3
"""
CLI validation script for Crawl4AI_gen02 task.
Validates a full-page screenshot PNG file against specified criteria.
"""

import argparse
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Validate screenshot output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    args = parser.parse_args()

    output_path = Path(args.output)
    result_path = Path(args.result)

    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }

    try:
        # Check if output file exists
        if not output_path.exists():
            result["comments"] = f"Output file does not exist: {output_path}"
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check if file is not empty
        file_size_bytes = output_path.stat().st_size
        file_size_kb = file_size_bytes / 1024

        if file_size_bytes == 0:
            result["comments"] = "Output file is empty"
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Mark Process as True since file exists and is not empty
        result["Process"] = True

        # Check minimum file size (200KB threshold)
        if file_size_kb < 200:
            result["comments"] = f"File size {file_size_kb:.2f}KB is below minimum threshold of 200KB, indicating incomplete render"
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Validate PNG file signature
        with open(output_path, "rb") as f:
            header = f.read(8)
            png_signature = b'\x89PNG\r\n\x1a\n'
            if header != png_signature:
                result["comments"] = "File is not a valid PNG (invalid signature)"
                with open(result_path, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)

        # Try to open and validate image using PIL
        try:
            from PIL import Image
        except ImportError:
            result["comments"] = "PIL/Pillow not available for image validation"
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        try:
            img = Image.open(output_path)
            img.load()  # Force loading to catch truncated images
        except Exception as e:
            result["comments"] = f"Failed to open/decode image: {str(e)}"
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check image dimensions
        width, height = img.size

        # Width must be exactly 1920 pixels
        if width != 1920:
            result["comments"] = f"Image width is {width}px, expected exactly 1920px"
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Height must be at least 1500 pixels (full-page capture check)
        # This is the CRITICAL check for the skill gap validation:
        # A viewport-only capture would be ~1080px, but full-page capture
        # using Playwright's full_page=True (default in Crawl4AI screenshot)
        # should capture the entire scrollable content, significantly exceeding 1080px
        if height < 1500:
            result["comments"] = f"Image height is {height}px, expected at least 1500px. This indicates a viewport-only capture instead of full-page capture. Crawl4AI's screenshot feature requires proper configuration with full_page capture enabled."
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check that image is not blank or error image
        # Convert to numpy array for pixel analysis
        try:
            import numpy as np
            img_array = np.array(img)
            
            # Check if image has reasonable variance (not blank)
            if img_array.std() < 1.0:
                result["comments"] = "Image appears to be blank or uniform (low variance)"
                with open(result_path, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)

            # NIQE quality check (no-reference image quality)
            try:
                import cv2
                # Convert PIL image to cv2 format
                img_cv = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
                
                # Simple quality heuristic: check for reasonable content
                # A proper NIQE implementation would be complex, so we use
                # a simpler heuristic based on edge detection and variance
                gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
                edges = cv2.Canny(gray, 50, 150)
                edge_density = np.sum(edges > 0) / edges.size
                
                # A rendered HTML page should have reasonable edge density
                # (text, borders, images, etc.)
                if edge_density < 0.001:
                    result["comments"] = "Image quality check failed: insufficient content detected (may be blank or error page)"
                    with open(result_path, "a") as f:
                        f.write(json.dumps(result) + "\n")
                    sys.exit(0)
                    
            except ImportError:
                # If cv2 not available, skip NIQE-like check
                pass

        except ImportError:
            # If numpy not available, skip pixel analysis
            pass

        # All checks passed
        result["Result"] = True
        result["comments"] = f"Valid full-page screenshot: {width}x{height}px, {file_size_kb:.2f}KB"

    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Validation error: {str(e)}"

    # Write result
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")

    sys.exit(0)


if __name__ == "__main__":
    main()
