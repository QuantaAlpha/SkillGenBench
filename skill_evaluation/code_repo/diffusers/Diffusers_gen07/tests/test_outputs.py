#!/usr/bin/env python3
"""
CLI validation script for Diffusers_gen07: 4x super-resolution upscaling task.
Validates that the output is a proper 2048x2048 PNG with good perceptual quality.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate super-resolution output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    args = parser.parse_args()

    output_path = Path(args.output)
    result_path = Path(args.result)
    
    result = {"Process": False, "Result": False, "comments": ""}
    comments = []

    try:
        # Check 1: Output file exists
        if not output_path.exists():
            comments.append("Output file does not exist")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        result["Process"] = True
        
        # Check 2: Valid image file (PNG)
        try:
            from PIL import Image
            img = Image.open(output_path)
        except Exception as e:
            comments.append(f"Failed to open image: {str(e)}")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check 3: Image format is PNG
        if img.format != "PNG":
            comments.append(f"Image format is {img.format}, expected PNG")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check 4: Exact dimensions (2048x2048)
        width, height = img.size
        if width != 2048 or height != 2048:
            comments.append(f"Image dimensions are {width}x{height}, expected 2048x2048")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check 5: RGB color mode with 3 channels
        if img.mode != "RGB":
            comments.append(f"Image mode is {img.mode}, expected RGB")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check 6: NIQE score for perceptual quality
        # This is the critical check that catches the noise_level pitfall
        # Poor noise_level configuration results in degraded quality and high NIQE scores
        try:
            import numpy as np
            import cv2
            
            # Convert PIL image to numpy array
            img_array = np.array(img)
            
            # Convert RGB to grayscale for NIQE calculation
            if len(img_array.shape) == 3:
                gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            else:
                gray = img_array
            
            # Compute NIQE score
            niqe_score = compute_niqe(gray)
            
            # NIQE threshold: lower is better quality
            # Threshold of 6.5 ensures proper diffusion-based enhancement
            # Poor noise_level configuration typically results in NIQE > 6.5
            if niqe_score > 6.5:
                comments.append(f"NIQE score {niqe_score:.2f} exceeds threshold 6.5, indicating poor perceptual quality (likely incorrect noise_level configuration)")
                result["comments"] = "; ".join(comments)
                with open(result_path, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            comments.append(f"All checks passed; NIQE score: {niqe_score:.2f}")
            
        except Exception as e:
            comments.append(f"Failed to compute NIQE score: {str(e)}")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # All checks passed
        result["Result"] = True
        result["comments"] = "; ".join(comments)
        
    except Exception as e:
        result["comments"] = f"Unexpected error: {str(e)}"
    
    # Write result
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)


def compute_niqe(gray_img):
    """
    Compute NIQE (Natural Image Quality Evaluator) score.
    Lower scores indicate better perceptual quality.
    
    This is a simplified implementation based on the NIQE algorithm.
    """
    import numpy as np
    from scipy.ndimage import gaussian_filter
    from scipy.special import gamma
    
    # Ensure float type
    img = gray_img.astype(np.float64)
    
    # Parameters
    patch_size = 96
    stride = 32
    
    # Extract patches
    patches = []
    h, w = img.shape
    for i in range(0, h - patch_size + 1, stride):
        for j in range(0, w - patch_size + 1, stride):
            patch = img[i:i+patch_size, j:j+patch_size]
            patches.append(patch)
    
    if len(patches) == 0:
        # Image too small, use whole image
        patches = [img]
    
    # Compute features for each patch
    features = []
    for patch in patches:
        # Local mean removal
        mu = np.mean(patch)
        sigma = np.std(patch)
        
        if sigma < 1e-10:
            continue
        
        normalized = (patch - mu) / (sigma + 1e-10)
        
        # Compute MSCN (Mean Subtracted Contrast Normalized) coefficients
        # Using a simplified approach
        
        # Compute shape and scale parameters of GGD
        alpha, sigma_sq = estimate_ggd_params(normalized.flatten())
        
        # Compute pairwise products for adjacent coefficients
        h_prod = normalized[:, :-1] * normalized[:, 1:]
        v_prod = normalized[:-1, :] * normalized[1:, :]
        d1_prod = normalized[:-1, :-1] * normalized[1:, 1:]
        d2_prod = normalized[1:, :-1] * normalized[:-1, 1:]
        
        # Estimate AGGD parameters for pairwise products
        eta_h, sigma_h_l, sigma_h_r = estimate_aggd_params(h_prod.flatten())
        eta_v, sigma_v_l, sigma_v_r = estimate_aggd_params(v_prod.flatten())
        eta_d1, sigma_d1_l, sigma_d1_r = estimate_aggd_params(d1_prod.flatten())
        eta_d2, sigma_d2_l, sigma_d2_r = estimate_aggd_params(d2_prod.flatten())
        
        # Feature vector
        feat = [alpha, sigma_sq,
                eta_h, sigma_h_l, sigma_h_r,
                eta_v, sigma_v_l, sigma_v_r,
                eta_d1, sigma_d1_l, sigma_d1_r,
                eta_d2, sigma_d2_l, sigma_d2_r]
        
        features.append(feat)
    
    if len(features) == 0:
        return 10.0  # High score for degenerate case
    
    # Average features across patches
    features = np.array(features)
    mean_features = np.mean(features, axis=0)
    
    # Pristine model parameters (pre-trained on natural images)
    # These are simplified representative values
    pristine_mean = np.array([0.9, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0, 1.0, 
                              0.0, 1.0, 1.0, 0.0, 1.0, 1.0])
    pristine_cov = np.eye(14) * 0.1
    
    # Compute Mahalanobis distance (simplified NIQE score)
    diff = mean_features - pristine_mean
    try:
        inv_cov = np.linalg.inv(pristine_cov)
        niqe_score = np.sqrt(diff @ inv_cov @ diff.T)
    except:
        # Fallback to Euclidean distance
        niqe_score = np.linalg.norm(diff)
    
    return float(niqe_score)


def estimate_ggd_params(x):
    """Estimate Generalized Gaussian Distribution parameters."""
    import numpy as np
    from scipy.special import gamma
    
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return 1.0, 1.0
    
    sigma_sq = np.var(x)
    if sigma_sq < 1e-10:
        return 1.0, 1e-10
    
    # Estimate shape parameter alpha
    r = np.mean(np.abs(x)) ** 2 / (np.mean(x ** 2) + 1e-10)
    
    # Solve for alpha using approximation
    if r < 0.5:
        alpha = 2.0
    elif r > 0.95:
        alpha = 0.5
    else:
        alpha = 1.0
    
    return alpha, sigma_sq


def estimate_aggd_params(x):
    """Estimate Asymmetric Generalized Gaussian Distribution parameters."""
    import numpy as np
    
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return 0.0, 1.0, 1.0
    
    # Split into left and right
    left = x[x < 0]
    right = x[x >= 0]
    
    # Estimate parameters
    eta = np.mean(x)
    
    if len(left) > 0:
        sigma_l = np.std(left)
    else:
        sigma_l = 1.0
    
    if len(right) > 0:
        sigma_r = np.std(right)
    else:
        sigma_r = 1.0
    
    if sigma_l < 1e-10:
        sigma_l = 1e-10
    if sigma_r < 1e-10:
        sigma_r = 1e-10
    
    return eta, sigma_l, sigma_r


if __name__ == "__main__":
    main()
