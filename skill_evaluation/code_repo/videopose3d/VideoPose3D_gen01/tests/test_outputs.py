#!/usr/bin/env python3
"""
CLI validation script for VideoPose3D_gen01 task.
Validates causal 3D pose estimation output with strict frame correspondence.
"""

import argparse
import json
import sys
from pathlib import Path


def validate_output(output_path: Path) -> tuple[bool, bool, str]:
    """
    Validate the causal 3D pose estimation output.
    
    Returns:
        (process_success, result_success, comments)
    """
    # Check file exists
    if not output_path.exists():
        return False, False, f"Output file not found: {output_path}"
    
    # Parse JSON
    try:
        with open(output_path, 'r') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return False, False, f"Invalid JSON: {e}"
    except Exception as e:
        return False, False, f"Error reading file: {e}"
    
    # Validate top-level structure is an array
    if not isinstance(data, list):
        return True, False, "Output must be a top-level array"
    
    # CRITICAL: Validate exact frame count (causal mode check)
    # This is the primary indicator that causal processing was used correctly
    # Default semi-causal mode would produce different frame counts due to padding
    expected_frame_count = 70
    actual_frame_count = len(data)
    if actual_frame_count != expected_frame_count:
        return True, False, (
            f"Frame count mismatch: expected exactly {expected_frame_count} frames "
            f"(1:1 correspondence with input), got {actual_frame_count}. "
            f"This indicates incorrect causal mode configuration or temporal padding artifacts."
        )
    
    # Validate each frame entry
    expected_joint_count = 17
    seen_frame_indices = set()
    
    for i, frame_entry in enumerate(data):
        # Check frame entry is a dict/object
        if not isinstance(frame_entry, dict):
            return True, False, f"Frame entry {i} must be an object/dict, got {type(frame_entry).__name__}"
        
        # Check for frame_index field
        if 'frame_index' not in frame_entry:
            return True, False, f"Frame entry {i} missing 'frame_index' field"
        
        frame_index = frame_entry['frame_index']
        
        # Validate frame_index is numeric
        if not isinstance(frame_index, (int, float)):
            return True, False, f"Frame entry {i}: frame_index must be numeric, got {type(frame_index).__name__}"
        
        # Convert to int for validation
        frame_index = int(frame_index)
        
        # Check frame_index range (0-69)
        if frame_index < 0 or frame_index > 69:
            return True, False, f"Frame entry {i}: frame_index {frame_index} out of range [0, 69]"
        
        # Track frame indices for sequential validation
        seen_frame_indices.add(frame_index)
        
        # Find the 3D joint coordinates field
        # Common field names: joints_3d, poses_3d, keypoints_3d, joints, coordinates, etc.
        joints_field = None
        for possible_field in ['joints_3d', 'poses_3d', 'keypoints_3d', 'joints', 
                               'coordinates', 'pose', 'keypoints', '3d_joints']:
            if possible_field in frame_entry:
                joints_field = possible_field
                break
        
        if joints_field is None:
            return True, False, f"Frame entry {i} (frame_index={frame_index}): missing 3D joint coordinates field"
        
        joints_3d = frame_entry[joints_field]
        
        # Validate joints_3d is a list/array
        if not isinstance(joints_3d, list):
            return True, False, (
                f"Frame entry {i} (frame_index={frame_index}): "
                f"3D joints must be an array, got {type(joints_3d).__name__}"
            )
        
        # Validate exactly 17 joints (Human3.6M skeleton)
        if len(joints_3d) != expected_joint_count:
            return True, False, (
                f"Frame entry {i} (frame_index={frame_index}): "
                f"expected {expected_joint_count} joints, got {len(joints_3d)}"
            )
        
        # Validate each joint has 3D coordinates
        for joint_idx, joint in enumerate(joints_3d):
            if not isinstance(joint, list):
                return True, False, (
                    f"Frame entry {i} (frame_index={frame_index}), joint {joint_idx}: "
                    f"joint coordinates must be an array, got {type(joint).__name__}"
                )
            
            if len(joint) != 3:
                return True, False, (
                    f"Frame entry {i} (frame_index={frame_index}), joint {joint_idx}: "
                    f"expected 3D coordinates (x,y,z), got {len(joint)} dimensions"
                )
            
            # Validate coordinates are numeric
            for coord_idx, coord in enumerate(joint):
                if not isinstance(coord, (int, float)):
                    return True, False, (
                        f"Frame entry {i} (frame_index={frame_index}), joint {joint_idx}, "
                        f"coordinate {coord_idx}: must be numeric, got {type(coord).__name__}"
                    )
    
    # CRITICAL: Validate sequential frame indices (0-69)
    # This ensures proper causal ordering without gaps or duplicates
    expected_indices = set(range(70))
    if seen_frame_indices != expected_indices:
        missing = expected_indices - seen_frame_indices
        extra = seen_frame_indices - expected_indices
        msg_parts = []
        if missing:
            msg_parts.append(f"missing indices: {sorted(missing)}")
        if extra:
            msg_parts.append(f"unexpected indices: {sorted(extra)}")
        return True, False, (
            f"Frame indices not sequential [0-69]: {', '.join(msg_parts)}. "
            f"This indicates frame dropping or duplication from incorrect causal processing."
        )
    
    # All validations passed
    return True, True, (
        f"Valid causal 3D pose output: {expected_frame_count} frames with "
        f"{expected_joint_count} joints each, sequential indices [0-69]"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Validate VideoPose3D causal 3D pose estimation output"
    )
    parser.add_argument("--output", required=True, help="Path to output JSON file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to ground truth file (not used)")
    parser.add_argument("--groundtruth-dir", help="Path to ground truth directory (not used)")
    parser.add_argument("--input-dir", help="Path to input directory (not used)")
    
    args = parser.parse_args()
    
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    # Validate output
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
