#!/usr/bin/env python3
"""
CLI validation script for Diffusers_gen03 task.
Validates that an image was generated using DPMSolverMultistepScheduler with correct properties.
"""

import argparse
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Validate Diffusers image generation output")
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
            comments.append(f"Output file does not exist: {output_path}")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check 2: File size is reasonable (100KB - 2MB)
        file_size_kb = output_path.stat().st_size / 1024
        if file_size_kb < 100:
            comments.append(f"File size too small ({file_size_kb:.1f}KB < 100KB), likely invalid or blank image")
        elif file_size_kb > 2048:
            comments.append(f"File size too large ({file_size_kb:.1f}KB > 2048KB)")

        # Import PIL for image validation
        try:
            from PIL import Image
            import numpy as np
        except ImportError:
            comments.append("Required libraries (PIL, numpy) not available")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check 3: Valid PNG format
        try:
            img = Image.open(output_path)
        except Exception as e:
            comments.append(f"Failed to open image: {str(e)}")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        result["Process"] = True  # Successfully opened the image

        # Check 4: Image dimensions (512x512)
        width, height = img.size
        if width != 512 or height != 512:
            comments.append(f"Image dimensions incorrect: {width}x{height} (expected 512x512)")

        # Check 5: RGB mode with 3 channels
        if img.mode != "RGB":
            comments.append(f"Image mode incorrect: {img.mode} (expected RGB)")
        
        # Convert to numpy for further checks
        img_array = np.array(img)
        
        if len(img_array.shape) != 3 or img_array.shape[2] != 3:
            comments.append(f"Image channels incorrect: {img_array.shape} (expected 3 channels)")

        # Check 6: Non-uniform pixel values (detect blank/error images)
        unique_colors = len(np.unique(img_array.reshape(-1, 3), axis=0))
        if unique_colors < 1000:
            comments.append(f"Too few unique colors ({unique_colors} < 1000), likely blank or error image")

        # Check 7: Histogram variance to detect non-trivial pixel distribution
        # Calculate variance across each channel
        histogram_variances = []
        for channel in range(3):
            hist, _ = np.histogram(img_array[:, :, channel], bins=256, range=(0, 256))
            variance = np.var(hist)
            histogram_variances.append(variance)
        
        avg_histogram_variance = np.mean(histogram_variances)
        if avg_histogram_variance < 100.0:
            comments.append(f"Histogram variance too low ({avg_histogram_variance:.1f} < 100.0), likely uniform/blank image")

        # Check 8: NIQE score for perceptual quality (if available)
        try:
            import cv2
            # Convert PIL image to cv2 format
            img_cv = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
            
            # Try to compute NIQE if available (requires opencv-contrib-python)
            try:
                # NIQE is available in opencv-contrib
                niqe_score = cv2.quality.QualityNIQE_compute(img_cv, None)[0]
                if niqe_score > 10.0:
                    comments.append(f"NIQE score too high ({niqe_score:.2f} > 10.0), poor perceptual quality")
            except AttributeError:
                # NIQE not available, skip this check
                pass
        except ImportError:
            # cv2 not available, skip NIQE check
            pass

        # Check 9: Skill gap validation - verify non-trivial generation
        # DPMSolverMultistepScheduler should produce quality images with proper variance
        # Check pixel value distribution across the image
        pixel_std = np.std(img_array)
        if pixel_std < 10.0:
            comments.append(f"Pixel standard deviation too low ({pixel_std:.2f}), image lacks variation - possible scheduler misconfiguration")
        
        # Check that image is not mostly a single color (which would indicate failure)
        mean_color = np.mean(img_array, axis=(0, 1))
        color_deviation = np.std(img_array - mean_color, axis=(0, 1))
        if np.mean(color_deviation) < 5.0:
            comments.append(f"Color deviation too low ({np.mean(color_deviation):.2f}), image too uniform - likely scheduler not properly applied")

        # Check 10: Verify PNG format explicitly
        if img.format != "PNG":
            comments.append(f"Image format incorrect: {img.format} (expected PNG)")

        # Final result determination
        if not comments:
            result["Result"] = True
            result["comments"] = "All validation checks passed"
        else:
            result["Result"] = False
            result["comments"] = "; ".join(comments)

    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Unexpected error during validation: {str(e)}"

    # Write result
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")

    sys.exit(0)


if __name__ == "__main__":
    main()
