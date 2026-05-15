#!/usr/bin/env python3
"""
CLI validation script for ScrapeGraphAI_gen02 task.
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


def validate_json_parse(output_path: str) -> Tuple[bool, Any, str]:
    """Validate that output is valid JSON."""
    try:
        with open(output_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return True, data, ""
    except FileNotFoundError:
        return False, None, "Output file not found"
    except json.JSONDecodeError as e:
        return False, None, f"Invalid JSON: {str(e)}"
    except Exception as e:
        return False, None, f"Error reading output: {str(e)}"


def validate_section_schema(section: Any, path: str = "root") -> Tuple[bool, str]:
    """
    Validate that a section object has the exact required schema.
    Required keys: section_title, level, text_content, subsections
    """
    if not isinstance(section, dict):
        return False, f"Section at {path} is not a dict"
    
    required_keys = {"section_title", "level", "text_content", "subsections"}
    actual_keys = set(section.keys())
    
    if actual_keys != required_keys:
        missing = required_keys - actual_keys
        extra = actual_keys - required_keys
        msg = f"Schema mismatch at {path}."
        if missing:
            msg += f" Missing keys: {missing}."
        if extra:
            msg += f" Extra keys: {extra}."
        return False, msg
    
    # Validate types
    if not isinstance(section.get("section_title"), str):
        return False, f"section_title at {path} must be string"
    
    if not isinstance(section.get("level"), int):
        return False, f"level at {path} must be integer"
    
    if not isinstance(section.get("text_content"), str):
        return False, f"text_content at {path} must be string"
    
    if not isinstance(section.get("subsections"), list):
        return False, f"subsections at {path} must be list"
    
    # Validate level is positive
    if section["level"] < 1:
        return False, f"level at {path} must be >= 1, got {section['level']}"
    
    return True, ""


def validate_hierarchy_recursive(
    sections: List[Dict], 
    parent_level: int = 0, 
    path: str = "root"
) -> Tuple[bool, str, int]:
    """
    Recursively validate section hierarchy.
    Returns: (valid, error_message, max_depth)
    """
    if not isinstance(sections, list):
        return False, f"Sections at {path} must be a list", 0
    
    max_depth = 0
    
    for i, section in enumerate(sections):
        section_path = f"{path}[{i}]"
        
        # Validate schema
        valid, msg = validate_section_schema(section, section_path)
        if not valid:
            return False, msg, 0
        
        level = section["level"]
        
        # Validate level increment (should be parent_level + 1 for proper nesting)
        if parent_level > 0 and level != parent_level + 1:
            return False, f"Level at {section_path} should be {parent_level + 1}, got {level}", 0
        
        # For top-level sections, level should be 1
        if parent_level == 0 and level != 1:
            return False, f"Top-level section at {section_path} should have level 1, got {level}", 0
        
        # Recursively validate subsections
        subsections = section["subsections"]
        if subsections:
            valid, msg, sub_depth = validate_hierarchy_recursive(
                subsections, level, f"{section_path}.subsections"
            )
            if not valid:
                return False, msg, 0
            max_depth = max(max_depth, sub_depth + 1)
        else:
            max_depth = max(max_depth, 1)
    
    return True, "", max_depth


def count_top_level_sections(data: Any) -> int:
    """Count top-level sections in the output."""
    if isinstance(data, list):
        return len(data)
    elif isinstance(data, dict):
        # Check if it's a wrapper object with a sections key
        if "sections" in data and isinstance(data["sections"], list):
            return len(data["sections"])
        # Or if it's a single root section with subsections
        if "subsections" in data and isinstance(data["subsections"], list):
            return len(data["subsections"])
    return 0


def get_sections_list(data: Any) -> List[Dict]:
    """Extract the list of sections from various possible root structures."""
    if isinstance(data, list):
        return data
    elif isinstance(data, dict):
        if "sections" in data and isinstance(data["sections"], list):
            return data["sections"]
        if "subsections" in data and isinstance(data["subsections"], list):
            return data["subsections"]
        # If it's a single section object, wrap it
        if "section_title" in data:
            return [data]
    return []


def compare_sections_structure(output_data: Any, reference_data: Any) -> Tuple[bool, str]:
    """Compare output structure against reference."""
    output_sections = get_sections_list(output_data)
    reference_sections = get_sections_list(reference_data)
    
    if len(output_sections) != len(reference_sections):
        return False, f"Section count mismatch: expected {len(reference_sections)}, got {len(output_sections)}"
    
    # Deep comparison of structure
    def compare_recursive(out_secs: List, ref_secs: List, path: str) -> Tuple[bool, str]:
        if len(out_secs) != len(ref_secs):
            return False, f"Subsection count mismatch at {path}: expected {len(ref_secs)}, got {len(out_secs)}"
        
        for i, (out_sec, ref_sec) in enumerate(zip(out_secs, ref_secs)):
            sec_path = f"{path}[{i}]"
            
            # Compare section_title
            if out_sec["section_title"] != ref_sec["section_title"]:
                return False, f"Section title mismatch at {sec_path}: expected '{ref_sec['section_title']}', got '{out_sec['section_title']}'"
            
            # Compare level
            if out_sec["level"] != ref_sec["level"]:
                return False, f"Level mismatch at {sec_path}: expected {ref_sec['level']}, got {out_sec['level']}"
            
            # Compare text_content (allowing for whitespace normalization)
            out_text = out_sec["text_content"].strip()
            ref_text = ref_sec["text_content"].strip()
            if out_text != ref_text:
                return False, f"Text content mismatch at {sec_path}"
            
            # Recursively compare subsections
            valid, msg = compare_recursive(
                out_sec["subsections"], 
                ref_sec["subsections"], 
                f"{sec_path}.subsections"
            )
            if not valid:
                return False, msg
        
        return True, ""
    
    return compare_recursive(output_sections, reference_sections, "root")


def main():
    args = parse_args()
    
    # Check if output file exists
    if not Path(args.output).exists():
        write_result(args.result, False, False, "Output file does not exist")
        sys.exit(0)
    
    # Validate JSON parse
    valid, data, error = validate_json_parse(args.output)
    if not valid:
        write_result(args.result, False, False, error)
        sys.exit(0)
    
    # Extract sections list
    sections = get_sections_list(data)
    
    if not sections:
        write_result(args.result, True, False, "No sections found in output")
        sys.exit(0)
    
    # Validate schema for all sections
    valid, error, max_depth = validate_hierarchy_recursive(sections)
    if not valid:
        write_result(args.result, True, False, f"Schema validation failed: {error}")
        sys.exit(0)
    
    # Check minimum top-level sections (threshold: 8)
    top_level_count = len(sections)
    if top_level_count < 8:
        write_result(
            args.result, True, False, 
            f"Insufficient top-level sections: expected at least 8, got {top_level_count}"
        )
        sys.exit(0)
    
    # Check minimum hierarchy depth (threshold: 3)
    if max_depth < 3:
        write_result(
            args.result, True, False, 
            f"Insufficient hierarchy depth: expected at least 3 levels, got {max_depth}"
        )
        sys.exit(0)
    
    # SKILL GAP CHECK: Verify exact schema with library-specific keys
    # Check that sections use the exact keys: section_title, level, text_content, subsections
    # This catches agents using generic keys like 'title', 'children', 'content'
    for i, section in enumerate(sections):
        if set(section.keys()) != {"section_title", "level", "text_content", "subsections"}:
            write_result(
                args.result, True, False,
                f"Section {i} uses incorrect keys. Required: section_title, level, text_content, subsections. Got: {list(section.keys())}"
            )
            sys.exit(0)
    
    # If groundtruth is provided, compare against reference
    if args.groundtruth:
        try:
            with open(args.groundtruth, "r", encoding="utf-8") as f:
                reference_data = json.load(f)
            
            valid, error = compare_sections_structure(data, reference_data)
            if not valid:
                write_result(args.result, True, False, f"Structure comparison failed: {error}")
                sys.exit(0)
            
        except Exception as e:
            write_result(args.result, True, False, f"Error comparing with reference: {str(e)}")
            sys.exit(0)
    
    # All checks passed
    write_result(args.result, True, True, "All validation checks passed")
    sys.exit(0)


if __name__ == "__main__":
    main()
