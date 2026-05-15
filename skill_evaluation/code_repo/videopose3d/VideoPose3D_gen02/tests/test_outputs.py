#!/usr/bin/env python3
"""
CLI validation script for VideoPose3D_gen02 task.
Validates causal mode 3D pose estimation output.
"""

import argparse
import json
import sys


def main():
    parser = argparse.ArgumentParser(description="Validate VideoPose3D causal mode output")
    parser.add_argument("--output", required=True, help="Path to output JSON file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    args = parser.parse_args()

    result = {"Process": False, "Result": False, "comments": ""}
    
    try:
        # Check if output file exists
        try:
            with open(args.output, 'r') as f:
                content = f.read()
        except FileNotFoundError:
            result["comments"] = f"Output file not found: {args.output}"
            write_result(args.result, result)
            return
        except Exception as e:
            result["comments"] = f"Error reading output file: {str(e)}"
            write_result(args.result, result)
            return

        # Parse JSON
        try:
            data = json.loads(content)
        except json.JSONDecodeError as e:
            result["comments"] = f"Invalid JSON: {str(e)}"
            write_result(args.result, result)
            return

        result["Process"] = True

        # Validate top-level structure is an array
        if not isinstance(data, list):
            result["comments"] = "Output must be a JSON array at the top level"
            write_result(args.result, result)
            return

        # CRITICAL: Validate exact frame count (130) - this confirms causal mode
        # Non-causal mode would produce different frame counts due to temporal receptive field
        if len(data) != 130:
            result["comments"] = f"Expected exactly 130 frames (causal mode requirement), got {len(data)}. Non-causal mode produces different frame counts due to temporal padding."
            write_result(args.result, result)
            return

        # Validate each frame entry
        frame_indices_seen = set()
        
        for i, frame_entry in enumerate(data):
            if not isinstance(frame_entry, dict):
                result["comments"] = f"Frame entry at index {i} must be a dictionary"
                write_result(args.result, result)
                return

            # Check for frame index field (common field names)
            frame_idx = None
            frame_idx_key = None
            for key in ["frame_index", "frame_idx", "frame", "index"]:
                if key in frame_entry:
                    frame_idx = frame_entry[key]
                    frame_idx_key = key
                    break
            
            if frame_idx is None:
                result["comments"] = f"Frame entry at index {i} missing frame index field (expected one of: frame_index, frame_idx, frame, index)"
                write_result(args.result, result)
                return

            # Validate frame index is numeric
            if not isinstance(frame_idx, (int, float)):
                result["comments"] = f"Frame index at position {i} must be numeric, got {type(frame_idx).__name__}"
                write_result(args.result, result)
                return

            frame_idx = int(frame_idx)
            frame_indices_seen.add(frame_idx)

            # Find joint coordinates field (common field names)
            joints_data = None
            joints_key = None
            for key in ["joints", "keypoints", "pose", "coordinates", "joints_3d", "pose_3d"]:
                if key in frame_entry:
                    joints_data = frame_entry[key]
                    joints_key = key
                    break
            
            if joints_data is None:
                result["comments"] = f"Frame entry at index {i} missing joint coordinates field (expected one of: joints, keypoints, pose, coordinates, joints_3d, pose_3d)"
                write_result(args.result, result)
                return

            # Validate joints structure
            if not isinstance(joints_data, list):
                result["comments"] = f"Joint coordinates at frame {i} must be a list"
                write_result(args.result, result)
                return

            # CRITICAL: Validate exactly 17 joints (Human3.6M skeleton format)
            if len(joints_data) != 17:
                result["comments"] = f"Expected exactly 17 joints per frame (Human3.6M format), got {len(joints_data)} at frame {i}"
                write_result(args.result, result)
                return

            # Validate each joint has 3D coordinates
            for joint_idx, joint in enumerate(joints_data):
                if not isinstance(joint, list):
                    result["comments"] = f"Joint {joint_idx} at frame {i} must be a list of coordinates"
                    write_result(args.result, result)
                    return

                if len(joint) != 3:
                    result["comments"] = f"Joint {joint_idx} at frame {i} must have exactly 3 coordinates (x, y, z), got {len(joint)}"
                    write_result(args.result, result)
                    return

                # Validate coordinates are numeric and within reasonable millimeter range
                for coord_idx, coord in enumerate(joint):
                    if not isinstance(coord, (int, float)):
                        result["comments"] = f"Coordinate {coord_idx} of joint {joint_idx} at frame {i} must be numeric"
                        write_result(args.result, result)
                        return

                    # Check coordinate range (millimeter scale)
                    if coord < -10000 or coord > 10000:
                        result["comments"] = f"Coordinate {coord_idx} of joint {joint_idx} at frame {i} out of range [-10000, 10000] mm: {coord}"
                        write_result(args.result, result)
                        return

        # CRITICAL: Validate frame indices are sequential from 0 to 129
        expected_indices = set(range(0, 130))
        if frame_indices_seen != expected_indices:
            missing = expected_indices - frame_indices_seen
            extra = frame_indices_seen - expected_indices
            msg_parts = []
            if missing:
                msg_parts.append(f"missing indices: {sorted(missing)[:10]}")
            if extra:
                msg_parts.append(f"unexpected indices: {sorted(extra)[:10]}")
            result["comments"] = f"Frame indices must be sequential from 0 to 129. {', '.join(msg_parts)}"
            write_result(args.result, result)
            return

        # All validations passed
        result["Result"] = True
        result["comments"] = "Output validated successfully: 130 frames with 17 joints each in causal mode format"

    except Exception as e:
        result["comments"] = f"Unexpected error during validation: {str(e)}"

    write_result(args.result, result)


def write_result(result_path, result):
    """Write result JSON line to file."""
    try:
        with open(result_path, 'a') as f:
            f.write(json.dumps(result) + '\n')
    except Exception as e:
        print(f"Error writing result file: {e}", file=sys.stderr)
    sys.exit(0)


if __name__ == "__main__":
    main()
