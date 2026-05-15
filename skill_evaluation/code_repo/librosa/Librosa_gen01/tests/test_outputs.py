#!/usr/bin/env python3
"""
CLI validation script for Librosa_gen01 task.
Validates beat detection output against reference with tolerance.
"""

import argparse
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Validate beat detection output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", required=False, help="Path to reference file")
    args = parser.parse_args()

    output_path = Path(args.output)
    result_path = Path(args.result)
    
    # Initialize result
    result = {"Process": False, "Result": False, "comments": ""}
    
    try:
        # Check if output file exists
        if not output_path.exists():
            result["comments"] = f"Output file {output_path} does not exist"
            write_result(result_path, result)
            return
        
        # Parse output JSON
        try:
            with open(output_path, 'r') as f:
                output_data = json.load(f)
        except json.JSONDecodeError as e:
            result["comments"] = f"Output is not valid JSON: {e}"
            write_result(result_path, result)
            return
        except Exception as e:
            result["comments"] = f"Failed to read output file: {e}"
            write_result(result_path, result)
            return
        
        result["Process"] = True
        
        # Validate JSON structure - must have "beat_times" key
        if "beat_times" not in output_data:
            result["comments"] = "Output JSON missing required key 'beat_times'"
            write_result(result_path, result)
            return
        
        beat_times = output_data["beat_times"]
        
        # Validate that beat_times is a list
        if not isinstance(beat_times, list):
            result["comments"] = "'beat_times' must be an array/list"
            write_result(result_path, result)
            return
        
        # Validate that all elements are numeric (float or int)
        if not all(isinstance(t, (int, float)) for t in beat_times):
            result["comments"] = "All elements in 'beat_times' must be numeric (floats)"
            write_result(result_path, result)
            return
        
        # Validate that timestamps are in ascending order
        if beat_times != sorted(beat_times):
            result["comments"] = "'beat_times' must be sorted in ascending order"
            write_result(result_path, result)
            return
        
        # Skill gap validation: Check that values are in seconds (reasonable range)
        # Beat timestamps should be positive and typically < 1000 seconds for most audio
        # If agent returned frame indices instead of seconds, values would be much larger
        # or if they didn't convert properly, values would be wrong
        if beat_times:
            if any(t < 0 for t in beat_times):
                result["comments"] = "Beat timestamps must be non-negative"
                write_result(result_path, result)
                return
            
            # Check for suspiciously large values that might indicate frame indices
            # Frame indices would typically be in thousands, while seconds would be smaller
            if any(t > 10000 for t in beat_times):
                result["comments"] = "Beat timestamps appear to be frame indices, not seconds"
                write_result(result_path, result)
                return
        
        # If no reference provided, basic validation passes
        if not args.groundtruth:
            result["Result"] = True
            result["comments"] = "Output structure valid (no reference comparison)"
            write_result(result_path, result)
            return
        
        # Load reference
        groundtruth_path = Path(args.groundtruth)
        if not groundtruth_path.exists():
            result["comments"] = f"Reference file {groundtruth_path} does not exist"
            write_result(result_path, result)
            return
        
        try:
            with open(groundtruth_path, 'r') as f:
                reference_data = json.load(f)
        except Exception as e:
            result["comments"] = f"Failed to load reference: {e}"
            write_result(result_path, result)
            return
        
        if "beat_times" not in reference_data:
            result["comments"] = "Reference JSON missing 'beat_times' key"
            write_result(result_path, result)
            return
        
        reference_beats = reference_data["beat_times"]
        
        # Compare beats with tolerance
        tolerance = 0.05  # seconds, as specified in thresholds
        min_match_ratio = 0.9  # as specified in thresholds
        
        matched_beats = 0
        total_reference_beats = len(reference_beats)
        
        if total_reference_beats == 0:
            # Edge case: no beats in reference
            if len(beat_times) == 0:
                result["Result"] = True
                result["comments"] = "Both output and reference have no beats"
            else:
                result["comments"] = "Reference has no beats but output does"
            write_result(result_path, result)
            return
        
        # For each reference beat, check if there's a matching output beat within tolerance
        for ref_beat in reference_beats:
            for out_beat in beat_times:
                if abs(ref_beat - out_beat) <= tolerance:
                    matched_beats += 1
                    break
        
        match_ratio = matched_beats / total_reference_beats
        
        if match_ratio >= min_match_ratio:
            result["Result"] = True
            result["comments"] = f"Beat detection passed: {matched_beats}/{total_reference_beats} beats matched (ratio: {match_ratio:.2f})"
        else:
            result["comments"] = f"Insufficient beat matches: {matched_beats}/{total_reference_beats} (ratio: {match_ratio:.2f}, required: {min_match_ratio})"
        
    except Exception as e:
        result["comments"] = f"Unexpected error during validation: {e}"
    
    write_result(result_path, result)


def write_result(result_path: Path, result: dict):
    """Write result as a single JSON line to the result file."""
    with open(result_path, 'a') as f:
        f.write(json.dumps(result) + '\n')


if __name__ == "__main__":
    main()
    sys.exit(0)
