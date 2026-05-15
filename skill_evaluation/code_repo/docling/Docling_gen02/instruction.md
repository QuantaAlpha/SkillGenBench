# Docling_gen02

## Task Description

Using the Docling library, extract all tables from the provided PDF annual report and export them as a lossless JSON representation following the DoclingDocument format. The output must preserve complete table structure including all cell content, row and column span information for merged cells, and table metadata such as bounding box coordinates and page references. Save the result as a single JSON file that captures every table found in the document with full structural fidelity according to the DoclingDocument schema.

## Expected Output

A JSON file containing all extracted tables from the PDF in DoclingDocument lossless format. Each table element must include a cells array where each cell object contains the cell text content, row_span and col_span integer attributes, and row/column index positions. Each table must also include metadata fields for bounding box coordinates, page number, and table index. The JSON structure must follow the DoclingDocument schema hierarchy with proper nesting of document elements.

## Runtime Interface

- Inputs: /workspace/input/Docling_gen02_input.pdf
- Output directory: /workspace/output
- Expected output file: /workspace/output/tables.json
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
