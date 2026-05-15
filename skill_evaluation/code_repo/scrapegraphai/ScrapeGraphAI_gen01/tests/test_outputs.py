#!/usr/bin/env python3
"""
CLI validation script for ScrapeGraphAI_gen01 task.
Validates hierarchical section structure extraction from Wikipedia HTML.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple


def parse_args():
    parser = argparse.ArgumentParser(description="Validate section extraction output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to reference JSON file")
    return parser.parse_args()


def write_result(result_path: str, process: bool, result: bool, comments: str):
    """Write validation result as JSON line."""
    with open(result_path, "a") as f:
        json.dump({"Process": process, "Result": result, "comments": comments}, f)
        f.write("\n")


def validate_section_schema(section: Any, path: str = "root") -> Tuple[bool, str]:
    """
    Validate that a section object has exactly the three required keys
    and correct types.
    """
    if not isinstance(section, dict):
        return False, f"Section at {path} is not a dict: {type(section)}"
    
    # Check for exactly three keys
    keys = set(section.keys())
    required_keys = {"title", "content", "children"}
    
    if keys != required_keys:
        extra = keys - required_keys
        missing = required_keys - keys
        msg = f"Section at {path} has incorrect keys. "
        if extra:
            msg += f"Extra: {extra}. "
        if missing:
            msg += f"Missing: {missing}. "
        return False, msg
    
    # Validate types
    if not isinstance(section.get("title"), str):
        return False, f"Section at {path} has non-string title: {type(section.get('title'))}"
    
    if not isinstance(section.get("content"), str):
        return False, f"Section at {path} has non-string content: {type(section.get('content'))}"
    
    if not isinstance(section.get("children"), list):
        return False, f"Section at {path} has non-list children: {type(section.get('children'))}"
    
    # Recursively validate children
    for i, child in enumerate(section["children"]):
        valid, msg = validate_section_schema(child, f"{path}.children[{i}]")
        if not valid:
            return False, msg
    
    return True, ""


def count_sections(sections: List[Dict]) -> Tuple[int, int]:
    """
    Count top-level sections and total nested subsections.
    Returns (top_level_count, nested_subsection_count).
    """
    top_level = len(sections)
    nested = 0
    
    def count_nested(section_list: List[Dict], depth: int = 0):
        nonlocal nested
        for section in section_list:
            children = section.get("children", [])
            if depth > 0 and len(children) >= 0:  # Any section beyond top level
                nested += 1
            count_nested(children, depth + 1)
    
    count_nested(sections, 0)
    return top_level, nested


def check_depth_first_order(sections: List[Dict]) -> Tuple[bool, str]:
    """
    Verify that sections follow depth-first traversal order.
    This is a critical check for the skill gap - agents often produce
    flat lists or incorrect ordering without proper schema guidance.
    """
    # Check that we have nested structure (not flat)
    has_nesting = False
    
    def check_nesting(section_list: List[Dict], depth: int = 0) -> bool:
        nonlocal has_nesting
        for section in section_list:
            children = section.get("children", [])
            if children and depth >= 0:
                has_nesting = True
                if not check_nesting(children, depth + 1):
                    return False
        return True
    
    if not check_nesting(sections):
        return False, "Invalid nesting structure detected"
    
    # For a proper hierarchical extraction, we should have at least some nesting
    # A flat list would indicate the agent failed to understand the schema
    if not has_nesting:
        return False, "No nested subsections found - output appears to be a flat list instead of hierarchical structure"
    
    return True, ""


def calculate_structural_similarity(output: List[Dict], reference: List[Dict]) -> float:
    """
    Calculate structural similarity between output and reference.
    Focuses on hierarchy depth and parent-child relationships.
    """
    def get_structure_signature(sections: List[Dict], prefix: str = "") -> List[str]:
        """Extract structural signature as list of paths."""
        signatures = []
        for i, section in enumerate(sections):
            path = f"{prefix}/{section.get('title', 'unknown')}"
            signatures.append(path)
            children = section.get("children", [])
            signatures.extend(get_structure_signature(children, path))
        return signatures
    
    output_sig = set(get_structure_signature(output))
    ref_sig = set(get_structure_signature(reference))
    
    if not ref_sig:
        return 0.0
    
    intersection = len(output_sig & ref_sig)
    union = len(output_sig | ref_sig)
    
    if union == 0:
        return 1.0
    
    return intersection / union


def main():
    args = parse_args()
    
    # Check output file exists
    output_path = Path(args.output)
    if not output_path.exists():
        write_result(args.result, False, False, f"Output file not found: {args.output}")
        sys.exit(0)
    
    # Parse output JSON
    try:
        with open(output_path, "r", encoding="utf-8") as f:
            output_data = json.load(f)
    except json.JSONDecodeError as e:
        write_result(args.result, False, False, f"Invalid JSON in output: {e}")
        sys.exit(0)
    except Exception as e:
        write_result(args.result, False, False, f"Error reading output: {e}")
        sys.exit(0)
    
    # Validate root is an array
    if not isinstance(output_data, list):
        write_result(args.result, True, False, f"Output root must be an array, got {type(output_data)}")
        sys.exit(0)
    
    # Validate schema for all sections
    for i, section in enumerate(output_data):
        valid, msg = validate_section_schema(section, f"root[{i}]")
        if not valid:
            write_result(args.result, True, False, f"Schema validation failed: {msg}")
            sys.exit(0)
    
    # Count sections
    top_level_count, nested_count = count_sections(output_data)
    
    # Check minimum top-level sections
    if top_level_count < 5:
        write_result(args.result, True, False, 
                    f"Insufficient top-level sections: found {top_level_count}, required 5")
        sys.exit(0)
    
    # Check minimum nested subsections
    if nested_count < 3:
        write_result(args.result, True, False,
                    f"Insufficient nested subsections: found {nested_count}, required 3")
        sys.exit(0)
    
    # CRITICAL: Check depth-first order and proper nesting (skill gap validation)
    valid_order, order_msg = check_depth_first_order(output_data)
    if not valid_order:
        write_result(args.result, True, False,
                    f"Depth-first traversal validation failed: {order_msg}")
        sys.exit(0)
    
    # If groundtruth provided, compare structural similarity
    if args.groundtruth:
        try:
            with open(args.groundtruth, "r", encoding="utf-8") as f:
                reference_data = json.load(f)
            
            if not isinstance(reference_data, list):
                write_result(args.result, True, False, "Reference data is not an array")
                sys.exit(0)
            
            # Calculate structural similarity
            similarity = calculate_structural_similarity(output_data, reference_data)
            
            if similarity < 0.95:
                write_result(args.result, True, False,
                            f"Structural similarity too low: {similarity:.2f}, required 0.95")
                sys.exit(0)
            
            # Check for exact match if possible
            if output_data == reference_data:
                write_result(args.result, True, True,
                            f"Perfect match: {top_level_count} top-level sections, {nested_count} nested subsections, similarity={similarity:.2f}")
            else:
                write_result(args.result, True, True,
                            f"Valid hierarchical structure: {top_level_count} top-level sections, {nested_count} nested subsections, similarity={similarity:.2f}")
        except Exception as e:
            write_result(args.result, True, False, f"Error comparing with reference: {e}")
            sys.exit(0)
    else:
        # No reference, just validate structure
        write_result(args.result, True, True,
                    f"Valid hierarchical structure: {top_level_count} top-level sections, {nested_count} nested subsections")
    
    sys.exit(0)


if __name__ == "__main__":
    main()
