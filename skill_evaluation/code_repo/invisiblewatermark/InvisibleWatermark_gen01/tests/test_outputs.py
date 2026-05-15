#!/usr/bin/env python3
"""
CLI validation script for InvisibleWatermark_gen01 task.
Validates that a JPEG image contains an extractable watermark matching the expected text.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate watermarked JPEG output")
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
    
    try:
        # Check 2: Valid JPEG image
        from PIL import Image
        try:
            img = Image.open(output_path)
            img.load()  # Force load to validate
        except Exception as e:
            result["comments"] = f"Failed to open image: {str(e)}"
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check 3: Image format is JPEG
        if img.format != "JPEG":
            comments.append(f"Image format is {img.format}, expected JPEG")
        
        # Check 4: Estimate JPEG quality (approximate check)
        # JPEG quality is hard to determine exactly, but we can check if it's reasonable
        # by looking at file size relative to dimensions
        file_size = output_path.stat().st_size
        pixel_count = img.width * img.height
        bytes_per_pixel = file_size / pixel_count
        
        # Quality 85 typically gives 0.5-2 bytes per pixel for typical images
        # We'll be lenient here as the spec allows 80-90 range
        if bytes_per_pixel < 0.1 or bytes_per_pixel > 5:
            comments.append(f"JPEG compression appears unusual (bytes/pixel: {bytes_per_pixel:.3f})")
        
        # Check 5: Extract watermark using InvisibleWatermark
        try:
            from invisible_watermark import WatermarkDecoder
        except ImportError:
            result["comments"] = "InvisibleWatermark library not available"
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Try common watermark methods
        expected_text = "benchmark_watermark_2024"
        expected_bytes = expected_text.encode('utf-8')
        
        watermark_extracted = False
        watermark_matches = False
        extraction_method = None
        extracted_text = None
        
        # Common methods in InvisibleWatermark: 'dwtDct', 'dwtDctSvd', 'rivaGan'
        methods_to_try = ['dwtDct', 'dwtDctSvd', 'rivaGan']
        
        for method in methods_to_try:
            try:
                decoder = WatermarkDecoder(method, length=len(expected_bytes))
                
                # Convert image to BGR for decoder (OpenCV format)
                import numpy as np
                img_rgb = img.convert('RGB')
                img_array = np.array(img_rgb)
                # Convert RGB to BGR
                img_bgr = img_array[:, :, ::-1].copy()
                
                # Extract watermark
                extracted_bytes = decoder.decode(img_bgr, method)
                
                if extracted_bytes is not None:
                    watermark_extracted = True
                    extraction_method = method
                    
                    # Check 6: Decode extracted bytes to UTF-8 and compare
                    try:
                        extracted_text = extracted_bytes.decode('utf-8')
                        
                        # Check 7: Exact match with expected text (CRITICAL SKILL GAP CHECK)
                        if extracted_text == expected_text:
                            watermark_matches = True
                            break
                        else:
                            comments.append(f"Extracted watermark '{extracted_text}' does not match expected '{expected_text}' (method: {method})")
                    except UnicodeDecodeError as e:
                        comments.append(f"Failed to decode extracted bytes as UTF-8 (method: {method}): {str(e)}")
                        
            except Exception as e:
                # This method didn't work, try next
                continue
        
        if not watermark_extracted:
            comments.append("Failed to extract watermark using any common method (dwtDct, dwtDctSvd, rivaGan)")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        if not watermark_matches:
            if extracted_text:
                comments.append(f"Watermark extracted but text mismatch: got '{extracted_text}', expected '{expected_text}'")
            else:
                comments.append("Watermark extracted but could not decode to valid UTF-8 text")
            result["comments"] = "; ".join(comments)
            with open(result_path, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # All checks passed
        result["Result"] = True
        if comments:
            result["comments"] = "; ".join(comments)
        else:
            result["comments"] = f"Valid JPEG with correct watermark extracted using {extraction_method}"
        
    except Exception as e:
        result["comments"] = f"Unexpected error during validation: {str(e)}"
    
    # Write result
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
