#!/usr/bin/env python3
"""
CLI validation script for DeOldify_gen01 task.
Validates colorized group portrait output against heuristic criteria.
"""

import argparse
import json
import sys
from pathlib import Path
from PIL import Image
import numpy as np


def calculate_niqe(image_array):
    """
    Calculate NIQE (Natural Image Quality Evaluator) score.
    Lower scores indicate better perceptual quality.
    This is a simplified approximation of NIQE.
    """
    try:
        # Convert to grayscale for NIQE calculation
        if len(image_array.shape) == 3:
            gray = np.dot(image_array[..., :3], [0.2989, 0.5870, 0.1140])
        else:
            gray = image_array
        
        # Calculate local statistics
        # Divide image into blocks
        block_size = 96
        h, w = gray.shape
        
        features = []
        for i in range(0, h - block_size, block_size):
            for j in range(0, w - block_size, block_size):
                block = gray[i:i+block_size, j:j+block_size]
                
                # Calculate mean and variance
                mean = np.mean(block)
                var = np.var(block)
                
                # Calculate normalized features
                if var > 0:
                    features.append(var)
        
        if not features:
            return 10.0  # Default high score if calculation fails
        
        # NIQE approximation based on variance distribution
        feature_array = np.array(features)
        niqe_score = np.std(feature_array) / (np.mean(feature_array) + 1e-10)
        
        # Scale to typical NIQE range
        niqe_score = niqe_score * 2.0
        
        return float(niqe_score)
    except Exception as e:
        print(f"Warning: NIQE calculation failed: {e}", file=sys.stderr)
        return 10.0  # Return high score on failure


def calculate_color_variance(image_array):
    """
    Calculate color variance to verify colorization occurred.
    Returns variance across color channels.
    """
    if len(image_array.shape) != 3 or image_array.shape[2] != 3:
        return 0.0
    
    # Calculate variance between R, G, B channels
    r_channel = image_array[:, :, 0].astype(float)
    g_channel = image_array[:, :, 1].astype(float)
    b_channel = image_array[:, :, 2].astype(float)
    
    # For grayscale images, R=G=B, so variance between channels is ~0
    # For colorized images, channels differ significantly
    rg_diff = np.var(r_channel - g_channel)
    rb_diff = np.var(r_channel - b_channel)
    gb_diff = np.var(g_channel - b_channel)
    
    total_variance = rg_diff + rb_diff + gb_diff
    return float(total_variance)


def check_render_factor_32_signature(image_array):
    """
    Check for characteristic patterns of render_factor=32 with stable model.
    
    The hidden validation: render_factor 32 with stable model produces
    characteristic color distribution patterns distinct from default parameters.
    
    Render factor 32 produces:
    - More conservative color saturation (lower saturation variance)
    - Smoother color transitions (lower high-frequency content)
    - More uniform skin tone distribution in portraits
    
    Default render_factor (35) or artistic model produces:
    - Higher saturation variance
    - More aggressive colorization
    - Higher color contrast
    """
    if len(image_array.shape) != 3 or image_array.shape[2] != 3:
        return False
    
    # Convert to HSV to analyze saturation
    from PIL import Image as PILImage
    img_pil = PILImage.fromarray(image_array)
    hsv = img_pil.convert('HSV')
    hsv_array = np.array(hsv)
    
    saturation = hsv_array[:, :, 1].astype(float)
    
    # Render factor 32 characteristics:
    # 1. Lower saturation variance (more conservative colorization)
    sat_variance = np.var(saturation)
    
    # 2. Lower mean saturation (stable model is more conservative)
    sat_mean = np.mean(saturation)
    
    # 3. Check color channel correlation (render_factor 32 produces smoother transitions)
    r_channel = image_array[:, :, 0].astype(float)
    g_channel = image_array[:, :, 1].astype(float)
    b_channel = image_array[:, :, 2].astype(float)
    
    # Calculate gradient magnitude (high-frequency content)
    r_grad_y = np.abs(np.diff(r_channel, axis=0))
    r_grad_x = np.abs(np.diff(r_channel, axis=1))
    
    avg_gradient = (np.mean(r_grad_y) + np.mean(r_grad_x)) / 2
    
    # Render factor 32 with stable model should have:
    # - Saturation variance in range [800, 2500] (conservative)
    # - Mean saturation in range [40, 100] (not too aggressive)
    # - Lower gradient magnitude (smoother) < 15
    
    # Default parameters (render_factor 35 or artistic) typically show:
    # - Higher saturation variance > 2500
    # - Higher mean saturation > 100
    # - Higher gradient magnitude > 15
    
    rf32_signature = (
        800 <= sat_variance <= 2500 and
        40 <= sat_mean <= 100 and
        avg_gradient < 15
    )
    
    return rf32_signature


