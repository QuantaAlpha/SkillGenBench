#!/usr/bin/env python3
"""
CLI validation script for SuperResolution_gen03 task.
Validates sr_output.png and sr_output.npy files.
"""

import argparse
import json
import sys
import os
from pathlib import Path

import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity as ssim
from skimage.metrics import peak_signal_noise_ratio as psnr


def main():
    parser = argparse.ArgumentParser(description="Validate SuperResolution output")
    parser.add_argument("--output", required=True, help="Path to output PNG file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to groundtruth PNG file")
    parser.add_argument("--groundtruth-dir", help="Path to groundtruth directory")
    parser.add_argument("--input-dir", help="Path to input directory")
    
    args = parser.parse_args()
    
    result = {"Process": False, "Result": False, "comments": ""}
    comments = []
    
    try:
        # Determine output directory and required files
        output_png = Path(args.output)
        output_dir = output_png.parent
        output_npy = output_dir / "sr_output.npy"
        
        # Check if both required files exist
        if not output_png.exists():
            comments.append(f"PNG file not found: {output_png}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        if not output_npy.exists():
            comments.append(f"NPY file not found: {output_npy}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        result["Process"] = True
        
        # Load and validate PNG
        try:
            img = Image.open(output_png)
        except Exception as e:
            comments.append(f"Failed to open PNG: {e}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check PNG dimensions (should be 512×384)
        expected_width, expected_height = 512, 384
        if img.size != (expected_width, expected_height):
            comments.append(f"PNG dimensions {img.size} != expected ({expected_width}, {expected_height})")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Convert PNG to numpy array (uint8)
        img_array = np.array(img)
        
        # Load NPY file
        try:
            npy_array = np.load(output_npy)
        except Exception as e:
            comments.append(f"Failed to load NPY file: {e}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # CRITICAL: Validate NPY array properties (catches the skill gap)
        # Check shape: should be (384, 512, 3) - height × width × channels
        expected_shape = (expected_height, expected_width, 3)
        if npy_array.shape != expected_shape:
            comments.append(f"NPY shape {npy_array.shape} != expected {expected_shape}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check dtype: must be uint8, not float32
        if npy_array.dtype != np.uint8:
            comments.append(f"NPY dtype {npy_array.dtype} != expected uint8 (likely saved float32 prediction array instead of uint8 PNG data)")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check value range: must be 0-255 for uint8
        if npy_array.min() < 0 or npy_array.max() > 255:
            comments.append(f"NPY values out of range [0, 255]: min={npy_array.min()}, max={npy_array.max()}")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # CRITICAL: Verify exact pixel match between PNG and NPY
        # This catches if agent saved float32 array instead of uint8 PNG data
        max_diff = np.abs(img_array.astype(np.int32) - npy_array.astype(np.int32)).max()
        if max_diff != 0:
            comments.append(f"NPY array does not exactly match PNG pixel data (max diff={max_diff}). NPY must contain exact uint8 pixel data from PNG, not intermediate float32 prediction.")
            result["comments"] = "; ".join(comments)
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Compare against groundtruth if provided
        if args.groundtruth:
            gt_path = Path(args.groundtruth)
            if not gt_path.exists():
                comments.append(f"Groundtruth file not found: {gt_path}")
                result["comments"] = "; ".join(comments)
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            try:
                gt_img = Image.open(gt_path)
                gt_array = np.array(gt_img)
            except Exception as e:
                comments.append(f"Failed to load groundtruth: {e}")
                result["comments"] = "; ".join(comments)
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            # Check dimensions match
            if gt_array.shape != img_array.shape:
                comments.append(f"Output shape {img_array.shape} != groundtruth shape {gt_array.shape}")
                result["comments"] = "; ".join(comments)
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            # Calculate SSIM
            ssim_value = ssim(gt_array, img_array, channel_axis=2, data_range=255)
            ssim_threshold = 0.99
            if ssim_value < ssim_threshold:
                comments.append(f"SSIM {ssim_value:.4f} < threshold {ssim_threshold}")
                result["comments"] = "; ".join(comments)
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            # Calculate PSNR
            psnr_value = psnr(gt_array, img_array, data_range=255)
            psnr_threshold = 40.0
            if psnr_value < psnr_threshold:
                comments.append(f"PSNR {psnr_value:.2f} < threshold {psnr_threshold}")
                result["comments"] = "; ".join(comments)
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            comments.append(f"All checks passed (SSIM={ssim_value:.4f}, PSNR={psnr_value:.2f}dB)")
        else:
            comments.append("All checks passed (no groundtruth comparison)")
        
        result["Result"] = True
        result["comments"] = "; ".join(comments)
        
    except Exception as e:
        result["comments"] = f"Unexpected error: {str(e)}"
    
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)


if __name__ == "__main__":
    main()
