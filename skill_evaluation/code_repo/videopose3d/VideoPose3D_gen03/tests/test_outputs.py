#!/usr/bin/env python3
"""
CLI validation script for VideoPose3D_gen03 task.
Validates 3D pose sequence output from VideoPose3D library.
"""

import argparse
import json
import sys
from typing import Any, Dict, List, Tuple


def parse_args():
    parser = argparse.ArgumentParser(
        description="Validate VideoPose3D 3D pose output"
    )
    parser.add_argument("--output", required=True, help="Path to output JSON file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    return parser.parse_args()


def write_result(result_path: str, process: bool, result: bool, comments: str):
    """Write validation result as JSON line."""
    with open(result_path, "a") as f:
        json.dump({"Process": process, "Result": result, "comments": comments}, f)
        f.write("\n")


def validate_json_parse(output_path: str) -> Tuple[bool, Any, str]:
    """Validate that output is valid JSON and return parsed data."""
    try:
        with open(output_path, "r") as f:
            data = json.load(f)
        return True, data, ""
    except FileNotFoundError:
        return False, None, f"Output file not found: {output_path}"
    except json.JSONDecodeError as e:
        return False, None, f"Invalid JSON: {e}"
    except Exception as e:
        return False, None, f"Error reading output: {e}"


def validate_structure(data: Any) -> Tuple[bool, str]:
    """Validate top-level structure is an array."""
    if not isinstance(data, list):
        return False, f"Output must be an array, got {type(data).__name__}"
    return True, ""


def validate_frame_count(data: List[Any]) -> Tuple[bool, str]:
    """Validate exactly 100 frames."""
    if len(data) != 100:
        return False, f"Expected exactly 100 frames, got {len(data)}"
    return True, ""


def validate_frame_objects(data: List[Any]) -> Tuple[bool, str]:
    """Validate each frame object structure and sequential indices."""
    for i, frame_obj in enumerate(data):
        # Check it's an object/dict
        if not isinstance(frame_obj, dict):
            return False, f"Frame {i} must be an object, got {type(frame_obj).__name__}"
        
        # Check exactly two keys
        if set(frame_obj.keys()) != {"frame", "joints"}:
            return False, f"Frame {i} must have exactly 'frame' and 'joints' keys, got {list(frame_obj.keys())}"
        
        # Check frame index
        frame_idx = frame_obj.get("frame")
        if not isinstance(frame_idx, int):
            return False, f"Frame {i}: 'frame' must be an integer, got {type(frame_idx).__name__}"
        if frame_idx != i:
            return False, f"Frame {i}: expected frame index {i}, got {frame_idx}"
        
        # Check joints is an array
        joints = frame_obj.get("joints")
        if not isinstance(joints, list):
            return False, f"Frame {i}: 'joints' must be an array, got {type(joints).__name__}"
        
        # Check exactly 17 joints
        if len(joints) != 17:
            return False, f"Frame {i}: expected exactly 17 joints, got {len(joints)}"
        
        # Check each joint is a 3-element numeric array
        for j, joint in enumerate(joints):
            if not isinstance(joint, list):
                return False, f"Frame {i}, joint {j}: must be an array, got {type(joint).__name__}"
            if len(joint) != 3:
                return False, f"Frame {i}, joint {j}: must have exactly 3 coordinates, got {len(joint)}"
            for k, coord in enumerate(joint):
                if not isinstance(coord, (int, float)):
                    return False, f"Frame {i}, joint {j}, coord {k}: must be numeric, got {type(coord).__name__}"
    
    return True, ""


def validate_coordinate_magnitudes(data: List[Any]) -> Tuple[bool, str]:
    """Validate coordinate magnitudes are consistent with millimeter-scale output."""
    min_mag = 10
    max_mag = 2000
    
    for i, frame_obj in enumerate(data):
        joints = frame_obj["joints"]
        for j, joint in enumerate(joints):
            for k, coord in enumerate(joint):
                abs_coord = abs(coord)
                # Allow some joints to be at origin (hip is at 0,0,0)
                if j == 0:  # Hip joint can be at origin
                    continue
                # Other joints should have reasonable magnitudes
                if abs_coord > max_mag:
                    return False, f"Frame {i}, joint {j}, coord {k}: magnitude {abs_coord} exceeds max {max_mag}mm"
    
    return True, ""


def validate_anatomical_plausibility(data: List[Any]) -> Tuple[bool, str]:
    """
    Validate anatomical plausibility and Human3.6M joint ordering.
    Joint order: hip(0), right_hip(1), right_knee(2), right_ankle(3),
                 left_hip(4), left_knee(5), left_ankle(6), spine(7),
                 thorax(8), neck/nose(9), head(10), left_shoulder(11),
                 left_elbow(12), left_wrist(13), right_shoulder(14),
                 right_elbow(15), right_wrist(16)
    
    Key checks for skill gap:
    - Right hip (index 1) should have positive x relative to hip (index 0)
    - Left hip (index 4) should have negative x relative to hip (index 0)
    - Head (index 10) should have significantly positive z (upward)
    """
    violations = []
    
    for i, frame_obj in enumerate(data):
        joints = frame_obj["joints"]
        
        # Hip is at index 0 (reference point, typically at origin)
        hip = joints[0]
        right_hip = joints[1]
        left_hip = joints[4]
        head = joints[10]
        
        # Check right hip x > hip x (right side is positive x)
        right_hip_x_rel = right_hip[0] - hip[0]
        if right_hip_x_rel <= 0:
            violations.append(f"Frame {i}: right hip x ({right_hip[0]}) should be > hip x ({hip[0]}), got relative x={right_hip_x_rel}")
        
        # Check left hip x < hip x (left side is negative x)
        left_hip_x_rel = left_hip[0] - hip[0]
        if left_hip_x_rel >= 0:
            violations.append(f"Frame {i}: left hip x ({left_hip[0]}) should be < hip x ({hip[0]}), got relative x={left_hip_x_rel}")
        
        # Check head z is significantly positive (upward, at least 200mm above hip)
        head_z_rel = head[2] - hip[2]
        if head_z_rel < 200:
            violations.append(f"Frame {i}: head z ({head[2]}) should be at least 200mm above hip z ({hip[2]}), got relative z={head_z_rel}")
    
    # Allow some frames to violate (e.g., unusual poses), but not all
    violation_rate = len(violations) / len(data)
    if violation_rate > 0.5:
        return False, f"Anatomical plausibility failed in {len(violations)}/{len(data)} frames. Examples: {'; '.join(violations[:3])}"
    
    return True, ""


def validate_joint_distances(data: List[Any]) -> Tuple[bool, str]:
    """Validate typical joint distances are in reasonable range."""
    min_dist = 50
    max_dist = 800
    
    # Sample a few frames to check joint distances
    sample_frames = [0, len(data) // 2, len(data) - 1]
    
    for frame_idx in sample_frames:
        frame_obj = data[frame_idx]
        joints = frame_obj["joints"]
        
        # Check distance between connected joints (e.g., hip to right_hip, right_hip to right_knee)
        # Hip (0) to right hip (1)
        dist = ((joints[1][0] - joints[0][0])**2 + 
                (joints[1][1] - joints[0][1])**2 + 
                (joints[1][2] - joints[0][2])**2)**0.5
        
        if dist < min_dist or dist > max_dist:
            return False, f"Frame {frame_idx}: hip to right_hip distance {dist:.1f}mm outside typical range [{min_dist}, {max_dist}]mm"
        
        # Right hip (1) to right knee (2)
        dist = ((joints[2][0] - joints[1][0])**2 + 
                (joints[2][1] - joints[1][1])**2 + 
                (joints[2][2] - joints[1][2])**2)**0.5
        
        if dist < min_dist or dist > max_dist:
            return False, f"Frame {frame_idx}: right_hip to right_knee distance {dist:.1f}mm outside typical range [{min_dist}, {max_dist}]mm"
    
    return True, ""


def main():
    args = parse_args()
    
    # Step 1: Parse JSON
    success, data, error = validate_json_parse(args.output)
    if not success:
        write_result(args.result, False, False, error)
        sys.exit(0)
    
    # Step 2: Validate structure
    success, error = validate_structure(data)
    if not success:
        write_result(args.result, True, False, error)
        sys.exit(0)
    
    # Step 3: Validate frame count
    success, error = validate_frame_count(data)
    if not success:
        write_result(args.result, True, False, error)
        sys.exit(0)
    
    # Step 4: Validate frame objects and schema
    success, error = validate_frame_objects(data)
    if not success:
        write_result(args.result, True, False, error)
        sys.exit(0)
    
    # Step 5: Validate coordinate magnitudes
    success, error = validate_coordinate_magnitudes(data)
    if not success:
        write_result(args.result, True, False, error)
        sys.exit(0)
    
    # Step 6: Validate anatomical plausibility (CRITICAL for skill gap)
    success, error = validate_anatomical_plausibility(data)
    if not success:
        write_result(args.result, True, False, error)
        sys.exit(0)
    
    # Step 7: Validate joint distances
    success, error = validate_joint_distances(data)
    if not success:
        write_result(args.result, True, False, error)
        sys.exit(0)
    
    # All validations passed
    write_result(args.result, True, True, "All validations passed: 100 frames with correct structure, anatomically plausible Human3.6M joint ordering, and millimeter-scale coordinates")
    sys.exit(0)


if __name__ == "__main__":
    main()
