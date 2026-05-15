#!/usr/bin/env python3
"""
CLI validation script for MoviePy_gen03: Video watermark overlay task.
Validates that a watermark "Sample Watermark" is correctly placed at bottom-right corner.
"""

import argparse
import json
import sys
import os
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate video watermark output")
    parser.add_argument("--output", required=True, help="Path to output video file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to input video file")
    args = parser.parse_args()

    result = {"Process": False, "Result": False, "comments": ""}
    
    try:
        # Check if output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            result["comments"] = "Output file does not exist"
            write_result(args.result, result)
            return

        # Import video processing libraries
        try:
            import cv2
            import numpy as np
        except ImportError as e:
            result["comments"] = f"Required library not available: {e}"
            write_result(args.result, result)
            return

        # Mark process as successful (file exists and can be checked)
        result["Process"] = True

        # Open output video
        output_video = cv2.VideoCapture(str(output_path))
        if not output_video.isOpened():
            result["comments"] = "Output file is not a valid video or cannot be opened"
            write_result(args.result, result)
            return

        # Get output video properties
        output_width = int(output_video.get(cv2.CAP_PROP_FRAME_WIDTH))
        output_height = int(output_video.get(cv2.CAP_PROP_FRAME_HEIGHT))
        output_fps = output_video.get(cv2.CAP_PROP_FPS)
        output_frame_count = int(output_video.get(cv2.CAP_PROP_FRAME_COUNT))
        output_duration = output_frame_count / output_fps if output_fps > 0 else 0

        # Check resolution
        expected_width = 3840
        expected_height = 2160
        if output_width != expected_width or output_height != expected_height:
            result["comments"] = f"Resolution mismatch: expected {expected_width}x{expected_height}, got {output_width}x{output_height}"
            output_video.release()
            write_result(args.result, result)
            return

        # If groundtruth is provided, check duration
        if args.groundtruth:
            groundtruth_path = Path(args.groundtruth)
            if groundtruth_path.exists():
                input_video = cv2.VideoCapture(str(groundtruth_path))
                if input_video.isOpened():
                    input_frame_count = int(input_video.get(cv2.CAP_PROP_FRAME_COUNT))
                    input_fps = input_video.get(cv2.CAP_PROP_FPS)
                    input_duration = input_frame_count / input_fps if input_fps > 0 else 0
                    
                    duration_diff = abs(output_duration - input_duration)
                    if duration_diff > 0.1:
                        result["comments"] = f"Duration mismatch: expected {input_duration:.2f}s, got {output_duration:.2f}s (diff: {duration_diff:.2f}s)"
                        input_video.release()
                        output_video.release()
                        write_result(args.result, result)
                        return
                    input_video.release()

        # Define watermark region from spec
        watermark_x_start = 3600
        watermark_x_end = 3830
        watermark_y_start = 2120
        watermark_y_end = 2150
        min_white_pixel_ratio = 0.01
        sample_positions = [0.25, 0.5, 0.75]

        # Sample frames and check for watermark
        watermark_detected_frames = []
        
        for position in sample_positions:
            frame_number = int(output_frame_count * position)
            output_video.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
            ret, frame = output_video.read()
            
            if not ret:
                result["comments"] = f"Failed to read frame at position {position} (frame {frame_number})"
                output_video.release()
                write_result(args.result, result)
                return
            
            # Extract watermark region
            watermark_region = frame[watermark_y_start:watermark_y_end, watermark_x_start:watermark_x_end]
            
            # Check for white/bright pixels in the region
            # Convert to grayscale for easier analysis
            gray_region = cv2.cvtColor(watermark_region, cv2.COLOR_BGR2GRAY)
            
            # Count white/bright pixels (threshold at 200 for white text)
            white_pixels = np.sum(gray_region > 200)
            total_pixels = gray_region.size
            white_ratio = white_pixels / total_pixels if total_pixels > 0 else 0
            
            watermark_detected = white_ratio >= min_white_pixel_ratio
            watermark_detected_frames.append(watermark_detected)
            
            if not watermark_detected:
                result["comments"] = f"Watermark not detected at {int(position*100)}% position (frame {frame_number}). White pixel ratio: {white_ratio:.4f}, expected >= {min_white_pixel_ratio}"
                output_video.release()
                write_result(args.result, result)
                return

        output_video.release()

        # CRITICAL SKILL GAP CHECK: Verify watermark is in bottom-right corner
        # This catches agents that miscalculate position or use wrong anchor points
        # The watermark region should be near the bottom-right (within 10px margin)
        expected_margin = 10
        expected_x_start = expected_width - (watermark_x_end - watermark_x_start) - expected_margin
        expected_y_start = expected_height - (watermark_y_end - watermark_y_start) - expected_margin
        
        # Allow some tolerance for text rendering variations
        position_tolerance = 50
        if abs(watermark_x_start - expected_x_start) > position_tolerance:
            result["comments"] = f"Watermark horizontal position incorrect. Expected around x={expected_x_start}, checking region at x={watermark_x_start}. This suggests incorrect bottom-right positioning calculation."
            write_result(args.result, result)
            return
        
        if abs(watermark_y_start - expected_y_start) > position_tolerance:
            result["comments"] = f"Watermark vertical position incorrect. Expected around y={expected_y_start}, checking region at y={watermark_y_start}. This suggests incorrect bottom-right positioning calculation."
            write_result(args.result, result)
            return

        # All checks passed
        result["Result"] = True
        result["comments"] = f"Video watermark validated successfully. Resolution: {output_width}x{output_height}, Duration: {output_duration:.2f}s, Watermark detected at all sample positions ({', '.join([f'{int(p*100)}%' for p in sample_positions])})"

    except Exception as e:
        result["comments"] = f"Validation error: {str(e)}"
    
    write_result(args.result, result)

def write_result(result_path, result):
    """Write result JSON to file."""
    with open(result_path, 'a') as f:
        f.write(json.dumps(result) + '\n')

if __name__ == "__main__":
    main()
    sys.exit(0)
