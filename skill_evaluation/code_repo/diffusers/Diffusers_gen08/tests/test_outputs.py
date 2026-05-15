#!/usr/bin/env python3
"""
CLI validation script for Diffusers_gen08: Stable Diffusion Super-Resolution Upscaling
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate upscaled landscape image")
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
            comments.append(f"Output file '{output_path}' does not exist")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check 2: Valid image file
        try:
            from PIL import Image
            img = Image.open(output_path)
        except Exception as e:
            comments.append(f"Failed to open image: {str(e)}")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        result["Process"] = True
        
        # Check 3: Exact dimensions (7092×5760)
        expected_width = 7092
        expected_height = 5760
        actual_width, actual_height = img.size
        
        if actual_width != expected_width or actual_height != expected_height:
            comments.append(f"Incorrect dimensions: expected {expected_width}×{expected_height}, got {actual_width}×{actual_height}")
        
        # Check 4: RGB mode with 3 channels
        if img.mode != "RGB":
            comments.append(f"Incorrect color mode: expected RGB, got {img.mode}")
        
        # Check 5: File size threshold (minimum 15 MB)
        file_size_mb = output_path.stat().st_size / (1024 * 1024)
        min_file_size_mb = 15.0
        
        if file_size_mb < min_file_size_mb:
            comments.append(f"File size too small ({file_size_mb:.2f} MB < {min_file_size_mb} MB), likely simple interpolation not diffusion-based")
        
        # Check 6: NIQE score for perceptual quality
        try:
            import numpy as np
            import cv2
            
            # Convert PIL to numpy array
            img_array = np.array(img)
            
            # Convert RGB to grayscale for NIQE
            if len(img_array.shape) == 3:
                gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            else:
                gray = img_array
            
            # Compute NIQE score
            niqe_score = compute_niqe(gray)
            niqe_max = 8.0
            
            if niqe_score > niqe_max:
                comments.append(f"NIQE score too high ({niqe_score:.2f} > {niqe_max}), indicating poor perceptual quality")
            
        except Exception as e:
            comments.append(f"Warning: Could not compute NIQE score: {str(e)}")
        
        # Check 7: Skill gap validation - detect simple interpolation vs diffusion-based upscaling
        # Compare edge sharpness and texture complexity
        try:
            # Compute Laplacian variance (edge sharpness metric)
            img_array = np.array(img.convert('L'))  # Convert to grayscale
            laplacian = cv2.Laplacian(img_array, cv2.CV_64F)
            laplacian_var = laplacian.var()
            
            # Diffusion-based upscaling should have higher edge sharpness
            # Simple interpolation typically has laplacian variance < 100 for this size
            # Diffusion-based should be significantly higher
            min_laplacian_var = 150.0
            
            if laplacian_var < min_laplacian_var:
                comments.append(f"Low edge sharpness (Laplacian variance: {laplacian_var:.2f}), likely simple interpolation not diffusion-based super-resolution")
            
            # Additional check: High-frequency content analysis
            # Compute FFT to check for high-frequency components
            f_transform = np.fft.fft2(img_array)
            f_shift = np.fft.fftshift(f_transform)
            magnitude_spectrum = np.abs(f_shift)
            
            # Check high-frequency energy (outer regions of spectrum)
            h, w = magnitude_spectrum.shape
            center_h, center_w = h // 2, w // 2
            radius = min(h, w) // 4
            
            # Create mask for high-frequency region
            y, x = np.ogrid[:h, :w]
            mask = ((x - center_w)**2 + (y - center_h)**2) > radius**2
            
            high_freq_energy = np.sum(magnitude_spectrum[mask])
            total_energy = np.sum(magnitude_spectrum)
            high_freq_ratio = high_freq_energy / total_energy if total_energy > 0 else 0
            
            # Diffusion-based upscaling should preserve more high-frequency content
            min_high_freq_ratio = 0.15
            
            if high_freq_ratio < min_high_freq_ratio:
                comments.append(f"Low high-frequency content ratio ({high_freq_ratio:.4f}), suggests simple interpolation rather than diffusion-based processing")
            
        except Exception as e:
            comments.append(f"Warning: Could not perform edge sharpness analysis: {str(e)}")
        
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
        result["comments"] = f"Unexpected error during validation: {str(e)}"
    
    # Write result
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)


def compute_niqe(gray_img):
    """
    Compute NIQE (Natural Image Quality Evaluator) score.
    Lower scores indicate better perceptual quality.
    """
    try:
        import cv2
        import numpy as np
        from scipy.ndimage import gaussian_filter
        from scipy.special import gamma
        
        # Ensure float type
        img = gray_img.astype(np.float64)
        
        # Compute local mean and variance
        mu = gaussian_filter(img, sigma=7/6)
        mu_sq = gaussian_filter(img**2, sigma=7/6)
        sigma = np.sqrt(np.abs(mu_sq - mu**2))
        
        # Normalize
        structdis = (img - mu) / (sigma + 1)
        
        # Compute features on patches
        patch_size = 96
        stride = 32
        
        features = []
        h, w = structdis.shape
        
        for i in range(0, h - patch_size + 1, stride):
            for j in range(0, w - patch_size + 1, stride):
                patch = structdis[i:i+patch_size, j:j+patch_size]
                
                # Compute shape and scale parameters
                alpha, beta = estimate_aggd_params(patch)
                features.extend([alpha, beta])
                
                # Limit number of patches for performance
                if len(features) > 1000:
                    break
            if len(features) > 1000:
                break
        
        # Simple NIQE approximation based on feature statistics
        features = np.array(features)
        niqe_score = np.std(features) * 10  # Simplified metric
        
        return niqe_score
        
    except Exception as e:
        # Fallback: use simpler quality metric
        return estimate_simple_quality(gray_img)


def estimate_aggd_params(patch):
    """Estimate AGGD (Asymmetric Generalized Gaussian Distribution) parameters."""
    patch = patch.flatten()
    
    # Remove outliers
    patch = patch[np.abs(patch) < 3 * np.std(patch)]
    
    if len(patch) == 0:
        return 1.0, 1.0
    
    # Estimate shape parameter (alpha)
    variance = np.var(patch)
    mean_abs = np.mean(np.abs(patch))
    
    if mean_abs < 1e-10:
        return 1.0, 1.0
    
    r = variance / (mean_abs ** 2)
    
    # Approximate alpha from r
    if r < 0.5:
        alpha = 4.0
    elif r < 1.0:
        alpha = 2.0
    else:
        alpha = 1.0
    
    # Beta (scale parameter)
    beta = np.sqrt(variance)
    
    return alpha, beta


def estimate_simple_quality(gray_img):
    """Fallback simple quality estimation."""
    import cv2
    import numpy as np
    
    # Compute gradient magnitude
    sobelx = cv2.Sobel(gray_img, cv2.CV_64F, 1, 0, ksize=3)
    sobely = cv2.Sobel(gray_img, cv2.CV_64F, 0, 1, ksize=3)
    gradient_mag = np.sqrt(sobelx**2 + sobely**2)
    
    # Quality inversely related to gradient variance
    quality = 10.0 / (1.0 + np.std(gradient_mag) / 100.0)
    
    return quality


if __name__ == "__main__":
    main()
