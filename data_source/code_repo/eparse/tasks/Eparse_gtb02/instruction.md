# Eparse_gtb02

## Task Description

Using Eparse, parse every cell in /workspace/input/Eparse_gtb02_input.xlsx and extract row, column, value, type, c_header, r_header, excel_RC, sheet, and f_name. Write the results as JSON Lines (one JSON object per cell) to eparse_cells.jsonl.

## Expected Output

Produce the required output artifact.

## Runtime Interface

- Inputs: /workspace/input/Eparse_gtb02_input.xlsx
- Output directory: /workspace/output
- Expected output file: /workspace/output/eparse_cells.jsonl
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