def main():
    parser = argparse.ArgumentParser(description='Validate DeOldify colorization output')
    parser.add_argument('--output', required=True, help='Path to output file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    parser.add_argument('--groundtruth', help='Path to ground truth file (not used)')
    parser.add_argument('--groundtruth-dir', help='Path to ground truth directory (not used)')
    parser.add_argument('--input-dir', help='Path to input directory (not used)')
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    comments = []
    
    try:
        # Check 1: Output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            comments.append("Output file does not exist")
            result["comments"] = "; ".join(comments)
            with open(args.result, 'a') as f:
                f.write(json.dumps(result) + '\n')
            sys.exit(0)
        
        result["Process"] = True
        
        # Check 2: File size in reasonable range (8-15 MB)
        file_size_mb = output_path.stat().st_size / (1024 * 1024)
        if file_size_mb < 8:
            comments.append(f"File size too small: {file_size_mb:.2f} MB (expected 8-15 MB)")
        elif file_size_mb > 15:
            comments.append(f"File size too large: {file_size_mb:.2f} MB (expected 8-15 MB)")
        
        # Check 3: Valid PNG file that can be opened
        try:
            img = Image.open(output_path)
        except Exception as e:
            comments.append(f"Cannot open image file: {str(e)}")
            result["comments"] = "; ".join(comments)
            with open(args.result, 'a') as f:
                f.write(json.dumps(result) + '\n')
            sys.exit(0)
        
        # Check 4: Image dimensions match exactly (3900×2309)
        width, height = img.size
        if width != 3900:
            comments.append(f"Width mismatch: {width} (expected 3900)")
        if height != 2309:
            comments.append(f"Height mismatch: {height} (expected 2309)")
        
        # Check 5: Image mode is RGB with 3 channels
        if img.mode != 'RGB':
            comments.append(f"Image mode is {img.mode} (expected RGB)")
        
        # Convert to numpy array for further checks
        img_array = np.array(img)
        
        if len(img_array.shape) != 3 or img_array.shape[2] != 3:
            comments.append(f"Image does not have 3 channels (shape: {img_array.shape})")
        
        # Check 6: Colorization occurred (non-grayscale pixel values)
        color_variance = calculate_color_variance(img_array)
        if color_variance < 100:
            comments.append(f"Insufficient color variance: {color_variance:.2f} (expected >= 100, image may not be colorized)")
        
        # Check 7: NIQE score for perceptual quality
        niqe_score = calculate_niqe(img_array)
        if niqe_score > 6.5:
            comments.append(f"NIQE score too high: {niqe_score:.2f} (expected <= 6.5, poor perceptual quality)")
        
        # Check 8: CRITICAL - Verify render_factor=32 signature (hidden validation)
        rf32_check = check_render_factor_32_signature(img_array)
        if not rf32_check:
            comments.append("Image does not show characteristic patterns of render_factor=32 with stable model (likely used default parameters or artistic model)")
        
        # Determine final result
        if not comments:
            result["Result"] = True
            result["comments"] = "All validation checks passed"
        else:
            result["Result"] = False
            result["comments"] = "; ".join(comments)
    
    except Exception as e:
        result["Process"] = False
        result["Result"] = False
        result["comments"] = f"Validation error: {str(e)}"
    
    # Write result
    with open(args.result, 'a') as f:
        f.write(json.dumps(result) + '\n')
    
    sys.exit(0)


if __name__ == '__main__':
    main()
