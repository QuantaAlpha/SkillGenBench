#!/usr/bin/env python3
"""
CLI validation script for MoviePy_gen01: Video resizing with letterboxing
"""

import argparse
import json
import sys
import os
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate video resizing output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    args = parser.parse_args()

    result = {"Process": False, "Result": False, "comments": ""}
    
    try:
        # Import video processing libraries
        try:
            import cv2
            import numpy as np
        except ImportError as e:
            result["comments"] = f"Missing required library: {e}"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)

        output_path = Path(args.output)
        
        # Check if output file exists
        if not output_path.exists():
            result["comments"] = "Output file does not exist"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check if file is not empty
        if output_path.stat().st_size == 0:
            result["comments"] = "Output file is empty"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        result["Process"] = True
        
        # Open video file
        cap = cv2.VideoCapture(str(output_path))
        if not cap.isOpened():
            result["comments"] = "Cannot open output video file"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Get video properties
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        # Check exact dimensions (640x480)
        if width != 640 or height != 480:
            result["comments"] = f"Video dimensions are {width}x{height}, expected exactly 640x480"
            cap.release()
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check if video has frames
        if frame_count <= 0:
            result["comments"] = "Video has no frames"
            cap.release()
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check codec (H.264)
        fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
        codec = "".join([chr((fourcc >> 8 * i) & 0xFF) for i in range(4)])
        # H.264 can be represented as 'avc1', 'h264', 'H264', or similar
        codec_lower = codec.lower().strip('\x00')
        is_h264 = 'avc' in codec_lower or 'h264' in codec_lower or 'x264' in codec_lower
        
        if not is_h264:
            result["comments"] = f"Video codec is '{codec}', expected H.264/AVC"
            cap.release()
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Sample frames to check letterboxing
        # For 16:9 content in 4:3 frame (640x480):
        # Content should be 640x360 (maintaining 16:9)
        # Top padding: 60px, Bottom padding: 60px
        
        frames_to_check = min(5, frame_count)
        sample_indices = [int(i * frame_count / frames_to_check) for i in range(frames_to_check)]
        
        letterbox_detected = False
        proper_content_height = False
        no_horizontal_padding = False
        
        for idx in sample_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ret, frame = cap.read()
            if not ret:
                continue
            
            # Check for black bars at top and bottom
            # Top 60 pixels should be mostly black
            top_region = frame[:60, :, :]
            top_mean = np.mean(top_region)
            
            # Bottom 60 pixels should be mostly black
            bottom_region = frame[-60:, :, :]
            bottom_mean = np.mean(bottom_region)
            
            # Middle content region (60 to 420) should have actual content (not black)
            content_region = frame[60:420, :, :]
            content_mean = np.mean(content_region)
            
            # Left and right edges should have content (no vertical black bars)
            left_edge = frame[:, :10, :]
            right_edge = frame[:, -10:, :]
            left_mean = np.mean(left_edge)
            right_mean = np.mean(right_edge)
            
            # Threshold for "black" - using 10 as per spec
            letterbox_threshold = 10
            
            # Check if top and bottom are black (letterboxing)
            if top_mean < letterbox_threshold and bottom_mean < letterbox_threshold:
                letterbox_detected = True
            
            # Check if content region has actual content
            if content_mean > letterbox_threshold * 2:
                proper_content_height = True
            
            # Check no horizontal padding (left/right should have content in middle region)
            # Sample from content region only
            left_content = frame[60:420, :10, :]
            right_content = frame[60:420, -10:, :]
            left_content_mean = np.mean(left_content)
            right_content_mean = np.mean(right_content)
            
            # At least one side should have content (not pure black)
            if left_content_mean > letterbox_threshold or right_content_mean > letterbox_threshold:
                no_horizontal_padding = True
        
        cap.release()
        
        # Validate letterboxing requirements
        if not letterbox_detected:
            result["comments"] = "Letterboxing not detected: top and bottom regions should be black (padding)"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        if not proper_content_height:
            result["comments"] = "Content region (middle 360 pixels) appears to be black or missing"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        if not no_horizontal_padding:
            result["comments"] = "Horizontal padding detected: content should span full 640px width"
            with open(args.result, "a") as f:
                f.write(json.dumps(result) + "\n")
            sys.exit(0)
        
        # Check temporal consistency (frame-to-frame differences)
        cap = cv2.VideoCapture(str(output_path))
        prev_frame = None
        frame_diffs = []
        
        for i in range(min(10, frame_count)):
            ret, frame = cap.read()
            if not ret:
                break
            
            if prev_frame is not None:
                diff = np.mean(np.abs(frame.astype(float) - prev_frame.astype(float)))
                frame_diffs.append(diff)
            
            prev_frame = frame
        
        cap.release()
        
        # Temporal consistency check: differences should be reasonable
        if frame_diffs:
            max_diff = max(frame_diffs)
            # Very high differences might indicate corruption
            if max_diff > 200:
                result["comments"] = f"Temporal inconsistency detected: max frame difference {max_diff:.2f} is too high"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
        
        # Check colorfulness (basic heuristic)
        cap = cv2.VideoCapture(str(output_path))
        ret, frame = cap.read()
        cap.release()
        
        if ret:
            # Simple colorfulness check: standard deviation of pixel values
            std_dev = np.std(frame)
            if std_dev < 5:
                result["comments"] = "Video appears to be too uniform (possible corruption or blank frames)"
                with open(args.result, "a") as f:
                    f.write(json.dumps(result) + "\n")
                sys.exit(0)
        
        # All checks passed
        result["Result"] = True
        result["comments"] = "Video successfully resized to 640x480 with proper letterboxing and H.264 encoding"
        
    except Exception as e:
        result["comments"] = f"Validation error: {str(e)}"
    
    with open(args.result, "a") as f:
        f.write(json.dumps(result) + "\n")
    
    sys.exit(0)

if __name__ == "__main__":
    main()
