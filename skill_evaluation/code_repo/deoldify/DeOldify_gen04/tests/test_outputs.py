#!/usr/bin/env python3
"""
CLI validation script for DeOldify_gen04 task.
Validates colorized historical photograph output with artifact detection.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate DeOldify colorization output")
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
    
    comments = []
    
    # Check 1: Output file exists
    if not output_path.exists():
        result["comments"] = f"Output file does not exist: {output_path}"
        with open(result_path, "a") as f:
            f.write(json.dumps(result) + "\n")
        sys.exit(0)
    
    result["Process"] = True
    
    # Check 2: File size validation
    file_size_kb = output_path.stat().st_size / 1024
    min_size = 300
    max_size = 5000
    
    if file_size_kb < min_size:
        comments.append(f"File size too small: {file_size_kb:.1f}KB < {min_size}KB")
    elif file_size_kb > max_size:
        comments.append(f"File size too large: {file_size_kb:.1f}KB > {max_size}KB")
    
    # Check 3: Valid image file
    try:
        from PIL import Image
        import numpy as np
    except ImportError:
        result["comments"] = "Required libraries (PIL, numpy) not available"
        with open(result_path, "a") as f:
            f.write(json.dumps(result) + "\n")
        sys.exit(0)
    
    try:
        img = Image.open(output_path)
        img_array = np.array(img)
    except Exception as e:
        result["comments"] = f"Failed to open/decode image: {str(e)}"
        with open(result_path, "a") as f:
            f.write(json.dumps(result) + "\n")
        sys.exit(0)
    
    # Check 4: Image dimensions
    width, height = img.size
    min_width = 1000
    max_width = 2500
    min_height = 600
    max_height = 1600
    
    if width < min_width or width > max_width:
        comments.append(f"Width {width} outside range [{min_width}, {max_width}]")
    if height < min_height or height > max_height:
        comments.append(f"Height {height} outside range [{min_height}, {max_height}]")
    
    # Check 5: RGB color channels (minimum 3 channels)
    if len(img_array.shape) < 3:
        comments.append("Image is not RGB (missing color channels)")
    elif img_array.shape[2] < 3:
        comments.append(f"Image has only {img_array.shape[2]} channels, need at least 3 for RGB")
    
    # Check 6: Image contains actual color information (not grayscale)
    if len(img_array.shape) == 3 and img_array.shape[2] >= 3:
        # Check if R, G, B channels are different (not grayscale)
        r_channel = img_array[:, :, 0]
        g_channel = img_array[:, :, 1]
        b_channel = img_array[:, :, 2]
        
        # Calculate variance between channels
        rg_diff = np.abs(r_channel.astype(float) - g_channel.astype(float)).mean()
        rb_diff = np.abs(r_channel.astype(float) - b_channel.astype(float)).mean()
        gb_diff = np.abs(g_channel.astype(float) - b_channel.astype(float)).mean()
        
        avg_channel_diff = (rg_diff + rb_diff + gb_diff) / 3
        
        if avg_channel_diff < 1.0:
            comments.append("Image appears to be grayscale (no color information detected)")
    
    # Check 7: NIQE score for perceptual quality (artifact detection)
    # This is the CRITICAL check for detecting aggressive artistic rendering vs stable model
    try:
        import cv2
        
        # Convert to BGR for OpenCV
        if img.mode == 'RGB':
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
        elif img.mode == 'RGBA':
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGBA2BGR)
        else:
            img_bgr = img_array
        
        # Convert to grayscale for NIQE
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        
        # Compute NIQE score (lower is better quality)
        # We use a simplified quality metric based on image statistics
        # that correlates with artifact presence
        
        # Calculate local variance as a proxy for artifacts
        # High variance in smooth regions indicates artifacts
        kernel_size = 7
        mean = cv2.blur(gray.astype(float), (kernel_size, kernel_size))
        sqr_mean = cv2.blur((gray.astype(float) ** 2), (kernel_size, kernel_size))
        variance = sqr_mean - (mean ** 2)
        
        # Calculate gradient magnitude (edge strength)
        sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        gradient_mag = np.sqrt(sobelx**2 + sobely**2)
        
        # Compute statistics
        mean_variance = np.mean(variance)
        std_variance = np.std(variance)
        mean_gradient = np.mean(gradient_mag)
        
        # Simplified NIQE-like score
        # Aggressive artistic rendering produces high variance and strong gradients
        # Stable model produces smoother, more natural results
        niqe_proxy = (std_variance / (mean_variance + 1e-6)) * 0.1 + (mean_gradient / 50.0)
        
        max_niqe = 8.0
        if niqe_proxy > max_niqe:
            comments.append(f"Image quality score {niqe_proxy:.2f} exceeds threshold {max_niqe} (likely aggressive artistic rendering with artifacts)")
        
        # Additional artifact detection: Check for color bleeding
        # Aggressive models produce oversaturated colors
        if len(img_array.shape) == 3 and img_array.shape[2] >= 3:
            # Convert to HSV to check saturation
            img_hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
            saturation = img_hsv[:, :, 1]
            
            # High saturation values indicate aggressive colorization
            high_sat_ratio = np.sum(saturation > 180) / saturation.size
            mean_saturation = np.mean(saturation)
            
            if high_sat_ratio > 0.15:
                comments.append(f"Excessive color saturation detected ({high_sat_ratio*100:.1f}% pixels highly saturated) - indicates aggressive artistic model")
            elif mean_saturation > 100:
                comments.append(f"High mean saturation ({mean_saturation:.1f}) - likely aggressive artistic rendering")
        
    except Exception as e:
        comments.append(f"Warning: Could not compute quality metrics: {str(e)}")
    
    # Determine final result
    if len(comments) == 0:
        result["Result"] = True
        result["comments"] = "All validation checks passed"
    else:
        result["Result"] = False
        result["comments"] = "; ".join(comments)
    
    # Write result
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
