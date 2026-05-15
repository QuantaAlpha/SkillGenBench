# Docling_gen03

## Task Description

Using the Docling library, extract all tables from the provided PDF document and export them as a lossless JSON representation. The output must follow the DoclingDocument format specification, preserving each table as a structured element with complete cell content, row and column span attributes for merged cells, and proper provenance linking to source page locations. Save the result as a single JSON file that captures all tables found in the document with their full structural metadata and cell-level details.

## Expected Output

A JSON file conforming to the DoclingDocument schema containing all extracted tables from the input PDF. Each table must be represented as a structured element with cells that include content text, row span and column span attributes, and provenance array indices linking to document-level page references. The JSON must include the document-level metadata container and preserve the hierarchical structure required for lossless representation.

## Runtime Interface

- Inputs: /workspace/input/Docling_gen03_input.pdf
- Output directory: /workspace/output
- Expected output file: /workspace/output/tables_output.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
