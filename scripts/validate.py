#!/usr/bin/env python3
"""
csv-health-check: validate a CSV file and produce a JSON quality report.

Usage:
    python validate.py <path_to_csv> [--delimiter auto] [--encoding auto]

Output:
    JSON report printed to stdout.
"""

import argparse
import csv
import json
import os
import sys
from collections import Counter, defaultdict
from io import StringIO


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def detect_encoding(path: str) -> str:
    """Try common encodings and return the first that works."""
    for enc in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
        try:
            with open(path, encoding=enc, errors="strict") as f:
                f.read(4096)
            return enc
        except (UnicodeDecodeError, UnicodeError):
            continue
    return "utf-8"  # fallback


def detect_delimiter(sample: str) -> str:
    """Use csv.Sniffer to guess the delimiter."""
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        return dialect.delimiter
    except csv.Error:
        return ","


def infer_type(value: str):
    """Return a simple type label for a cell value."""
    v = value.strip()
    if v == "":
        return "empty"
    # Boolean
    if v.lower() in ("true", "false"):
        return "boolean"
    # Integer
    try:
        int(v)
        return "integer"
    except ValueError:
        pass
    # Float
    try:
        float(v)
        return "float"
    except ValueError:
        pass
    return "string"


# ---------------------------------------------------------------------------
# Core validation
# ---------------------------------------------------------------------------

def validate_csv(path: str, delimiter: str | None = None, encoding: str | None = None) -> dict:
    """Run all checks and return a report dict."""

    if not os.path.isfile(path):
        return {"error": f"File not found: {path}"}

    file_size_bytes = os.path.getsize(path)

    # Encoding
    enc = encoding or detect_encoding(path)

    # Read raw text
    with open(path, encoding=enc, errors="replace") as f:
        raw = f.read()

    # Delimiter
    delim = delimiter or detect_delimiter(raw[:8192])

    # Parse
    reader = csv.reader(StringIO(raw), delimiter=delim)
    rows: list[list[str]] = []
    parse_errors: list[str] = []
    for i, row in enumerate(reader, start=1):
        rows.append(row)

    if len(rows) == 0:
        return {"error": "CSV file is empty"}

    # Separate header and data
    header = rows[0]
    data = rows[1:]
    n_cols = len(header)
    n_rows = len(data)

    # Check for ragged rows
    ragged_rows = []
    for idx, row in enumerate(data, start=2):  # 1-indexed, header is row 1
        if len(row) != n_cols:
            ragged_rows.append({"row": idx, "expected": n_cols, "got": len(row)})

    # --- Per-column analysis ---
    col_missing: dict[str, int] = defaultdict(int)
    col_types: dict[str, Counter] = defaultdict(Counter)
    col_values: dict[str, list] = defaultdict(list)

    for row in data:
        for j in range(min(len(row), n_cols)):
            col_name = header[j]
            cell = row[j].strip()
            t = infer_type(cell)
            if t == "empty":
                col_missing[col_name] += 1
            else:
                col_types[col_name][t] += 1
                col_values[col_name].append(cell)

    # Build column report
    columns_report = []
    for j, col_name in enumerate(header):
        missing = col_missing.get(col_name, 0)
        missing_pct = round(missing / n_rows * 100, 2) if n_rows else 0
        type_counts = dict(col_types.get(col_name, {}))
        dominant_type = max(type_counts, key=type_counts.get) if type_counts else "empty"

        # Mixed type detection: more than one non-empty type present
        mixed = len(type_counts) > 1

        # Unique-value ratio
        vals = col_values.get(col_name, [])
        n_unique = len(set(vals))
        is_potential_id = (n_unique == len(vals) and len(vals) == n_rows and n_rows > 1)

        # Numeric summary
        numeric_summary = None
        if dominant_type in ("integer", "float"):
            nums = []
            for v in vals:
                try:
                    nums.append(float(v))
                except ValueError:
                    pass
            if nums:
                nums.sort()
                numeric_summary = {
                    "min": nums[0],
                    "max": nums[-1],
                    "mean": round(sum(nums) / len(nums), 4),
                    "median": nums[len(nums) // 2],
                }

        columns_report.append({
            "name": col_name,
            "index": j,
            "missing_count": missing,
            "missing_pct": missing_pct,
            "type_counts": type_counts,
            "dominant_type": dominant_type,
            "mixed_types": mixed,
            "unique_values": n_unique,
            "total_non_empty": len(vals),
            "is_potential_id": is_potential_id,
            "numeric_summary": numeric_summary,
        })

    # --- Duplicate rows ---
    row_tuples = [tuple(r) for r in data]
    row_counts = Counter(row_tuples)
    duplicate_groups = {str(k): v for k, v in row_counts.items() if v > 1}
    n_duplicate_rows = sum(v - 1 for v in row_counts.values() if v > 1)

    # --- Build report ---
    report = {
        "file": os.path.basename(path),
        "file_size_bytes": file_size_bytes,
        "encoding_detected": enc,
        "delimiter_detected": delim,
        "total_rows": n_rows,
        "total_columns": n_cols,
        "total_cells": n_rows * n_cols,
        "ragged_rows": ragged_rows[:20],  # cap to avoid huge output
        "ragged_row_count": len(ragged_rows),
        "columns": columns_report,
        "duplicate_row_count": n_duplicate_rows,
        "duplicate_group_count": len(duplicate_groups),
        "summary": {
            "columns_with_missing": [
                c["name"] for c in columns_report if c["missing_count"] > 0
            ],
            "columns_with_mixed_types": [
                c["name"] for c in columns_report if c["mixed_types"]
            ],
            "potential_id_columns": [
                c["name"] for c in columns_report if c["is_potential_id"]
            ],
            "high_missing_columns": [
                {"name": c["name"], "pct": c["missing_pct"]}
                for c in columns_report if c["missing_pct"] > 5
            ],
        },
    }

    return report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="CSV Health Check")
    parser.add_argument("csv_path", help="Path to the CSV file")
    parser.add_argument("--delimiter", default=None, help="Column delimiter (default: auto-detect)")
    parser.add_argument("--encoding", default=None, help="File encoding (default: auto-detect)")
    args = parser.parse_args()

    report = validate_csv(args.csv_path, delimiter=args.delimiter, encoding=args.encoding)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
