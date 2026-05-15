#!/usr/bin/env python3
"""
CLI validation script for Crawl4AI_gen01 task.
Validates markdown output against reference with structural checks.
"""

import argparse
import json
import re
import sys
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser(description="Validate Crawl4AI markdown output")
    parser.add_argument("--output", required=True, help="Path to agent output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to reference markdown file")
    return parser.parse_args()


def write_result(result_path: str, process: bool, result: bool, comments: str):
    """Write validation result as JSON line."""
    with open(result_path, "a") as f:
        json.dump({"Process": process, "Result": result, "comments": comments}, f)
        f.write("\n")


def count_pipe_tables(text: str) -> int:
    """Count pipe-delimited markdown tables with alignment markers."""
    # Look for table patterns: header row, separator with alignment markers, data rows
    # Pattern: lines with pipes, followed by line with |---|, followed by more pipe lines
    lines = text.split("\n")
    table_count = 0
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        # Check if this looks like a table header (has pipes)
        if "|" in line and line.count("|") >= 2:
            # Check next line for alignment markers
            if i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                # Alignment marker pattern: |---|, |:---|, |---:|, |:---:|
                if re.search(r'\|[\s:]*-+[\s:]*\|', next_line):
                    table_count += 1
                    # Skip past this table
                    i += 2
                    while i < len(lines) and "|" in lines[i]:
                        i += 1
                    continue
        i += 1
    return table_count


def count_citations(text: str) -> int:
    """Count citation brackets with numeric references [1], [2], etc."""
    # Match [digit(s)] pattern
    citations = re.findall(r'\[\d+\]', text)
    return len(citations)


def count_headings(text: str) -> int:
    """Count markdown headings (lines starting with #)."""
    lines = text.split("\n")
    heading_count = 0
    for line in lines:
        stripped = line.strip()
        # Match lines starting with 1-6 hashes followed by space
        if re.match(r'^#{1,6}\s+', stripped):
            heading_count += 1
    return heading_count


def count_anchor_links(text: str) -> int:
    """Count internal anchor links using hash notation."""
    # Match markdown links with hash: [text](#anchor) or just (#anchor)
    anchor_links = re.findall(r'\[([^\]]*)\]\(#[^)]+\)', text)
    # Also match standalone anchor references
    standalone_anchors = re.findall(r'(?<!\[)\(#[^)]+\)(?!\])', text)
    return len(anchor_links) + len(standalone_anchors)


def check_nested_lists(text: str) -> bool:
    """Check for nested list structures with proper indentation."""
    lines = text.split("\n")
    has_nested = False
    for line in lines:
        # Check for indented list items (spaces/tabs before -, *, or digit.)
        if re.match(r'^[\s]{2,}[-*]|\s+\d+\.', line):
            has_nested = True
            break
    return has_nested


def check_crawl4ai_specific_features(text: str) -> tuple[bool, str]:
    """
    Validate Crawl4AI-specific markdown features that distinguish it from generic converters.
    This catches the skill gap: generic HTML-to-markdown tools don't preserve Wikipedia's
    complex structures the way Crawl4AI's DefaultMarkdownGenerator does.
    """
    issues = []
    
    # 1. Check for proper table alignment markers (not just pipes)
    # Crawl4AI preserves alignment: |:---|, |---:|, |:---:|
    if not re.search(r'\|[\s:]*-{3,}[\s:]*\|', text):
        issues.append("Missing table alignment markers (|---|) - generic converters often omit these")
    
    # 2. Check for preserved citation format [digit]
    # Generic converters often strip or mangle Wikipedia citations
    citation_count = count_citations(text)
    if citation_count == 0:
        issues.append("No citation brackets [N] found - Wikipedia citations not preserved")
    
    # 3. Check for internal anchor links with hash notation
    # Generic converters lose Wikipedia's internal reference structure
    if not re.search(r'\[([^\]]*)\]\(#[^)]+\)', text):
        issues.append("No internal anchor links [text](#anchor) found - reference structure lost")
    
    # 4. Check for proper heading hierarchy (multiple levels)
    # Crawl4AI preserves exact heading structure
    heading_levels = set()
    for match in re.finditer(r'^(#{1,6})\s+', text, re.MULTILINE):
        heading_levels.add(len(match.group(1)))
    if len(heading_levels) < 2:
        issues.append("Insufficient heading hierarchy - only {} level(s) found".format(len(heading_levels)))
    
    # 5. Check for multi-column tables (tables with 3+ columns)
    # Wikipedia has complex multi-column tables that generic converters flatten
    table_lines = [line for line in text.split("\n") if re.search(r'\|[\s:]*-+[\s:]*\|', line)]
    has_multicolumn = False
    for line in table_lines:
        if line.count("|") >= 4:  # At least 3 columns (4 pipes)
            has_multicolumn = True
            break
    if not has_multicolumn:
        issues.append("No multi-column tables found - complex Wikipedia tables may be flattened")
    
    if issues:
        return False, "; ".join(issues)
    return True, "Crawl4AI-specific features validated"


