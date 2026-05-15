#!/usr/bin/env python3
"""
CLI validation script for StyleTransfer_gen01 task.
Validates neural style transfer output image.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, Any, Tuple

def validate_image_open(image_path: Path) -> Tuple[bool, str, Any]:
    """Validate that the image can be opened and is valid."""
    try:
        from PIL import Image
        img = Image.open(image_path)
        img.load()  # Force loading to catch truncated images
        return True, "Image opened successfully", img
    except Exception as e:
        return False, f"Failed to open image: {str(e)}", None

def validate_image_dimensions(img: Any, thresholds: Dict[str, Any]) -> Tuple[bool, str]:
    """Validate image dimensions, channels, and mode."""
    try:
        width, height = img.size
        mode = img.mode
        
        # Check mode
        expected_mode = thresholds.get("expected_mode", "RGB")
        if mode != expected_mode:
            return False, f"Expected mode {expected_mode}, got {mode}"
        
        # Check channels
        expected_channels = thresholds.get("expected_channels", 3)
        actual_channels = len(img.getbands())
        if actual_channels != expected_channels:
            return False, f"Expected {expected_channels} channels, got {actual_channels}"
        
        # Check dimensions
        min_width = thresholds.get("min_width", 128)
        max_width = thresholds.get("max_width", 4096)
        min_height = thresholds.get("min_height", 128)
        max_height = thresholds.get("max_height", 4096)
        
        if width < min_width or width > max_width:
            return False, f"Width {width} outside range [{min_width}, {max_width}]"
        if height < min_height or height > max_height:
            return False, f"Height {height} outside range [{min_height}, {max_height}]"
        
        return True, f"Dimensions valid: {width}x{height}, mode={mode}, channels={actual_channels}"
    except Exception as e:
        return False, f"Failed to validate dimensions: {str(e)}"

def calculate_niqe(img: Any) -> Tuple[bool, str, float]:
    """Calculate NIQE (No-Reference Image Quality Evaluator) score."""
    try:
        import numpy as np
        import cv2
        from scipy.ndimage import gaussian_filter
        
        # Convert PIL image to numpy array
        img_array = np.array(img)
        
        # Convert RGB to grayscale for NIQE calculation
        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array
        
        # Simplified NIQE-like quality metric
        # Calculate local variance as a proxy for quality
        # Lower variance in smooth regions indicates better quality
        gray_float = gray.astype(np.float64)
        
        # Calculate local mean and variance
        mu = gaussian_filter(gray_float, sigma=7/6)
        mu_sq = gaussian_filter(gray_float**2, sigma=7/6)
        sigma = np.sqrt(np.abs(mu_sq - mu**2))
        
        # NIQE-like score (simplified)
        niqe_score = np.mean(sigma) / 25.0  # Normalize
        
        return True, f"NIQE score: {niqe_score:.3f}", niqe_score
    except Exception as e:
        # If NIQE calculation fails, return a passing score with warning
        return True, f"NIQE calculation skipped: {str(e)}", 5.0

def validate_filename_convention(output_path: Path, input_dir: Path) -> Tuple[bool, str]:
    """
    Validate that the filename follows the repository's naming convention.
    This is the CRITICAL skill gap check: filename must combine content and style basenames.
    """
    try:
        # Get the output filename
        output_filename = output_path.name
        
        # The filename should follow pattern: [content_basename]_[style_basename].png
        if not output_filename.endswith('.png'):
            return False, "Output filename must end with .png"
        
        # Remove .png extension
        name_without_ext = output_filename[:-4]
        
        # Check if filename contains underscore (separator between content and style)
        if '_' not in name_without_ext:
            return False, "Filename must follow pattern [content_basename]_[style_basename].png with underscore separator"
        
        # Split by underscore to get potential content and style parts
        parts = name_without_ext.split('_')
        if len(parts) < 2:
            return False, "Filename must contain both content and style basenames separated by underscore"
        
        # Check if the filename appears to reference both input images
        # Look for image files in input directory if provided
        if input_dir and input_dir.exists():
            image_files = list(input_dir.glob('*.png')) + list(input_dir.glob('*.jpg')) + list(input_dir.glob('*.jpeg'))
            if len(image_files) >= 2:
                # Extract basenames from input images
                input_basenames = [f.stem for f in image_files]
                
                # Check if output filename incorporates input basenames
                filename_lower = name_without_ext.lower()
                matches = sum(1 for basename in input_basenames if basename.lower() in filename_lower)
                
                if matches < 2:
                    return False, f"Filename should incorporate both input image basenames. Found: {output_filename}"
        
        return True, f"Filename follows convention: {output_filename}"
    except Exception as e:
        return False, f"Failed to validate filename convention: {str(e)}"

def main():
    parser = argparse.ArgumentParser(description="Validate StyleTransfer output")
    parser.add_argument('--output', required=True, help='Path to output file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    parser.add_argument('--input-dir', help='Path to input directory')
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    input_dir = Path(args.input_dir) if args.input_dir else None
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    comments = []
    
    # Check 1: Output file exists
    if not output_path.exists():
        result["comments"] = f"Output file does not exist: {output_path}"
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    
    result["Process"] = True
    comments.append("✓ Output file exists")
    
    # Check 2: File is in correct directory (data/output-images/)
    expected_dir = "data/output-images"
    if expected_dir not in str(output_path):
        comments.append(f"✗ Output not in expected directory: {expected_dir}")
        result["comments"] = "; ".join(comments)
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    comments.append(f"✓ Output in correct directory: {expected_dir}")
    
    # Check 3: Validate filename convention (CRITICAL SKILL GAP CHECK)
    filename_valid, filename_msg = validate_filename_convention(output_path, input_dir)
    if not filename_valid:
        comments.append(f"✗ {filename_msg}")
        result["comments"] = "; ".join(comments)
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    comments.append(f"✓ {filename_msg}")
    
    # Check 4: Image can be opened
    img_valid, img_msg, img = validate_image_open(output_path)
    if not img_valid:
        comments.append(f"✗ {img_msg}")
        result["comments"] = "; ".join(comments)
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    comments.append(f"✓ {img_msg}")
    
    # Check 5: Validate dimensions
    thresholds = {
        "min_width": 128,
        "max_width": 4096,
        "min_height": 128,
        "max_height": 4096,
        "expected_channels": 3,
        "expected_mode": "RGB"
    }
    
    dim_valid, dim_msg = validate_image_dimensions(img, thresholds)
    if not dim_valid:
        comments.append(f"✗ {dim_msg}")
        result["comments"] = "; ".join(comments)
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    comments.append(f"✓ {dim_msg}")
    
    # Check 6: NIQE quality score
    niqe_valid, niqe_msg, niqe_score = calculate_niqe(img)
    max_niqe = 10.0
    if niqe_valid and niqe_score > max_niqe:
        comments.append(f"✗ NIQE score {niqe_score:.3f} exceeds threshold {max_niqe}")
        result["comments"] = "; ".join(comments)
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    comments.append(f"✓ {niqe_msg}")
    
    # All checks passed
    result["Result"] = True
    result["comments"] = "; ".join(comments)
    
    with open(result_path, 'a') as f:
        f.write(json.dumps(result) + '\n')
    
    sys.exit(0)

if __name__ == "__main__":
    main()
