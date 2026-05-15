#!/usr/bin/env python3
"""Minimal Eparse core helpers used by local skill scripts."""

from __future__ import annotations

from typing import Any

from openpyxl.utils.cell import get_column_letter
import pandas as pd


def df_find_tables(df: pd.DataFrame, loose: bool = False) -> list[tuple[int, int, str, str]]:
    """Find table corners in a worksheet dataframe."""
    result: list[tuple[int, int, str, str]] = []

    for r in range(df.shape[0]):
        for c in range(df.shape[1]):
            isna_left = True if c == 0 else pd.isna(df.at[r, (c - 1)])
            isna_above = True if r == 0 else pd.isna(df.at[(r - 1), c])
            isna_value = pd.isna(df.at[r, c])

            try:
                isna_right = pd.isna(df.at[r, (c + 1)])
                isna_down = pd.isna(df.at[(r + 1), c])
                isna_corner = pd.isna(df.at[(r + 1), (c + 1)])

                min_size = any(
                    [
                        not isna_right and not isna_down,
                        not isna_right and not isna_corner,
                        not isna_down and not isna_corner,
                    ]
                )

                if not loose:
                    min_size = all(
                        [
                            not isna_right,
                            not isna_down,
                            not isna_corner,
                        ]
                    )
            except Exception:
                min_size = False

            if all([isna_left, isna_above, not isna_value, min_size]):
                result.append((r, c, f"{get_column_letter(c + 1)}{r + 1}", str(df.at[r, c])))

    return result


def _is_rowspan(df: pd.DataFrame, r: int, c: int) -> bool:
    try:
        isna_right = pd.isna(df.at[r, (c + 1)])
        isna_down = pd.isna(df.at[(r + 1), c])
        return isna_down and not isna_right
    except KeyError:
        return False


def _has_empty_corner(df: pd.DataFrame, r: int, c: int) -> bool:
    try:
        isna_above = pd.isna(df.at[(r - 1), c])
        isna_up_corner = pd.isna(df.at[(r - 1), (c + 1)])
        return isna_above and not isna_up_corner
    except KeyError:
        return False


def df_parse_table(df: pd.DataFrame, r: int, c: int) -> pd.DataFrame:
    """Extract a table from a dataframe for a given row and column position."""
    if _is_rowspan(df, r, c):
        c += 1

    if _has_empty_corner(df, r, c):
        r -= 1

    end_r = r + 1
    for row in range(r + 1, df.shape[0]):
        if pd.isna(df.at[row, c]):
            break
        end_r += 1

    end_c = c + 1
    for col in range(c + 1, df.shape[1]):
        if pd.isna(df.at[r, col]):
            break
        end_c += 1

    return df.iloc[r:end_r, c:end_c]


def df_normalize_data(data: dict) -> dict:
    """Normalize serialized cell metadata into JSON-friendly types."""
    result: dict[str, object] = {}

    for key in ("row", "column"):
        if key in data:
            result[key] = int(data[key])

    for key in ("value", "type", "c_header", "r_header", "excel_RC", "name", "sheet", "f_name"):
        if key in data:
            result[key] = str(data[key])

    if "timestamp" in data and isinstance(data["timestamp"], pd.Timestamp):
        result["timestamp"] = data["timestamp"].to_pydatetime().isoformat()

    return result


def df_serialize_table(df: pd.DataFrame, **other_data: object) -> list[dict]:
    """Serialize a parsed table into cell-level dictionaries."""
    column_header = df.iloc[0]
    row_header = df.iloc[:, 0]

    result: list[dict] = []
    for r in range(df.shape[0]):
        for c in range(df.shape[1]):
            excel_r = df.index[r]
            excel_c = df.columns[c]
            result.append(
                df_normalize_data(
                    {
                        "row": r,
                        "column": c,
                        "value": df.iloc[r, c],
                        "type": type(df.iloc[r, c]),
                        "c_header": column_header.iloc[c],
                        "r_header": row_header.iloc[r],
                        "excel_RC": f"{get_column_letter(excel_c + 1)}{excel_r + 1}",
                        **other_data,
                    }
                )
            )
    return result


def get_df_from_file(
    io: Any,
    loose: bool = True,
    sheet: tuple[str, ...] = (),
    table: str | None = None,
):
    """Yield parsed tables from an Excel workbook."""
    workbook = pd.read_excel(io, sheet_name=list(sheet) or None, header=None, index_col=None)

    if not isinstance(workbook, dict):
        sheet_name = sheet[0] if sheet else "Sheet1"
        workbook = {sheet_name: workbook}

    for sheet_name, frame in workbook.items():
        tables = df_find_tables(frame, loose)
        for r, c, excel_rc, name in tables:
            if table is not None and table.lower() not in name.lower():
                continue
            yield df_parse_table(frame, r, c), excel_rc, name, sheet_name


def get_table_digest(
    serialized_table: list[dict],
    table_name: str,
    filename: str | None = None,
    sheet: str | None = None,
) -> str:
    """Generate the descriptive digest string used by Eparse."""
    df = pd.DataFrame.from_records(serialized_table)
    rows = len(df["row"].unique())
    cols = len(df["column"].unique())
    c_headers = df["c_header"].unique()
    r_headers = df["r_header"].unique()
    types = df["type"].unique()

    sheet_str = f" in sheet {sheet}" if sheet else ""
    file_str = f" of Excel file {filename}" if filename else ""
    type_str = f" {', '.join([str(t) for t in types])} type(s)"

    return (
        f"{table_name} is a table{sheet_str}{file_str} "
        f"with {cols} column(s) having names like {', '.join(c_headers)} "
        f"and {rows} row(s) having names like {', '.join(r_headers)} "
        f"and contains {rows * cols} cells of{type_str}"
    )
