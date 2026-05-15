#!/usr/bin/env python3
"""
CLI validation script for DeOldify_gen05 task.
Validates colorized portrait output for natural skin tones without blue bias.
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
    
    result = {"Process": False, "Result": False, "comments": ""}
    comments = []

    try:
        # Check 1: File exists
        if not output_path.exists():
            comments.append("Output file does not exist")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        # Check 2: Valid image file
        try:
            from PIL import Image
            import numpy as np
        except ImportError:
            comments.append("Required libraries (PIL, numpy) not available")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        try:
            img = Image.open(output_path)
        except Exception as e:
            comments.append(f"Failed to open image: {str(e)}")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        result["Process"] = True

        # Check 3: Image dimensions
        expected_width = 3546
        expected_height = 2144
        if img.size != (expected_width, expected_height):
            comments.append(f"Image dimensions {img.size} do not match expected ({expected_width}, {expected_height})")
        
        # Check 4: Image mode (RGB)
        if img.mode != "RGB":
            comments.append(f"Image mode '{img.mode}' is not RGB")

        # Check 5: PNG format
        if img.format != "PNG":
            comments.append(f"Image format '{img.format}' is not PNG")

        # Convert to numpy array for analysis
        img_array = np.array(img)
        
        # Check 6: Skin tone analysis - detect skin regions and check for blue bias
        # Use a simple skin tone detection heuristic based on RGB values
        # Typical skin tone ranges: R > G > B, with specific thresholds
        r = img_array[:, :, 0].astype(float)
        g = img_array[:, :, 1].astype(float)
        b = img_array[:, :, 2].astype(float)
        
        # Skin detection heuristic (simplified)
        # Skin typically has: R > 95, G > 40, B > 20, R > G, R > B, |R-G| > 15
        skin_mask = (
            (r > 95) & (g > 40) & (b > 20) &
            (r > g) & (r > b) &
            (np.abs(r - g) > 15) &
            (r < 255) & (g < 255) & (b < 255)  # Avoid pure white
        )
        
        num_skin_pixels = np.sum(skin_mask)
        
        if num_skin_pixels < 1000:
            comments.append("Insufficient skin pixels detected for analysis (possible colorization failure)")
        else:
            # Extract skin tone RGB values
            skin_r = r[skin_mask]
            skin_g = g[skin_mask]
            skin_b = b[skin_mask]
            
            avg_r = np.mean(skin_r)
            avg_g = np.mean(skin_g)
            avg_b = np.mean(skin_b)
            
            # Check for blue bias (blue should not exceed red by more than 10 units)
            blue_red_diff = avg_b - avg_r
            max_blue_red_diff = 10
            
            if blue_red_diff > max_blue_red_diff:
                comments.append(f"Blue bias detected in skin tones: blue exceeds red by {blue_red_diff:.1f} units (max allowed: {max_blue_red_diff})")
            
            # Check 7: Saturation analysis (HSV)
            # Convert skin pixels to HSV to check saturation
            # For natural photographic skin tones, saturation should be below 0.4
            from colorsys import rgb_to_hsv
            
            # Sample skin pixels for HSV analysis (use subset for efficiency)
            sample_size = min(10000, num_skin_pixels)
            sample_indices = np.random.choice(num_skin_pixels, sample_size, replace=False)
            
            saturations = []
            for idx in sample_indices:
                r_val = skin_r[idx] / 255.0
                g_val = skin_g[idx] / 255.0
                b_val = skin_b[idx] / 255.0
                h, s, v = rgb_to_hsv(r_val, g_val, b_val)
                saturations.append(s)
            
            avg_saturation = np.mean(saturations)
            max_skin_saturation = 0.4
            
            if avg_saturation > max_skin_saturation:
                comments.append(f"Skin saturation too high: {avg_saturation:.3f} (max allowed: {max_skin_saturation}). Indicates artistic rather than stable model colorization")
        
        # Check 8: NIQE score for perceptual quality
        try:
            import cv2
            # Convert PIL image to cv2 format
            img_cv = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
            
            # Try to compute NIQE if available
            try:
                # NIQE requires specific setup, try basic quality check instead
                # Check if image has reasonable contrast and isn't washed out
                gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
                std_dev = np.std(gray)
                
                if std_dev < 20:
                    comments.append("Image appears washed out (low contrast)")
                
                # Simple quality heuristic: check for reasonable dynamic range
                min_val = np.min(gray)
                max_val = np.max(gray)
                dynamic_range = max_val - min_val
                
                if dynamic_range < 100:
                    comments.append("Poor dynamic range in colorized image")
                    
            except Exception:
                # NIQE computation failed, skip
                pass
                
        except ImportError:
            # OpenCV not available, skip NIQE check
            pass

        # Determine final result
        if len(comments) == 0:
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
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
