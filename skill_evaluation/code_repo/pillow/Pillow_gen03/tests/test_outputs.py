#!/usr/bin/env python3
"""
CLI validation script for Pillow_gen03: PNG to GIF conversion with transparency preservation.
"""

import argparse
import json
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate PNG to GIF conversion with transparency")
    parser.add_argument("--output", required=True, help="Path to output GIF file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to reference PNG file")
    parser.add_argument("--groundtruth-dir", help="Path to groundtruth directory")
    parser.add_argument("--input-dir", help="Path to input directory")
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    try:
        # Import required libraries
        try:
            from PIL import Image
            import numpy as np
        except ImportError as e:
            result["comments"] = f"Failed to import required libraries: {e}"
            write_result(args.result, result)
            return
        
        # Check output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            result["comments"] = "Output file does not exist"
            write_result(args.result, result)
            return
        
        # Mark process as successful (file exists)
        result["Process"] = True
        
        # Try to open the output as an image
        try:
            output_img = Image.open(output_path)
        except Exception as e:
            result["comments"] = f"Failed to open output file as image: {e}"
            write_result(args.result, result)
            return
        
        # Check if output is GIF format
        if output_img.format != "GIF":
            result["comments"] = f"Output format is {output_img.format}, expected GIF"
            write_result(args.result, result)
            return
        
        # Check if image mode is palette-based ('P')
        if output_img.mode != "P":
            result["comments"] = f"Output mode is {output_img.mode}, expected P (palette-based)"
            write_result(args.result, result)
            return
        
        # CRITICAL: Check if transparency is preserved (skill gap validation)
        # The GIF must have a transparency index set in its info dictionary
        if "transparency" not in output_img.info:
            result["comments"] = "GIF does not have transparency index set - transparency not preserved"
            write_result(args.result, result)
            return
        
        transparency_index = output_img.info["transparency"]
        
        # Verify transparency index is valid (should be within palette range)
        if not isinstance(transparency_index, int) or transparency_index < 0:
            result["comments"] = f"Invalid transparency index: {transparency_index}"
            write_result(args.result, result)
            return
        
        # Load reference PNG if provided
        reference_path = None
        if args.groundtruth:
            reference_path = Path(args.groundtruth)
        elif args.groundtruth_dir:
            # Look for source.png in groundtruth directory
            reference_path = Path(args.groundtruth_dir) / "Pillow_gen03_input" / "source.png"
        elif args.input_dir:
            # Look for source.png in input directory
            reference_path = Path(args.input_dir) / "source.png"
        
        if reference_path and reference_path.exists():
            try:
                ref_img = Image.open(reference_path)
                
                # Check dimensions match
                if output_img.size != ref_img.size:
                    result["comments"] = f"Dimensions mismatch: output {output_img.size} vs reference {ref_img.size}"
                    write_result(args.result, result)
                    return
                
                # Verify that transparent pixels in PNG are mapped to transparency index in GIF
                # Convert both to RGBA for comparison
                ref_rgba = ref_img.convert("RGBA")
                
                # Get the output image data with transparency applied
                # Convert GIF to RGBA to check transparency preservation
                output_rgba = output_img.convert("RGBA")
                
                ref_array = np.array(ref_rgba)
                output_array = np.array(output_rgba)
                
                # Check that pixels that were transparent in PNG are transparent in GIF
                # Alpha channel is the 4th channel (index 3)
                ref_alpha = ref_array[:, :, 3]
                output_alpha = output_array[:, :, 3]
                
                # Find pixels that should be transparent (alpha < 128 in reference)
                transparent_mask = ref_alpha < 128
                
                if np.any(transparent_mask):
                    # Check that these pixels are also transparent in output
                    output_transparent = output_alpha[transparent_mask]
                    
                    # Most should be transparent (alpha < 128)
                    transparent_ratio = np.sum(output_transparent < 128) / len(output_transparent)
                    
                    if transparent_ratio < 0.9:  # Allow some tolerance for anti-aliasing
                        result["comments"] = f"Transparency not preserved: only {transparent_ratio:.2%} of transparent pixels remain transparent"
                        write_result(args.result, result)
                        return
                
                # Calculate SSIM for visual similarity check
                try:
                    from skimage.metrics import structural_similarity as ssim
                    
                    # Convert to grayscale for SSIM (or use RGB channels)
                    ref_gray = np.array(ref_img.convert("L"))
                    
                    # For GIF, we need to handle transparency properly
                    # Create a white background composite for fair comparison
                    output_composite = Image.new("RGBA", output_img.size, (255, 255, 255, 255))
                    output_composite.paste(output_img, (0, 0), output_img)
                    
                    ref_composite = Image.new("RGBA", ref_img.size, (255, 255, 255, 255))
                    ref_composite.paste(ref_img, (0, 0), ref_img)
                    
                    ref_gray = np.array(ref_composite.convert("L"))
                    output_gray = np.array(output_composite.convert("L"))
                    
                    ssim_value = ssim(ref_gray, output_gray)
                    
                    if ssim_value < 0.95:
                        result["comments"] = f"SSIM {ssim_value:.3f} below threshold 0.95 - visual quality not preserved"
                        write_result(args.result, result)
                        return
                        
                except ImportError:
                    # SSIM library not available, skip this check
                    pass
                    
            except Exception as e:
                result["comments"] = f"Error comparing with reference: {e}"
                write_result(args.result, result)
                return
        
        # Additional validation: Check that palette actually uses the transparency index
        # Sample some corner pixels which are typically transparent
        output_data = np.array(output_img)
        corners = [
            output_data[0, 0],
            output_data[0, -1],
            output_data[-1, 0],
            output_data[-1, -1]
        ]
        
        # At least some corners should use the transparency index
        # (assuming the source PNG has transparent corners)
        if reference_path and reference_path.exists():
            ref_img = Image.open(reference_path)
            ref_rgba = ref_img.convert("RGBA")
            ref_array = np.array(ref_rgba)
            
            # Check if corners are transparent in reference
            corner_coords = [(0, 0), (0, ref_array.shape[1]-1), 
                           (ref_array.shape[0]-1, 0), (ref_array.shape[0]-1, ref_array.shape[1]-1)]
            
            transparent_corners = []
            for y, x in corner_coords:
                if ref_array[y, x, 3] < 128:  # Transparent in reference
                    transparent_corners.append((y, x))
            
            if transparent_corners:
                # Check that these corners use transparency index in GIF
                corners_using_transparency = 0
                for y, x in transparent_corners:
                    if output_data[y, x] == transparency_index:
                        corners_using_transparency += 1
                
                if corners_using_transparency == 0:
                    result["comments"] = "Transparent regions in PNG are not mapped to transparency index in GIF"
                    write_result(args.result, result)
                    return
        
        # All checks passed
        result["Result"] = True
        result["comments"] = "GIF conversion successful with transparency preserved"
        
    except Exception as e:
        result["comments"] = f"Unexpected error during validation: {e}"
    
    write_result(args.result, result)

def write_result(result_path, result):
    """Write result JSON to file."""
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")

if __name__ == "__main__":
    main()
    sys.exit(0)
