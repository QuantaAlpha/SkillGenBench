#!/usr/bin/env python3
"""
CLI validation script for NeuroKit_gen01 task.
Validates EDA decomposition visualization output.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate EDA decomposition PNG output")
    parser.add_argument("--output", required=True, help="Path to output PNG file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", required=False, help="Path to groundtruth file (not used)")
    parser.add_argument("--groundtruth-dir", required=False, help="Path to groundtruth directory (not used)")
    parser.add_argument("--input-dir", required=False, help="Path to input directory (not used)")
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    try:
        output_path = Path(args.output)
        
        # Check 1: File existence
        if not output_path.exists():
            result["comments"] = f"Output file does not exist: {args.output}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check 2: Valid image file
        try:
            from PIL import Image
            import numpy as np
        except ImportError:
            result["comments"] = "Required libraries (PIL, numpy) not available"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        try:
            img = Image.open(output_path)
            img.verify()
            # Reopen after verify (verify closes the file)
            img = Image.open(output_path)
            img_array = np.array(img)
        except Exception as e:
            result["comments"] = f"Failed to open or verify image: {str(e)}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        result["Process"] = True
        
        # Check 3: Image dimensions (min 800px height for 4 subplots, min 400px width)
        width, height = img.size
        if height < 800:
            result["comments"] = f"Image height {height}px is below minimum 800px required for 4 vertically stacked subplots"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        if width < 400:
            result["comments"] = f"Image width {width}px is below minimum 400px"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check 4: NIQE score (no-reference image quality)
        try:
            import cv2
            from scipy import ndimage
            
            # Convert to grayscale for NIQE calculation
            if len(img_array.shape) == 3:
                gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            else:
                gray = img_array
            
            # Simple NIQE approximation using variance and sharpness
            # A proper NIQE would require trained model, but we use heuristics
            variance = np.var(gray)
            laplacian = cv2.Laplacian(gray, cv2.CV_64F)
            sharpness = np.var(laplacian)
            
            # Heuristic NIQE-like score: lower is better
            # Check for blank/corrupted images
            if variance < 10:  # Nearly uniform image
                result["comments"] = "Image appears to be blank or nearly uniform (very low variance)"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            # Approximate NIQE score (simplified)
            niqe_approx = 100 / (1 + np.log1p(sharpness))
            
            if niqe_approx > 50:
                result["comments"] = f"Image quality score {niqe_approx:.2f} exceeds maximum threshold of 50 (poor quality)"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
                
        except Exception as e:
            # If NIQE calculation fails, do basic sanity checks
            # Check for blank image
            if np.std(img_array) < 1.0:
                result["comments"] = f"Image appears to be blank or corrupted (std: {np.std(img_array):.4f})"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
        
        # Check 5: Skill gap validation - verify multi-panel structure
        # For a proper 4-panel vertical layout, we expect distinct horizontal bands
        # Check for variation across vertical axis (multiple panels should create distinct regions)
        try:
            # Convert to grayscale if needed
            if len(img_array.shape) == 3:
                gray = np.mean(img_array, axis=2)
            else:
                gray = img_array
            
            # Divide image into 4 vertical sections
            section_height = height // 4
            sections = []
            for i in range(4):
                start = i * section_height
                end = start + section_height if i < 3 else height
                section = gray[start:end, :]
                sections.append(section)
            
            # Each section should have meaningful content (not blank)
            section_stds = [np.std(section) for section in sections]
            
            if any(std < 1.0 for std in section_stds):
                result["comments"] = "One or more panels appear to be blank - expected 4 distinct subplots with content"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            # Check for horizontal lines (panel separators) which indicate proper subplot structure
            # Calculate horizontal gradient to detect panel boundaries
            horizontal_profile = np.mean(gray, axis=1)
            horizontal_diff = np.abs(np.diff(horizontal_profile))
            
            # Should have some strong horizontal transitions (panel boundaries)
            strong_transitions = np.sum(horizontal_diff > np.percentile(horizontal_diff, 95))
            
            if strong_transitions < 10:
                result["comments"] = "Image does not show clear multi-panel structure - expected 4 vertically stacked subplots"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
        except Exception as e:
            # If structural analysis fails, continue with basic checks
            pass
        
        # Check 6: Aspect ratio sanity check for vertical layout
        aspect_ratio = height / width
        if aspect_ratio < 1.5:  # For 4 vertical panels, expect tall image
            result["comments"] = f"Image aspect ratio {aspect_ratio:.2f} suggests improper layout - expected tall vertical arrangement for 4 subplots"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # All checks passed
        result["Result"] = True
        result["comments"] = f"Valid EDA decomposition visualization: {width}x{height}px PNG with proper multi-panel structure"
        
    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Unexpected error during validation: {str(e)}"
    
    # Write result
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
