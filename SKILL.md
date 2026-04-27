---
name: csv-health-check
description: "Validates CSV files, identifies missing values, schema inconsistencies, and duplicate rows, and produces a short quality report. Use when the user asks to inspect, clean, audit, validate, or check the quality of tabular CSV data. Also trigger when users mention 'data quality', 'missing values', 'duplicates in my data', 'check my CSV', or 'data profiling'. Do NOT use for creating new spreadsheets from scratch or for non-CSV tabular formats like .xlsx — use the xlsx skill for those."
---

# CSV Health Check

A skill for validating CSV files and producing a concise data-quality report.

## What this skill does

Given one or more CSV files, this skill runs a Python validation script that:

1. Detects the delimiter and encoding automatically
2. Counts rows, columns, and total cells
3. Identifies missing / empty values per column (count and percentage)
4. Detects columns with mixed data types (e.g. a column that is mostly integers but has some strings)
5. Finds exact duplicate rows
6. Flags columns that look like potential identifiers (all unique values)
7. Computes basic summary statistics for numeric columns

The script outputs a structured JSON report. Claude then reads the JSON and presents a human-friendly summary to the user, highlighting the most important issues and suggesting next steps.

## When to use this skill

- User uploads a CSV and asks "is this data clean?" or "check my data"
- User wants to find missing values, duplicates, or type issues before analysis
- User says "profile this CSV" or "data quality report"

## When NOT to use this skill

- The file is .xlsx, .tsv, or another non-CSV format (use xlsx skill or handle directly)
- The user wants to *transform* or *clean* data rather than just inspect it
- The user wants charts, visualizations, or dashboards

## Workflow

1. Copy the user's CSV from `/mnt/user-data/uploads/` to `/home/claude/`
2. Run the validation script:
   ```bash
   python /path/to/csv-health-check/scripts/validate.py /home/claude/<filename>.csv
   ```
3. The script prints a JSON report to stdout
4. Read the JSON and present a clear, concise summary to the user covering:
   - Overall dimensions (rows × columns)
   - Missing-value hotspots (columns with >5% missing)
   - Duplicate rows (if any)
   - Mixed-type columns
   - Any columns that appear to be unique identifiers
5. End with actionable suggestions (e.g. "Column X has 12% missing — consider imputation or removal")

## Expected inputs

- One CSV file uploaded by the user

## Expected output

- A conversational summary of data quality issues with specific numbers
- The raw JSON report is available if the user wants full details

## Important notes

- The script handles common encodings (utf-8, latin-1, cp1252) and auto-detects the delimiter
- For very large files (>100 MB), warn the user that processing may take a moment
- If the CSV is malformed (uneven columns, broken quoting), the script will report what it can and note parsing errors
