# Eparse_gtb01

## Task Description

Using Eparse, scan the directory /workspace/input/Eparse_gtb01_input for Excel files. For each file, write a section starting with 'File name: <filename>.xlsx' and then list each worksheet rendered in a DataFrame-like table with headers and rows. Save the full report to eparse_report.txt.

## Expected Output

Produce the required output artifact.

## Runtime Interface

- Inputs: /workspace/input/Eparse_gtb01_input
- Output directory: /workspace/output
- Expected output file: /workspace/output/eparse_report.txt
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
