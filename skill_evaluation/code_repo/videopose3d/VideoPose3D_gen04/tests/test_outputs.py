#!/usr/bin/env python3
"""
CLI validation script for VideoPose3D_gen04 task.
Validates causal 3D pose estimation output with strict frame-by-frame correspondence.
"""

import argparse
import json
import sys
from pathlib import Path


def validate_output(output_path: Path) -> tuple[bool, bool, str]:
    """
    Validate the causal 3D pose estimation output.
    
    Returns:
        tuple: (process_success, result_success, comments)
    """
    # Check if output file exists
    if not output_path.exists():
        return False, False, "Output file does not exist"
    
    # Try to parse JSON
    try:
        with open(output_path, 'r') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return True, False, f"Invalid JSON: {str(e)}"
    except Exception as e:
        return False, False, f"Error reading file: {str(e)}"
    
    # Validate that data is a list/array
    if not isinstance(data, list):
        return True, False, "Output must be a JSON array of frame objects"
    
    # Check exact frame count (CRITICAL: validates causal mode preserved all frames)
    expected_frame_count = 110
    if len(data) != expected_frame_count:
        return True, False, f"Expected exactly {expected_frame_count} frames, got {len(data)}. Causal mode must preserve frame-by-frame correspondence without dropping frames due to temporal padding."
    
    # Validate each frame
    frame_indices_seen = set()
    joints_per_frame = 17
    coordinates_per_joint = 3
    min_coord = -10000
    max_coord = 10000
    min_abs_coord = 100
    
    has_meaningful_3d = False  # Track if we have actual 3D coordinates
    
    for i, frame in enumerate(data):
        if not isinstance(frame, dict):
            return True, False, f"Frame {i} must be a dictionary/object"
        
        # Check for frame index field
        frame_idx_key = None
        for key in ['frame_index', 'frame', 'frame_id', 'index']:
            if key in frame:
                frame_idx_key = key
                break
        
        if frame_idx_key is None:
            return True, False, f"Frame {i} missing frame index field (expected 'frame_index', 'frame', 'frame_id', or 'index')"
        
        frame_idx = frame[frame_idx_key]
        if not isinstance(frame_idx, int):
            return True, False, f"Frame {i} index must be an integer, got {type(frame_idx).__name__}"
        
        frame_indices_seen.add(frame_idx)
        
        # Check for joints array
        joints_key = None
        for key in ['joints', 'keypoints', 'pose', 'coordinates']:
            if key in frame:
                joints_key = key
                break
        
        if joints_key is None:
            return True, False, f"Frame {i} missing joints array (expected 'joints', 'keypoints', 'pose', or 'coordinates')"
        
        joints = frame[joints_key]
        if not isinstance(joints, list):
            return True, False, f"Frame {i} joints must be an array"
        
        # Check exact number of joints
        if len(joints) != joints_per_frame:
            return True, False, f"Frame {i} must have exactly {joints_per_frame} joints (Human3.6M format), got {len(joints)}"
        
        # Validate each joint
        for j, joint in enumerate(joints):
            if not isinstance(joint, list):
                return True, False, f"Frame {i}, joint {j} must be an array of coordinates"
            
            if len(joint) != coordinates_per_joint:
                return True, False, f"Frame {i}, joint {j} must have exactly {coordinates_per_joint} coordinates (xyz), got {len(joint)}"
            
            # Validate coordinate values
            for k, coord in enumerate(joint):
                if not isinstance(coord, (int, float)):
                    return True, False, f"Frame {i}, joint {j}, coordinate {k} must be numeric"
                
                if coord < min_coord or coord > max_coord:
                    return True, False, f"Frame {i}, joint {j}, coordinate {k} value {coord} out of valid range [{min_coord}, {max_coord}]"
                
                # Check for meaningful 3D values (millimeter scale)
                if abs(coord) >= min_abs_coord:
                    has_meaningful_3d = True
    
    # Verify sequential frame indices from 0 to 109
    expected_indices = set(range(0, 110))
    if frame_indices_seen != expected_indices:
        missing = expected_indices - frame_indices_seen
        extra = frame_indices_seen - expected_indices
        msg = "Frame indices must be sequential from 0 to 109 without gaps."
        if missing:
            msg += f" Missing: {sorted(missing)[:10]}"
        if extra:
            msg += f" Extra: {sorted(extra)[:10]}"
        return True, False, msg
    
    # CRITICAL SKILL GAP CHECK: Verify meaningful 3D coordinates
    # This ensures the output contains actual 3D lifted poses in millimeter scale,
    # not just passthrough 2D data or zeros. Causal mode should still produce
    # valid 3D coordinates for each frame independently.
    if not has_meaningful_3d:
        return True, False, f"No coordinates with absolute value >= {min_abs_coord}mm found. Output must contain valid 3D poses in millimeter scale, not passthrough 2D data or zeros. This indicates the model was not properly configured for 3D lifting."
    
    return True, True, "All validations passed: 110 frames with sequential indices 0-109, 17 joints per frame with xyz coordinates in millimeter scale, confirming causal mode preserved frame-by-frame correspondence"


def main():
    parser = argparse.ArgumentParser(description="Validate VideoPose3D causal output")
    parser.add_argument("--output", required=True, help="Path to output JSON file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to ground truth file (not used)")
    parser.add_argument("--groundtruth-dir", help="Path to ground truth directory (not used)")
    parser.add_argument("--input-dir", help="Path to input directory (not used)")
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    # Run validation
    process_success, result_success, comments = validate_output(output_path)
    
    # Write result
    result_data = {
        "Process": process_success,
        "Result": result_success,
        "comments": comments
    }
    
    with open(result_path, 'a') as f:
        f.write(json.dumps(result_data) + '\n')
    
    sys.exit(0)


if __name__ == "__main__":
    main()
