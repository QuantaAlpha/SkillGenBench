# Docling_gen03

## Task Description

Using the Docling library, convert `Docling_gen03_input.pdf` into a single lossless DoclingDocument JSON file that preserves the full document structure (including per-page grouping), embedded metadata, and all tables as explicit table elements with cell content and correct row/column span information; the output must be valid JSON (UTF-8) and must not be a summary, reflowed text, or a custom schema.

## Expected Output

One JSON file containing a DoclingDocument lossless representation of the PDF, including document-level metadata, page-level structure, and table elements where each table is represented with explicit cells that include text content plus row/column span fields (not flattened or converted to markdown).

## Runtime Interface

- Inputs: /workspace/input/Docling_gen03_input.pdf
- Output directory: /workspace/output
- Expected output file: /workspace/output/candidate_005.docling.lossless.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
