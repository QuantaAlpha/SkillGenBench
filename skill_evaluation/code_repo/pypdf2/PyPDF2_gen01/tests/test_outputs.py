#!/usr/bin/env python3
"""
CLI validation script for PyPDF2_gen01 task.
Validates that the output PDF contains exactly pages 8-15 from the source,
with exact preservation of MediaBox, CropBox, and Rotate attributes.
"""

import argparse
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Validate PyPDF2 page extraction task")
    parser.add_argument("--output", required=True, help="Path to output PDF file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", required=False, help="Path to groundtruth PDF file")
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    result = {"Process": False, "Result": False, "comments": ""}
    
    try:
        # Check if output file exists
        if not output_path.exists():
            result["comments"] = "Output file does not exist"
            write_result(result_path, result)
            return
        
        # Try to import PyPDF2
        try:
            from PyPDF2 import PdfReader
        except ImportError:
            result["comments"] = "PyPDF2 library not available for validation"
            write_result(result_path, result)
            return
        
        # Try to open and parse the output PDF
        try:
            output_pdf = PdfReader(str(output_path))
        except Exception as e:
            result["comments"] = f"Failed to open output PDF: {str(e)}"
            write_result(result_path, result)
            return
        
        result["Process"] = True
        
        # Check page count
        output_page_count = len(output_pdf.pages)
        if output_page_count != 8:
            result["comments"] = f"Expected exactly 8 pages, got {output_page_count}"
            write_result(result_path, result)
            return
        
        # If groundtruth is provided, compare against it
        if args.groundtruth:
            groundtruth_path = Path(args.groundtruth)
            if not groundtruth_path.exists():
                result["comments"] = "Groundtruth file does not exist"
                write_result(result_path, result)
                return
            
            try:
                groundtruth_pdf = PdfReader(str(groundtruth_path))
            except Exception as e:
                result["comments"] = f"Failed to open groundtruth PDF: {str(e)}"
                write_result(result_path, result)
                return
            
            # Check groundtruth page count
            gt_page_count = len(groundtruth_pdf.pages)
            if gt_page_count != 8:
                result["comments"] = f"Groundtruth has unexpected page count: {gt_page_count}"
                write_result(result_path, result)
                return
            
            # Compare each page's geometry attributes
            tolerance = 0.01
            errors = []
            
            for i in range(8):
                output_page = output_pdf.pages[i]
                gt_page = groundtruth_pdf.pages[i]
                
                # Compare MediaBox
                output_mediabox = output_page.mediabox
                gt_mediabox = gt_page.mediabox
                
                # Extract coordinates from MediaBox
                output_mb = [float(output_mediabox.left), float(output_mediabox.bottom),
                            float(output_mediabox.right), float(output_mediabox.top)]
                gt_mb = [float(gt_mediabox.left), float(gt_mediabox.bottom),
                        float(gt_mediabox.right), float(gt_mediabox.top)]
                
                for j, (out_val, gt_val) in enumerate(zip(output_mb, gt_mb)):
                    if abs(out_val - gt_val) > tolerance:
                        errors.append(f"Page {i+1}: MediaBox[{j}] mismatch: {out_val} vs {gt_val}")
                
                # Compare CropBox if present in groundtruth
                gt_page_obj = gt_page.get_object()
                if '/CropBox' in gt_page_obj:
                    output_page_obj = output_page.get_object()
                    if '/CropBox' not in output_page_obj:
                        errors.append(f"Page {i+1}: CropBox missing in output but present in groundtruth")
                    else:
                        output_cropbox = output_page.cropbox
                        gt_cropbox = gt_page.cropbox
                        
                        output_cb = [float(output_cropbox.left), float(output_cropbox.bottom),
                                    float(output_cropbox.right), float(output_cropbox.top)]
                        gt_cb = [float(gt_cropbox.left), float(gt_cropbox.bottom),
                                float(gt_cropbox.right), float(gt_cropbox.top)]
                        
                        for j, (out_val, gt_val) in enumerate(zip(output_cb, gt_cb)):
                            if abs(out_val - gt_val) > tolerance:
                                errors.append(f"Page {i+1}: CropBox[{j}] mismatch: {out_val} vs {gt_val}")
                
                # Compare Rotate if present in groundtruth
                if '/Rotate' in gt_page_obj:
                    output_page_obj = output_page.get_object()
                    if '/Rotate' not in output_page_obj:
                        errors.append(f"Page {i+1}: Rotate missing in output but present in groundtruth")
                    else:
                        output_rotate = output_page_obj['/Rotate']
                        gt_rotate = gt_page_obj['/Rotate']
                        if output_rotate != gt_rotate:
                            errors.append(f"Page {i+1}: Rotate mismatch: {output_rotate} vs {gt_rotate}")
                else:
                    # Verify Rotate is not present in output when not in groundtruth
                    output_page_obj = output_page.get_object()
                    if '/Rotate' in output_page_obj:
                        errors.append(f"Page {i+1}: Rotate present in output but not in groundtruth")
            
            if errors:
                result["comments"] = "; ".join(errors[:5])  # Limit to first 5 errors
                write_result(result_path, result)
                return
            
            # All checks passed
            result["Result"] = True
            result["comments"] = "All page geometry attributes match groundtruth"
        else:
            # No groundtruth provided, just verify basic structure
            # Check that pages have MediaBox defined
            for i in range(8):
                page = output_pdf.pages[i]
                try:
                    mediabox = page.mediabox
                    # Verify MediaBox has valid coordinates
                    _ = float(mediabox.left)
                    _ = float(mediabox.bottom)
                    _ = float(mediabox.right)
                    _ = float(mediabox.top)
                except Exception as e:
                    result["comments"] = f"Page {i+1}: Invalid MediaBox: {str(e)}"
                    write_result(result_path, result)
                    return
            
            result["Result"] = True
            result["comments"] = "Output PDF has 8 pages with valid MediaBox attributes"
        
    except Exception as e:
        result["comments"] = f"Unexpected error: {str(e)}"
    
    write_result(result_path, result)


def write_result(result_path: Path, result: dict):
    """Write result JSON to file."""
    with open(result_path, "a") as f:
        f.write(json.dumps(result) + "\n")


if __name__ == "__main__":
    main()
    sys.exit(0)
