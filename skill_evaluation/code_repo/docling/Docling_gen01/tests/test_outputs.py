#!/usr/bin/env python3
"""
CLI validation script for Docling_gen01 task.
Validates that Docling processed HTML with proper structural transformations.
"""

import argparse
import json
import re
import sys
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser(description="Validate Docling HTML processing output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    return parser.parse_args()


def validate_output(output_path: Path) -> dict:
    """
    Validate the processed HTML output according to evaluation spec.
    
    Returns dict with:
    - process: bool (file exists and is parseable)
    - result: bool (passes all validation checks)
    - comments: str (explanation)
    """
    comments = []
    
    # Check 1: File existence
    if not output_path.exists():
        return {
            "Process": False,
            "Result": False,
            "comments": f"Output file does not exist: {output_path}"
        }
    
    # Check 2: Non-empty content
    try:
        content = output_path.read_text(encoding='utf-8')
    except Exception as e:
        return {
            "Process": False,
            "Result": False,
            "comments": f"Failed to read output file: {e}"
        }
    
    if not content.strip():
        return {
            "Process": True,
            "Result": False,
            "comments": "Output file is empty"
        }
    
    comments.append("File exists and is non-empty")
    
    # Check 3: Basic HTML structure
    if not re.search(r'<html|<body|<div', content, re.IGNORECASE):
        return {
            "Process": True,
            "Result": False,
            "comments": "Output does not appear to be valid HTML"
        }
    
    # Check 4: Heading hierarchy (normalized structure)
    # Count heading elements - should have proper hierarchy
    heading_pattern = r'<h[1-6][^>]*>.*?</h[1-6]>'
    headings = re.findall(heading_pattern, content, re.IGNORECASE | re.DOTALL)
    heading_count = len(headings)
    
    min_heading_count = 5
    if heading_count < min_heading_count:
        return {
            "Process": True,
            "Result": False,
            "comments": f"Insufficient heading elements: found {heading_count}, expected at least {min_heading_count}"
        }
    
    comments.append(f"Found {heading_count} heading elements (>= {min_heading_count})")
    
    # Check 5: Verify heading hierarchy normalization (not just raw passthrough)
    # Docling normalizes headings - check for proper h1, h2, h3 hierarchy
    h1_count = len(re.findall(r'<h1[^>]*>', content, re.IGNORECASE))
    h2_count = len(re.findall(r'<h2[^>]*>', content, re.IGNORECASE))
    h3_count = len(re.findall(r'<h3[^>]*>', content, re.IGNORECASE))
    
    # Docling should create a normalized hierarchy starting from h1
    if h1_count == 0:
        return {
            "Process": True,
            "Result": False,
            "comments": "No h1 elements found - document model should normalize heading hierarchy starting from h1"
        }
    
    comments.append(f"Heading hierarchy: h1={h1_count}, h2={h2_count}, h3={h3_count}")
    
    # Check 6: List structures with proper nesting
    # Count list elements (ul/ol with li)
    list_pattern = r'<(ul|ol)[^>]*>.*?</\1>'
    lists = re.findall(list_pattern, content, re.IGNORECASE | re.DOTALL)
    list_count = len(lists)
    
    min_list_count = 2
    if list_count < min_list_count:
        return {
            "Process": True,
            "Result": False,
            "comments": f"Insufficient list elements: found {list_count}, expected at least {min_list_count}"
        }
    
    # Verify list items exist within lists
    li_pattern = r'<li[^>]*>.*?</li>'
    list_items = re.findall(li_pattern, content, re.IGNORECASE | re.DOTALL)
    if len(list_items) == 0:
        return {
            "Process": True,
            "Result": False,
            "comments": "Lists found but no list items (li elements) present"
        }
    
    comments.append(f"Found {list_count} list structures with {len(list_items)} list items")
    
    # Check 7: Hyperlinks with preserved attributes
    # Count anchor tags with href attributes
    link_pattern = r'<a[^>]+href=["\'][^"\']*["\'][^>]*>.*?</a>'
    links = re.findall(link_pattern, content, re.IGNORECASE | re.DOTALL)
    link_count = len(links)
    
    min_link_count = 10
    if link_count < min_link_count:
        return {
            "Process": True,
            "Result": False,
            "comments": f"Insufficient hyperlinks: found {link_count}, expected at least {min_link_count}"
        }
    
    comments.append(f"Found {link_count} hyperlinks with href attributes (>= {min_link_count})")
    
    # Check 8: CRITICAL - Verify Docling-specific transformations
    # Docling's document model should produce normalized structure, not raw passthrough
    # Check for indicators that document model processing occurred:
    
    # 8a: Check that content is not just a direct copy (should have transformations)
    # Look for Docling-specific patterns or normalized structure
    
    # 8b: Verify proper nesting in lists (Docling normalizes list nesting)
    nested_list_pattern = r'<li[^>]*>.*?<(ul|ol)[^>]*>.*?</\1>.*?</li>'
    nested_lists = re.findall(nested_list_pattern, content, re.IGNORECASE | re.DOTALL)
    if len(nested_lists) > 0:
        comments.append(f"Found {len(nested_lists)} properly nested list structures")
    
    # 8c: Check for document structure markers
    # Docling typically adds structure through proper semantic HTML
    # Verify headings are not all the same level (which would indicate passthrough)
    unique_heading_levels = set()
    for match in re.finditer(r'<h([1-6])[^>]*>', content, re.IGNORECASE):
        unique_heading_levels.add(match.group(1))
    
    if len(unique_heading_levels) < 2:
        return {
            "Process": True,
            "Result": False,
            "comments": "All headings at same level - indicates raw passthrough rather than document model normalization"
        }
    
    comments.append(f"Document has {len(unique_heading_levels)} distinct heading levels (normalized hierarchy)")
    
    # 8d: Verify that links maintain proper structure (not broken by processing)
    # Check that href attributes are properly formatted
    malformed_links = re.findall(r'<a[^>]*href=["\']["\']', content, re.IGNORECASE)
    if len(malformed_links) > link_count * 0.5:  # More than 50% malformed
        return {
            "Process": True,
            "Result": False,
            "comments": "Too many malformed links - href attributes not properly preserved"
        }
    
    # All checks passed
    return {
        "Process": True,
        "Result": True,
        "comments": "; ".join(comments)
    }


def main():
    args = parse_args()
    output_path = Path(args.output)
    result_path = Path(args.result)
    
    # Validate output
    result = validate_output(output_path)
    
    # Write result as JSON line
    with open(result_path, 'a') as f:
        f.write(json.dumps(result) + '\n')
    
    sys.exit(0)


if __name__ == "__main__":
    main()
