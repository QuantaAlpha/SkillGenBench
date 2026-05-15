#!/usr/bin/env python3
"""
CLI validation script for Docling_gen03 task.
Validates that the output JSON conforms to DoclingDocument format with proper table structure,
cell-level rowspan/colspan attributes, and provenance linking.
"""

import argparse
import json
import sys
from pathlib import Path


def validate_output(output_path: Path) -> tuple[bool, bool, str]:
    """
    Validate the output JSON file against DoclingDocument requirements.
    
    Returns:
        (process_success, result_success, comments)
    """
    # Check file existence
    if not output_path.exists():
        return False, False, f"Output file not found: {output_path}"
    
    # Parse JSON
    try:
        with open(output_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return True, False, f"Invalid JSON: {e}"
    except Exception as e:
        return False, False, f"Error reading file: {e}"
    
    comments = []
    
    # Check if data is a dictionary (DoclingDocument root)
    if not isinstance(data, dict):
        return True, False, "Output must be a JSON object (dictionary)"
    
    # Check for required DoclingDocument top-level keys
    # DoclingDocument typically has: name, metadata, body (or tables), etc.
    has_metadata = "metadata" in data or "meta" in data or "document_metadata" in data
    has_body_or_tables = "body" in data or "tables" in data
    
    if not has_metadata:
        comments.append("Missing document-level metadata field (expected 'metadata', 'meta', or 'document_metadata')")
    
    if not has_body_or_tables:
        return True, False, "Missing 'body' or 'tables' array in DoclingDocument structure"
    
    # Extract tables array
    tables = []
    if "tables" in data:
        tables = data["tables"] if isinstance(data["tables"], list) else [data["tables"]]
    elif "body" in data:
        body = data["body"]
        if isinstance(body, list):
            # Filter for table elements
            tables = [item for item in body if isinstance(item, dict) and 
                     (item.get("type") == "table" or "cells" in item or "rows" in item)]
        elif isinstance(body, dict):
            tables = [body]
    
    if not tables:
        return True, False, "No tables found in output (expected at least 1 table)"
    
    comments.append(f"Found {len(tables)} table(s)")
    
    # Check provenance at document level
    provenance_entries = []
    if "prov" in data:
        provenance_entries = data["prov"] if isinstance(data["prov"], list) else []
    elif "provenance" in data:
        provenance_entries = data["provenance"] if isinstance(data["provenance"], list) else []
    
    has_provenance = len(provenance_entries) > 0
    if not has_provenance:
        comments.append("Warning: No document-level provenance entries found (expected 'prov' or 'provenance' array)")
    
    # Validate each table
    table_validation_passed = True
    for idx, table in enumerate(tables):
        if not isinstance(table, dict):
            comments.append(f"Table {idx} is not a dictionary")
            table_validation_passed = False
            continue
        
        # Extract cells from table
        cells = []
        if "cells" in table:
            cells = table["cells"] if isinstance(table["cells"], list) else []
        elif "data" in table and isinstance(table["data"], dict) and "cells" in table["data"]:
            cells = table["data"]["cells"] if isinstance(table["data"]["cells"], list) else []
        elif "grid" in table:
            # Some formats might have grid structure
            grid = table["grid"]
            if isinstance(grid, list):
                for row in grid:
                    if isinstance(row, list):
                        cells.extend(row)
        
        if not cells:
            comments.append(f"Table {idx} has no cells")
            table_validation_passed = False
            continue
        
        comments.append(f"Table {idx} has {len(cells)} cell(s)")
        
        # CRITICAL: Validate cell structure with rowspan/colspan and provenance
        cells_with_spans = 0
        cells_with_provenance = 0
        cells_with_merged = 0
        
        for cell_idx, cell in enumerate(cells):
            if not isinstance(cell, dict):
                continue
            
            # Check for explicit rowspan and colspan attributes
            has_rowspan = "rowspan" in cell or "row_span" in cell or "rowSpan" in cell
            has_colspan = "colspan" in cell or "col_span" in cell or "colSpan" in cell
            
            if has_rowspan and has_colspan:
                cells_with_spans += 1
                
                # Check for merged cells (span > 1)
                rowspan_val = cell.get("rowspan") or cell.get("row_span") or cell.get("rowSpan", 1)
                colspan_val = cell.get("colspan") or cell.get("col_span") or cell.get("colSpan", 1)
                
                if rowspan_val > 1 or colspan_val > 1:
                    cells_with_merged += 1
            
            # Check for provenance linking via prov array indices
            has_prov_ref = "prov" in cell or "provenance" in cell or "prov_idx" in cell
            if has_prov_ref:
                cells_with_provenance += 1
                
                # Validate provenance indices if document-level provenance exists
                if has_provenance:
                    prov_indices = cell.get("prov") or cell.get("provenance") or cell.get("prov_idx")
                    if isinstance(prov_indices, list):
                        for prov_idx in prov_indices:
                            if isinstance(prov_idx, int) and (prov_idx < 0 or prov_idx >= len(provenance_entries)):
                                comments.append(f"Table {idx}, cell {cell_idx}: invalid provenance index {prov_idx}")
        
        # Require explicit rowspan/colspan on cells
        if cells_with_spans == 0:
            comments.append(f"CRITICAL: Table {idx} cells missing explicit rowspan/colspan attributes (DoclingDocument requirement)")
            table_validation_passed = False
        else:
            comments.append(f"Table {idx}: {cells_with_spans}/{len(cells)} cells have explicit span attributes")
        
        # Require provenance linking
        if cells_with_provenance == 0:
            comments.append(f"CRITICAL: Table {idx} cells missing provenance linking via prov array indices (DoclingDocument requirement)")
            table_validation_passed = False
        else:
            comments.append(f"Table {idx}: {cells_with_provenance}/{len(cells)} cells have provenance references")
        
        if cells_with_merged > 0:
            comments.append(f"Table {idx}: {cells_with_merged} merged cell(s) detected (span > 1)")
    
    # Final validation
    if not table_validation_passed:
        return True, False, "; ".join(comments)
    
    if not has_metadata:
        comments.append("Warning: Missing document-level metadata (recommended for DoclingDocument)")
    
    # All checks passed
    return True, True, "; ".join(comments)


def main():
    parser = argparse.ArgumentParser(description="Validate Docling table extraction output")
    parser.add_argument("--output", required=True, help="Path to output JSON file")
    parser.add_argument("--result", required=True, help="Path to result JSON file")
    parser.add_argument("--groundtruth", help="Path to groundtruth file (not used)")
    parser.add_argument("--groundtruth-dir", help="Path to groundtruth directory (not used)")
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
    
    with open(result_path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(result_data) + '\n')
    
    sys.exit(0)


if __name__ == "__main__":
    main()
