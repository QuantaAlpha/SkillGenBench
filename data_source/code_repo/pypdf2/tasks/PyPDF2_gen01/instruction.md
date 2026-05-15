# PyPDF2_gen01

## Task Description

Using the PyPDF2 library, create a new PDF named range.pdf from PyPDF2_gen01_input.pdf that contains only pages 7 through 12 inclusive (1-based indexing), in the same order, and ensure that for each included page the page geometry metadata is unchanged from the source: the MediaBox and CropBox rectangles (if present) and the /Rotate value must match exactly to the corresponding source pages.

## Expected Output

One file, range.pdf, which is a valid PDF containing exactly 6 pages copied from PyPDF2_gen01_input.pdf pages 7-12 (1-based). The output must preserve each selected page's MediaBox/CropBox and /Rotate values exactly as in the input for those pages.

## Runtime Interface

- Inputs: /workspace/input/PyPDF2_gen01_input.pdf
- Output directory: /workspace/output
- Expected output file: /workspace/output/range.pdf
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
