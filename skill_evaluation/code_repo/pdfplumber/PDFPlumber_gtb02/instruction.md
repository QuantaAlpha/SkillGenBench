# PDFPlumber_gtb02

## Task Description

Using PDFPlumber, extract all tables from the first two pages of /workspace/input/PDFPlumber_gtb02_input.pdf, preserve their original formatting and content, merge them into a single CSV, and save it as pdf_tables.csv.

## Expected Output

Produce the required output artifact.

## Runtime Interface

- Inputs: /workspace/input/PDFPlumber_gtb02_input.pdf
- Output directory: /workspace/output
- Expected output file: /workspace/output/pdf_tables.csv
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
