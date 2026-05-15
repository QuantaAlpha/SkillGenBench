#!/usr/bin/env python3
"""Build strict summary JSON from the first Eparse-discovered table."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from _eparse_core_compat import df_serialize_table, get_df_from_file, get_table_digest


def _numeric_values(records: list[dict]) -> list[float]:
    values: list[float] = []
    for record in records:
        row = record["row"]
        column = record["column"]
        if row == 0 or column == 0:
            continue

        value = record["value"]
        try:
            values.append(float(value))
        except (TypeError, ValueError):
            continue
    return values


def build_summary(input_path: Path) -> dict:
    tables = list(get_df_from_file(input_path, loose=True))
    if not tables:
        raise ValueError(f"No parseable tables found in workbook: {input_path}")

    table_df, anchor, name, sheet_name = tables[0]
    records = df_serialize_table(table_df, name=name, sheet=sheet_name, f_name=input_path.name)

    numeric_values = _numeric_values(records)
    column_headers = [str(value) for value in table_df.iloc[0].tolist()]
    row_headers = [str(value) for value in table_df.iloc[:, 0].tolist()]
    numeric_sum = sum(numeric_values)
    if numeric_sum.is_integer():
        numeric_sum = int(numeric_sum)

    return {
        "source_file": input_path.name,
        "table_count_found": len(tables),
        "sheet_name": sheet_name,
        "table_anchor": anchor,
        "table_name": name,
        "row_count": int(table_df.shape[0]),
        "column_count": int(table_df.shape[1]),
        "cell_count": int(table_df.shape[0] * table_df.shape[1]),
        "numeric_cell_count": len(numeric_values),
        "numeric_sum": numeric_sum,
        "column_headers": column_headers,
        "row_headers": row_headers,
        "digest": get_table_digest(records, name, filename=input_path.name, sheet=sheet_name),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Eparse summary JSON")
    parser.add_argument("--input", required=True, help="Input workbook path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    summary = build_summary(input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
