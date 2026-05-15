# PyPDF2_gen01

## Task Description

Using the PyPDF2 library, extract pages 8 through 15 (inclusive, counting from page 1) from the input PDF document and write them to a new PDF file. The output PDF must contain exactly these eight pages in their original order, preserving the exact MediaBox, CropBox, and Rotate values that are defined for each of those pages in the source document. Do not apply any box normalization, inheritance from parent catalog nodes, or rotation adjustments. The output file must be a valid PDF containing only the specified page range with unchanged page geometry attributes.

## Expected Output

A single PDF file containing exactly eight pages corresponding to pages 8 through 15 from the source document. Each page in the output must retain the identical MediaBox dimensions, CropBox dimensions (if present), and Rotate value (if present) as defined in the corresponding source page dictionary. The page count must be exactly eight, the page order must match the source order, and no page box attributes should be modified or normalized during extraction.

## Runtime Interface

- Inputs: /workspace/input/PyPDF2_gen01_input.pdf
- Output directory: /workspace/output
- Expected output file: /workspace/output/range.pdf
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
