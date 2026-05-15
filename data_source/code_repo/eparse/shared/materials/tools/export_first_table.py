#!/usr/bin/env python3
"""Export the first parseable Eparse table as JSON."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from _eparse_core_compat import df_serialize_table, get_df_from_file


def build_payload(input_path: Path) -> dict:
    tables = list(get_df_from_file(input_path, loose=True))
    if not tables:
        raise ValueError(f"No parseable tables found in workbook: {input_path}")

    table_df, anchor, name, sheet_name = tables[0]
    records = df_serialize_table(table_df, name=name, sheet=sheet_name, f_name=input_path.name)
    return {
        "source_file": input_path.name,
        "table_count_found": len(tables),
        "sheet_name": sheet_name,
        "table_anchor": anchor,
        "table_name": name,
        "records": records,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Export the first Eparse table")
    parser.add_argument("--input", required=True, help="Input workbook path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    payload = build_payload(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
