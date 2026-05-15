#!/usr/bin/env python3
"""
CLI validation script for AnimeGANv3_gtb03 task.
Validates video transformation output against groundtruth reference.
"""

import argparse
import json
import sys
import os
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Validate AnimeGANv3 video output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to groundtruth reference file")
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    try:
        # Check if output file exists
        output_path = Path(args.output)
        if not output_path.exists():
            result["comments"] = f"Output file does not exist: {args.output}"
            write_result(args.result, result)
            return
        
        # Check if output file is not empty
        if output_path.stat().st_size == 0:
            result["comments"] = "Output file is empty"
            write_result(args.result, result)
            return
        
        # Check if groundtruth exists
        if not args.groundtruth:
            result["comments"] = "Groundtruth reference not provided"
            write_result(args.result, result)
            return
        
        groundtruth_path = Path(args.groundtruth)
        if not groundtruth_path.exists():
            result["comments"] = f"Groundtruth file does not exist: {args.groundtruth}"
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
        
        # Open output video
        output_video = cv2.VideoCapture(str(output_path))
        if not output_video.isOpened():
            result["comments"] = "Output file is not a readable video"
            write_result(args.result, result)
            return
        
        # Open groundtruth video
        gt_video = cv2.VideoCapture(str(groundtruth_path))
        if not gt_video.isOpened():
            output_video.release()
            result["comments"] = "Groundtruth file is not a readable video"
            write_result(args.result, result)
            return
        
        result["Process"] = True
        
        # Get frame counts
        output_frame_count = int(output_video.get(cv2.CAP_PROP_FRAME_COUNT))
        gt_frame_count = int(gt_video.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Check frame count tolerance
        frame_count_tolerance = 5
        frame_count_diff = abs(output_frame_count - gt_frame_count)
        
        if frame_count_diff > frame_count_tolerance:
            output_video.release()
            gt_video.release()
            result["comments"] = f"Frame count mismatch: output={output_frame_count}, groundtruth={gt_frame_count}, diff={frame_count_diff} > tolerance={frame_count_tolerance}"
            write_result(args.result, result)
            return
        
        # Sample frames for similarity comparison
        min_frames = min(output_frame_count, gt_frame_count)
        sample_count = min(30, min_frames)  # Sample up to 30 frames
        
        if min_frames == 0:
            output_video.release()
            gt_video.release()
            result["comments"] = "No frames to compare"
            write_result(args.result, result)
            return
        
        # Generate frame indices to sample
        if sample_count == min_frames:
            sample_indices = list(range(min_frames))
        else:
            sample_indices = [int(i * (min_frames - 1) / (sample_count - 1)) for i in range(sample_count)]
        
        similarities = []
        temporal_diffs = []
        prev_output_frame = None
        
        for idx in sample_indices:
            # Read output frame
            output_video.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ret_out, output_frame = output_video.read()
            
            # Read groundtruth frame
            gt_video.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ret_gt, gt_frame = gt_video.read()
            
            if not ret_out or not ret_gt:
                continue
            
            # Resize frames to same size if needed
            if output_frame.shape != gt_frame.shape:
                output_frame = cv2.resize(output_frame, (gt_frame.shape[1], gt_frame.shape[0]))
            
            # Calculate frame similarity using SSIM-like metric
            # Convert to grayscale for simpler comparison
            output_gray = cv2.cvtColor(output_frame, cv2.COLOR_BGR2GRAY)
            gt_gray = cv2.cvtColor(gt_frame, cv2.COLOR_BGR2GRAY)
            
            # Normalize
            output_gray = output_gray.astype(np.float32) / 255.0
            gt_gray = gt_gray.astype(np.float32) / 255.0
            
            # Calculate MSE and convert to similarity
            mse = np.mean((output_gray - gt_gray) ** 2)
            similarity = 1.0 / (1.0 + mse)
            similarities.append(similarity)
            
            # Calculate temporal consistency (frame-to-frame difference)
            if prev_output_frame is not None:
                prev_gray = cv2.cvtColor(prev_output_frame, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
                curr_gray = output_gray
                temporal_diff = np.mean(np.abs(curr_gray - prev_gray))
                temporal_diffs.append(temporal_diff)
            
            prev_output_frame = output_frame.copy()
        
        output_video.release()
        gt_video.release()
        
        if not similarities:
            result["comments"] = "Could not compute frame similarities"
            write_result(args.result, result)
            return
        
        # Calculate average similarity
        avg_similarity = np.mean(similarities)
        frame_similarity_min = 0.75
        
        if avg_similarity < frame_similarity_min:
            result["comments"] = f"Frame similarity too low: {avg_similarity:.4f} < {frame_similarity_min}"
            write_result(args.result, result)
            return
        
        # Check temporal consistency
        if temporal_diffs:
            avg_temporal_diff = np.mean(temporal_diffs)
            temporal_consistency_max = 0.15
            
            if avg_temporal_diff > temporal_consistency_max:
                result["comments"] = f"Temporal consistency too high: {avg_temporal_diff:.4f} > {temporal_consistency_max}"
                write_result(args.result, result)
                return
        
        # All checks passed
        result["Result"] = True
        result["comments"] = f"Video validation passed: frame_similarity={avg_similarity:.4f}, temporal_consistency={np.mean(temporal_diffs) if temporal_diffs else 0:.4f}, frames={output_frame_count}"
        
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
