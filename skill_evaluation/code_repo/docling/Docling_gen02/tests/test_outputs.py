#!/usr/bin/env python3
"""
CLI validation script for Docling_gen02 task.
Validates DoclingDocument format table extraction from PDF.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple


def parse_args():
    parser = argparse.ArgumentParser(description="Validate Docling table extraction output")
    parser.add_argument("--output", required=True, help="Path to output file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to reference file")
    return parser.parse_args()


def write_result(result_path: str, process: bool, result: bool, comments: str):
    """Write validation result as JSON line."""
    with open(result_path, "a") as f:
        json.dump({"Process": process, "Result": result, "comments": comments}, f)
        f.write("\n")


def load_json(file_path: str) -> Tuple[bool, Any, str]:
    """Load and parse JSON file. Returns (success, data, error_msg)."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return True, data, ""
    except FileNotFoundError:
        return False, None, f"File not found: {file_path}"
    except json.JSONDecodeError as e:
        return False, None, f"Invalid JSON: {e}"
    except Exception as e:
        return False, None, f"Error loading file: {e}"


def validate_docling_schema(data: Dict[str, Any]) -> Tuple[bool, str]:
    """Validate DoclingDocument schema structure."""
    # Check top-level required keys
    if not isinstance(data, dict):
        return False, "Output must be a JSON object"
    
    # DoclingDocument typically has these top-level keys
    required_keys = ["name", "tables"]
    missing_keys = [k for k in required_keys if k not in data]
    if missing_keys:
        return False, f"Missing required top-level keys: {missing_keys}"
    
    # Validate tables structure
    tables = data.get("tables", [])
    if not isinstance(tables, list):
        return False, "tables must be a list"
    
    if len(tables) < 1:
        return False, "No tables found in output (min_tables: 1)"
    
    return True, ""


def validate_table_structure(table: Dict[str, Any], table_idx: int) -> Tuple[bool, str]:
    """Validate individual table structure according to DoclingDocument format."""
    # Check for cells array - critical for lossless format
    if "cells" not in table:
        return False, f"Table {table_idx}: missing 'cells' array (required for lossless format)"
    
    cells = table["cells"]
    if not isinstance(cells, list):
        return False, f"Table {table_idx}: 'cells' must be a list"
    
    if len(cells) == 0:
        return False, f"Table {table_idx}: 'cells' array is empty"
    
    # Validate cell structure - this is the critical skill gap check
    for cell_idx, cell in enumerate(cells):
        if not isinstance(cell, dict):
            return False, f"Table {table_idx}, cell {cell_idx}: cell must be an object"
        
        # Critical: Check for row_span and col_span attributes (lossless format requirement)
        if "row_span" not in cell:
            return False, f"Table {table_idx}, cell {cell_idx}: missing 'row_span' attribute (required for lossless format)"
        
        if "col_span" not in cell:
            return False, f"Table {table_idx}, cell {cell_idx}: missing 'col_span' attribute (required for lossless format)"
        
        # Validate span values are integers
        if not isinstance(cell.get("row_span"), int):
            return False, f"Table {table_idx}, cell {cell_idx}: 'row_span' must be an integer"
        
        if not isinstance(cell.get("col_span"), int):
            return False, f"Table {table_idx}, cell {cell_idx}: 'col_span' must be an integer"
        
        # Check for text content
        if "text" not in cell:
            return False, f"Table {table_idx}, cell {cell_idx}: missing 'text' attribute"
    
    # Check for table metadata - bbox and prov (page references)
    if "prov" not in table:
        return False, f"Table {table_idx}: missing 'prov' metadata (required for page references)"
    
    if "bbox" not in table:
        return False, f"Table {table_idx}: missing 'bbox' metadata (required for coordinates)"
    
    return True, ""


def compare_table_content(output_tables: List[Dict], ref_tables: List[Dict]) -> Tuple[bool, str]:
    """Compare table content with 95% tolerance."""
    if len(output_tables) != len(ref_tables):
        return False, f"Table count mismatch: output has {len(output_tables)}, reference has {len(ref_tables)}"
    
    total_cells = 0
    matching_cells = 0
    
    for table_idx, (out_table, ref_table) in enumerate(zip(output_tables, ref_tables)):
        out_cells = out_table.get("cells", [])
        ref_cells = ref_table.get("cells", [])
        
        if len(out_cells) != len(ref_cells):
            return False, f"Table {table_idx}: cell count mismatch (output: {len(out_cells)}, reference: {len(ref_cells)})"
        
        for cell_idx, (out_cell, ref_cell) in enumerate(zip(out_cells, ref_cells)):
            total_cells += 1
            
            # Compare text content
            out_text = str(out_cell.get("text", "")).strip()
            ref_text = str(ref_cell.get("text", "")).strip()
            
            if out_text == ref_text:
                matching_cells += 1
            
            # Compare span values (exact match required)
            if out_cell.get("row_span") != ref_cell.get("row_span"):
                return False, f"Table {table_idx}, cell {cell_idx}: row_span mismatch"
            
            if out_cell.get("col_span") != ref_cell.get("col_span"):
                return False, f"Table {table_idx}, cell {cell_idx}: col_span mismatch"
    
    if total_cells == 0:
        return False, "No cells found to compare"
    
    match_ratio = matching_cells / total_cells
    if match_ratio < 0.95:
        return False, f"Content match ratio {match_ratio:.2%} below threshold 95%"
    
    return True, f"Content match ratio: {match_ratio:.2%}"


def main():
    args = parse_args()
    
    # Check output file exists
    if not Path(args.output).exists():
        write_result(args.result, False, False, f"Output file not found: {args.output}")
        sys.exit(0)
    
    # Load and parse output JSON
    success, output_data, error_msg = load_json(args.output)
    if not success:
        write_result(args.result, False, False, f"Failed to parse output: {error_msg}")
        sys.exit(0)
    
    # Validate DoclingDocument schema
    valid, error_msg = validate_docling_schema(output_data)
    if not valid:
        write_result(args.result, True, False, f"Schema validation failed: {error_msg}")
        sys.exit(0)
    
    # Validate each table structure (critical skill gap check)
    tables = output_data.get("tables", [])
    for idx, table in enumerate(tables):
        valid, error_msg = validate_table_structure(table, idx)
        if not valid:
            write_result(args.result, True, False, f"Table structure validation failed: {error_msg}")
            sys.exit(0)
    
    # If groundtruth provided, compare content
    if args.groundtruth:
        success, ref_data, error_msg = load_json(args.groundtruth)
        if not success:
            write_result(args.result, True, False, f"Failed to load reference: {error_msg}")
            sys.exit(0)
        
        ref_tables = ref_data.get("tables", [])
        valid, msg = compare_table_content(tables, ref_tables)
        if not valid:
            write_result(args.result, True, False, f"Content comparison failed: {msg}")
            sys.exit(0)
        
        write_result(args.result, True, True, f"All validations passed. {msg}")
    else:
        write_result(args.result, True, True, f"Schema and structure validation passed. Found {len(tables)} tables.")
    
    sys.exit(0)


if __name__ == "__main__":
    main()
