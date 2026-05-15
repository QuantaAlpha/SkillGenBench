#!/usr/bin/env python3
"""
CLI validation script for Librosa_gen03: Onset detection task.
Validates that the output JSON contains onset timestamps that match the reference
within specified tolerances.
"""

import argparse
import json
import sys
from pathlib import Path


def load_json(filepath):
    """Load and parse a JSON file."""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        return None, f"JSON decode error: {e}"
    except Exception as e:
        return None, f"Error reading file: {e}"


def validate_output_structure(data):
    """
    Validate that the output is a single array of numeric values.
    Returns (is_valid, error_message).
    """
    if not isinstance(data, list):
        return False, "Output must be a JSON array (list)"
    
    if len(data) == 0:
        return False, "Output array is empty"
    
    for i, item in enumerate(data):
        if not isinstance(item, (int, float)):
            return False, f"Element at index {i} is not numeric: {type(item).__name__}"
    
    return True, None


def validate_sorted_order(data):
    """Validate that timestamps are in ascending order."""
    for i in range(1, len(data)):
        if data[i] < data[i-1]:
            return False, f"Timestamps not sorted: {data[i-1]} > {data[i]} at index {i}"
    return True, None


def validate_decimal_places(data, expected_places=3):
    """
    Validate that all values are rounded to the expected number of decimal places.
    """
    for i, value in enumerate(data):
        # Convert to string and check decimal places
        str_value = str(float(value))
        if '.' in str_value:
            decimal_part = str_value.split('.')[1]
            # Remove trailing zeros for comparison
            decimal_part_stripped = decimal_part.rstrip('0')
            if len(decimal_part_stripped) > expected_places:
                return False, f"Value at index {i} ({value}) has more than {expected_places} decimal places"
        # Also check by rounding
        rounded = round(value, expected_places)
        if abs(value - rounded) > 1e-10:  # Small epsilon for floating point comparison
            return False, f"Value at index {i} ({value}) not properly rounded to {expected_places} decimal places"
    
    return True, None


def match_onsets(output_onsets, reference_onsets, tolerance=0.05):
    """
    Match output onsets to reference onsets within a temporal tolerance.
    Returns the match ratio (fraction of reference onsets matched).
    
    This implements a greedy matching algorithm where each reference onset
    is matched to the closest output onset within tolerance.
    """
    if len(reference_onsets) == 0:
        return 0.0
    
    matched_count = 0
    used_output_indices = set()
    
    for ref_onset in reference_onsets:
        best_match_idx = None
        best_distance = float('inf')
        
        for i, out_onset in enumerate(output_onsets):
            if i in used_output_indices:
                continue
            
            distance = abs(out_onset - ref_onset)
            if distance <= tolerance and distance < best_distance:
                best_distance = distance
                best_match_idx = i
        
        if best_match_idx is not None:
            matched_count += 1
            used_output_indices.add(best_match_idx)
    
    return matched_count / len(reference_onsets)


def validate_onset_detection_quality(output_onsets, reference_onsets, tolerance, min_ratio):
    """
    Validate that the onset detection quality meets the minimum threshold.
    This checks the skill gap: proper audio loading and frame-to-time conversion.
    """
    match_ratio = match_onsets(output_onsets, reference_onsets, tolerance)
    
    if match_ratio < min_ratio:
        return False, f"Match ratio {match_ratio:.2%} below minimum {min_ratio:.2%}. This suggests incorrect audio loading or frame-to-time conversion."
    
    return True, None


def main():
    parser = argparse.ArgumentParser(description='Validate onset detection output')
    parser.add_argument('--output', required=True, help='Path to output JSON file')
    parser.add_argument('--result', required=True, help='Path to result JSON file')
    parser.add_argument('--groundtruth', help='Path to reference JSON file')
    
    args = parser.parse_args()
    
    result = {
        "Process": False,
        "Result": False,
        "comments": ""
    }
    
    # Check output file exists
    output_path = Path(args.output)
    if not output_path.exists():
        result["comments"] = f"Output file not found: {args.output}"
        with open(args.result, 'w') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    
    # Load and parse output JSON
    output_data = load_json(args.output)
    if isinstance(output_data, tuple):
        result["comments"] = f"Failed to parse output JSON: {output_data[1]}"
        with open(args.result, 'w') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    
    result["Process"] = True
    
    # Validate output structure
    is_valid, error_msg = validate_output_structure(output_data)
    if not is_valid:
        result["comments"] = f"Invalid output structure: {error_msg}"
        with open(args.result, 'w') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    
    # Validate sorted order
    is_valid, error_msg = validate_sorted_order(output_data)
    if not is_valid:
        result["comments"] = f"Validation failed: {error_msg}"
        with open(args.result, 'w') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    
    # Validate decimal places
    is_valid, error_msg = validate_decimal_places(output_data, expected_places=3)
    if not is_valid:
        result["comments"] = f"Validation failed: {error_msg}"
        with open(args.result, 'w') as f:
            f.write(json.dumps(result) + '\n')
        sys.exit(0)
    
    # Load and compare against reference if provided
    if args.groundtruth:
        reference_path = Path(args.groundtruth)
        if not reference_path.exists():
            result["comments"] = f"Reference file not found: {args.groundtruth}"
            with open(args.result, 'w') as f:
                f.write(json.dumps(result) + '\n')
            sys.exit(0)
        
        reference_data = load_json(args.groundtruth)
        if isinstance(reference_data, tuple):
            result["comments"] = f"Failed to parse reference JSON: {reference_data[1]}"
            with open(args.result, 'w') as f:
                f.write(json.dumps(result) + '\n')
            sys.exit(0)
        
        # Validate reference structure
        is_valid, error_msg = validate_output_structure(reference_data)
        if not is_valid:
            result["comments"] = f"Invalid reference structure: {error_msg}"
            with open(args.result, 'w') as f:
                f.write(json.dumps(result) + '\n')
            sys.exit(0)
        
        # Compare onset detection quality
        tolerance = 0.05  # seconds
        min_match_ratio = 0.8
        
        is_valid, error_msg = validate_onset_detection_quality(
            output_data, reference_data, tolerance, min_match_ratio
        )
        if not is_valid:
            result["comments"] = error_msg
            with open(args.result, 'w') as f:
                f.write(json.dumps(result) + '\n')
            sys.exit(0)
        
        result["Result"] = True
        result["comments"] = f"All validations passed. Match ratio meets threshold with {len(output_data)} onsets detected."
    else:
        # No reference provided, only structural validation
        result["Result"] = True
        result["comments"] = f"Structural validation passed. {len(output_data)} onsets detected."
    
    # Write result
    with open(args.result, 'w') as f:
        f.write(json.dumps(result) + '\n')
    
    sys.exit(0)


if __name__ == '__main__':
    main()
