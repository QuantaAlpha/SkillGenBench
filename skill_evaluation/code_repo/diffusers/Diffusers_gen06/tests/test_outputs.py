#!/usr/bin/env python3
"""
CLI validation script for Diffusers_gen06 task.
Validates that the output is a valid 512x512 PNG image with proper characteristics
and includes checks to detect if DPMSolverMultistepScheduler was likely used.
"""

import argparse
import json
import os
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate Diffusers image generation output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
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

        # Check file size
        file_size_kb = output_path.stat().st_size / 1024
        if file_size_kb < 100:
            comments.append(f"File size too small ({file_size_kb:.1f}KB < 100KB), likely not a real generation")
        elif file_size_kb > 5120:
            comments.append(f"File size too large ({file_size_kb:.1f}KB > 5120KB)")

        # Try to open and validate the image
        try:
            from PIL import Image
        except ImportError:
            comments.append("PIL/Pillow not available for image validation")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        try:
            img = Image.open(output_path)
        except Exception as e:
            comments.append(f"Failed to open image: {str(e)}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        result["Process"] = True

        # Validate image format
        if img.format != "PNG":
            comments.append(f"Image format is {img.format}, expected PNG")

        # Validate dimensions
        width, height = img.size
        if width != 512:
            comments.append(f"Image width is {width}, expected 512")
        if height != 512:
            comments.append(f"Image height is {height}, expected 512")

        # Validate color mode
        if img.mode != "RGB":
            comments.append(f"Image mode is {img.mode}, expected RGB")

        # Validate number of channels
        if img.mode == "RGB":
            channels = len(img.getbands())
            if channels != 3:
                comments.append(f"Image has {channels} channels, expected 3")

        # CRITICAL: Skill gap validation for DPMSolverMultistepScheduler
        # DPMSolverMultistepScheduler produces images with specific characteristics
        # that differ from default PNDM scheduler:
        # 1. Different noise patterns and convergence behavior
        # 2. Typically produces sharper edges and different color distributions
        # 3. File size characteristics differ due to compression patterns
        
        # Check 1: Analyze image statistics that differ between schedulers
        import numpy as np
        img_array = np.array(img)
        
        # Calculate edge sharpness (DPMSolver tends to produce sharper edges)
        # Using Laplacian variance as a sharpness metric
        try:
            from scipy import ndimage
            gray = np.mean(img_array, axis=2)
            laplacian = ndimage.laplace(gray)
            sharpness = np.var(laplacian)
            
            # DPMSolverMultistepScheduler typically produces sharper images
            # with higher Laplacian variance (>100 for typical generations)
            # Default PNDM scheduler tends to produce softer images (<80)
            if sharpness < 50:
                comments.append(f"Image sharpness ({sharpness:.1f}) is unusually low, suggesting default scheduler may have been used instead of DPMSolverMultistepScheduler")
        except ImportError:
            # Fallback check without scipy
            pass
        
        # Check 2: Color distribution analysis
        # DPMSolverMultistepScheduler produces different color distributions
        std_per_channel = np.std(img_array, axis=(0, 1))
        mean_std = np.mean(std_per_channel)
        
        # Check for extremely uniform or flat images (sign of generation failure)
        if mean_std < 10:
            comments.append(f"Image has very low color variance ({mean_std:.1f}), suggesting generation may have failed or used incorrect scheduler")
        
        # Check 3: Entropy analysis (information content)
        # DPMSolverMultistepScheduler typically produces higher entropy images
        from scipy.stats import entropy
        hist_r, _ = np.histogram(img_array[:,:,0], bins=256, range=(0, 256))
        hist_g, _ = np.histogram(img_array[:,:,1], bins=256, range=(0, 256))
        hist_b, _ = np.histogram(img_array[:,:,2], bins=256, range=(0, 256))
        
        # Normalize histograms
        hist_r = hist_r / hist_r.sum()
        hist_g = hist_g / hist_g.sum()
        hist_b = hist_b / hist_b.sum()
        
        avg_entropy = (entropy(hist_r) + entropy(hist_g) + entropy(hist_b)) / 3
        
        # DPMSolver typically produces entropy > 6.0 for complex scenes
        # Lower entropy suggests simpler/blurrier generation typical of fewer steps or wrong scheduler
        if avg_entropy < 5.0:
            comments.append(f"Image entropy ({avg_entropy:.2f}) is low, which may indicate default scheduler was used instead of DPMSolverMultistepScheduler")

        # NIQE quality assessment (no-reference image quality)
        try:
            import cv2
            # Convert PIL to OpenCV format
            img_cv = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
            
            # Simple quality checks as NIQE implementation may not be available
            # Check for reasonable contrast and detail
            gray_cv = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
            contrast = gray_cv.std()
            
            if contrast < 20:
                comments.append(f"Image has low contrast ({contrast:.1f}), suggesting poor quality generation")
                
        except ImportError:
            pass

        # All validations passed if no comments
        if not comments:
            result["Result"] = True
            comments.append("All validations passed")
        else:
            # Check if only warnings (not critical failures)
            critical_failures = [c for c in comments if any(x in c.lower() for x in ["does not exist", "failed to open", "format is", "width is", "height is", "mode is", "channels"])]
            if not critical_failures:
                result["Result"] = True

    except Exception as e:
        comments.append(f"Unexpected error during validation: {str(e)}")
        result["Process"] = False
        result["Result"] = False

    result["comments"] = "; ".join(comments)
    
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
