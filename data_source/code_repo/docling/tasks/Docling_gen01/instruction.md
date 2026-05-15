# Docling_gen01

## Task Description

Using the Docling library, convert `Docling_gen01_input.pdf` into a single lossless DoclingDocument JSON file and save it as `docling_document.json`. The JSON must be the native DoclingDocument serialization (not a custom schema) and must preserve full document structure, including non-table text elements and any tables represented as structured table elements with explicit cell content and row/column span information.

## Expected Output

One file named `docling_document.json` containing valid JSON in DoclingDocument lossless format, including a document-level object plus a structured element list where tables (if present) are encoded as table objects with cell-level data and span metadata, not flattened text.

## Runtime Interface

- Inputs: /workspace/input/Docling_gen01_input.pdf
- Output directory: /workspace/output
- Expected output file: /workspace/output/docling_document.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
