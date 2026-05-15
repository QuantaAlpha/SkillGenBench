#!/usr/bin/env python3
"""
CLI validation script for Pillow_gen02 task.
Validates GIF output with transparency preservation from palette-mode PNG.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate GIF output with transparency preservation")
    parser.add_argument("--output", required=True, help="Path to output GIF file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to reference GIF file")
    parser.add_argument("--groundtruth-dir", help="Path to groundtruth directory")
    parser.add_argument("--input-dir", help="Path to input directory")
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    try:
        from PIL import Image
        import numpy as np
        from skimage.metrics import structural_similarity as ssim
    except ImportError as e:
        result["comments"] = f"Failed to import required libraries: {e}"
        with open(args.result, "a") as f:
            f.write(json.dumps(result) + "\n")
        sys.exit(0)
    
    output_path = Path(args.output)
    
    # Check 1: File exists
    if not output_path.exists():
        result["comments"] = "Output file does not exist"
        with open(args.result, "a") as f:
            f.write(json.dumps(result) + "\n")
        sys.exit(0)
    
    result["Process"] = True
    
    try:
        # Check 2: Open and validate output GIF
        try:
            output_img = Image.open(output_path)
        except Exception as e:
            result["comments"] = f"Failed to open output GIF: {e}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check 3: Verify format is GIF
        if output_img.format != "GIF":
            result["comments"] = f"Output format is {output_img.format}, expected GIF"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check 4: Verify dimensions (50x50)
        if output_img.size != (50, 50):
            result["comments"] = f"Output dimensions are {output_img.size}, expected (50, 50)"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check 5: Verify mode is palette 'P'
        if output_img.mode != "P":
            result["comments"] = f"Output mode is {output_img.mode}, expected P (palette mode)"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check 6: CRITICAL - Verify transparency index is set (catches the skill gap)
        # This is the key check that validates the agent correctly preserved transparency
        if "transparency" not in output_img.info:
            result["comments"] = "Output GIF missing transparency index - transparency not preserved correctly"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        transparency_index = output_img.info.get("transparency")
        if transparency_index is None:
            result["comments"] = "Transparency index is None - transparency not preserved"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Verify transparency index is valid (within palette range)
        palette = output_img.getpalette()
        if palette is None:
            result["comments"] = "Output GIF has no palette"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        max_palette_index = len(palette) // 3 - 1
        if not (0 <= transparency_index <= max_palette_index):
            result["comments"] = f"Transparency index {transparency_index} out of valid palette range [0, {max_palette_index}]"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check 7: Compare against reference using SSIM
        if args.groundtruth:
            ref_path = Path(args.groundtruth)
            if not ref_path.exists():
                result["comments"] = "Reference file does not exist"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            try:
                ref_img = Image.open(ref_path)
            except Exception as e:
                result["comments"] = f"Failed to open reference GIF: {e}"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            # Convert both to RGBA for comparison (preserves transparency)
            output_rgba = output_img.convert("RGBA")
            ref_rgba = ref_img.convert("RGBA")
            
            # Convert to numpy arrays
            output_array = np.array(output_rgba)
            ref_array = np.array(ref_rgba)
            
            # Compute SSIM on each channel separately, then average
            ssim_scores = []
            for channel in range(4):  # R, G, B, A
                channel_ssim = ssim(
                    ref_array[:, :, channel],
                    output_array[:, :, channel],
                    data_range=255
                )
                ssim_scores.append(channel_ssim)
            
            avg_ssim = np.mean(ssim_scores)
            
            # Check SSIM threshold (0.99 minimum)
            if avg_ssim < 0.99:
                result["comments"] = f"SSIM score {avg_ssim:.4f} below threshold 0.99 - transparency or visual fidelity not preserved correctly"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
            
            # Additional check: Verify alpha channel preservation
            # Check that transparent pixels (alpha=0) are preserved
            output_alpha = output_array[:, :, 3]
            ref_alpha = ref_array[:, :, 3]
            
            # Count transparent pixels in reference
            ref_transparent = np.sum(ref_alpha == 0)
            output_transparent = np.sum(output_alpha == 0)
            
            # Allow small tolerance for edge effects, but should be very close
            if ref_transparent > 0:
                transparency_ratio = output_transparent / ref_transparent
                if transparency_ratio < 0.95 or transparency_ratio > 1.05:
                    result["comments"] = f"Transparent pixel count mismatch: reference has {ref_transparent}, output has {output_transparent} - transparency not correctly preserved"
                    with open(args.result, "a") as f:
                        f.write(json.dumps(result) + "\n")
                    sys.exit(0)
        
        # All checks passed
        result["Result"] = True
        result["comments"] = "Output GIF correctly preserves transparency with valid format, dimensions, and visual fidelity"
        
    except Exception as e:
        result["comments"] = f"Validation error: {e}"
    
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