def main():
    args = parse_args()
    
    # Check output file exists
    output_path = Path(args.output)
    if not output_path.exists():
        write_result(args.result, False, False, "Output file does not exist")
        sys.exit(0)
    
    # Read output content
    try:
        with open(output_path, "r", encoding="utf-8") as f:
            output_text = f.read()
    except Exception as e:
        write_result(args.result, False, False, f"Failed to read output file: {e}")
        sys.exit(0)
    
    # Check non-empty
    if not output_text.strip():
        write_result(args.result, True, False, "Output file is empty")
        sys.exit(0)
    
    # Validate thresholds from spec
    thresholds = {
        "min_table_count": 1,
        "min_citation_count": 5,
        "min_heading_count": 3,
        "min_anchor_link_count": 2
    }
    
    table_count = count_pipe_tables(output_text)
    citation_count = count_citations(output_text)
    heading_count = count_headings(output_text)
    anchor_link_count = count_anchor_links(output_text)
    
    validation_results = []
    
    if table_count < thresholds["min_table_count"]:
        validation_results.append(f"Table count {table_count} < {thresholds['min_table_count']}")
    
    if citation_count < thresholds["min_citation_count"]:
        validation_results.append(f"Citation count {citation_count} < {thresholds['min_citation_count']}")
    
    if heading_count < thresholds["min_heading_count"]:
        validation_results.append(f"Heading count {heading_count} < {thresholds['min_heading_count']}")
    
    if anchor_link_count < thresholds["min_anchor_link_count"]:
        validation_results.append(f"Anchor link count {anchor_link_count} < {thresholds['min_anchor_link_count']}")
    
    # Check nested lists
    if not check_nested_lists(output_text):
        validation_results.append("No nested list structures found")
    
    # CRITICAL: Check Crawl4AI-specific features (skill gap validation)
    crawl4ai_valid, crawl4ai_msg = check_crawl4ai_specific_features(output_text)
    if not crawl4ai_valid:
        validation_results.append(f"Crawl4AI-specific validation failed: {crawl4ai_msg}")
    
    # If reference provided, do additional structural comparison
    if args.groundtruth:
        ref_path = Path(args.groundtruth)
        if ref_path.exists():
            try:
                with open(ref_path, "r", encoding="utf-8") as f:
                    ref_text = f.read()
                
                # Compare structural elements (not exact match)
                ref_table_count = count_pipe_tables(ref_text)
                ref_citation_count = count_citations(ref_text)
                ref_heading_count = count_headings(ref_text)
                
                # Allow some tolerance but check general alignment
                if abs(table_count - ref_table_count) > max(1, ref_table_count * 0.3):
                    validation_results.append(
                        f"Table count mismatch: got {table_count}, reference has {ref_table_count}"
                    )
                
                if abs(heading_count - ref_heading_count) > max(2, ref_heading_count * 0.2):
                    validation_results.append(
                        f"Heading count mismatch: got {heading_count}, reference has {ref_heading_count}"
                    )
                
            except Exception as e:
                validation_results.append(f"Failed to compare with reference: {e}")
    
    # Determine final result
    if validation_results:
        comments = "; ".join(validation_results)
        write_result(args.result, True, False, comments)
    else:
        write_result(
            args.result, 
            True, 
            True, 
            f"All validations passed: {table_count} tables, {citation_count} citations, "
            f"{heading_count} headings, {anchor_link_count} anchor links; {crawl4ai_msg}"
        )
    
    sys.exit(0)


if __name__ == "__main__":
    main()
