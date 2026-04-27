# csv-health-check

A reusable AI skill that validates CSV files and produces a concise data-quality report.

## What it does

Given a CSV file, `csv-health-check` runs a Python script that automatically:

- Detects encoding and delimiter
- Counts missing values per column (with percentages)
- Identifies columns with mixed data types (e.g. integers mixed with strings)
- Finds duplicate rows
- Flags potential ID columns (all-unique values)
- Computes basic numeric summaries (min, max, mean, median)

The script outputs structured JSON. Claude then reads the JSON and presents a friendly, actionable summary to the user.

## Why this skill

Data quality issues are the #1 source of downstream bugs in analysis and ML pipelines. Manually inspecting a CSV in a spreadsheet is slow and error-prone — you might miss that column `age` has 3 string values hiding among 10,000 integers. This skill automates that first-pass sanity check.

## How to use it

1. Upload a CSV file to Claude
2. Ask something like:
   - "Check this CSV for data quality issues"
   - "Are there any missing values or duplicates?"
   - "Profile this dataset"
3. Claude runs `scripts/validate.py` on your file and summarizes the results

## What the script does

`scripts/validate.py` is a standalone Python script (no external dependencies) that:

1. Auto-detects encoding (utf-8, latin-1, cp1252) and delimiter (comma, semicolon, tab, pipe)
2. Parses the CSV and iterates through every cell
3. Classifies each cell's type (integer, float, boolean, string, empty)
4. Aggregates per-column statistics: missing counts, type distributions, unique counts
5. Detects exact duplicate rows
6. Outputs a structured JSON report to stdout

The script is the load-bearing part — Claude could not replicate this analysis reliably through prose alone because it requires precise cell-by-cell iteration and counting across potentially thousands of rows.

## What it outputs

A conversational summary highlighting:
- Dataset dimensions (rows × columns)
- Columns with high missing-value rates (>5%)
- Columns with mixed types
- Duplicate row count
- Potential ID columns
- Actionable suggestions for cleanup

## Limitations

- Only handles `.csv` files (not `.xlsx`, `.tsv` handled via delimiter detection)
- Very large files (>100 MB) may be slow
- Does not perform data *cleaning* — only inspection and reporting
- Duplicate detection is exact-match only (no fuzzy matching)

## Demo Video
https://www.youtube.com/watch?v=GkOTUBR2zqQ
