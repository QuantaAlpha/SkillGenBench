# Docling_gen01

## Task Description

Using the Docling library, process the provided HTML document and export it to HTML format with the document structure preserved according to the library's document model. The input file contains a complex Wikipedia article with multiple sections, nested lists, and numerous hyperlinks. The output must reflect the normalized document structure that results from parsing through the document model, including proper heading hierarchy starting from the top-level sections, canonically formatted list structures with correct nesting, and hyperlinks with preserved reference attributes. Save the processed HTML output to a single file that demonstrates the structural transformations applied by the document processing pipeline.

## Expected Output

A single HTML file containing the processed Wikipedia article with normalized document structure. The output must show heading elements organized in a proper hierarchy reflecting the document model's section detection, list elements formatted according to the library's canonical list representation with correct nesting levels, and hyperlink elements with attributes preserved according to the document schema. The HTML structure should demonstrate the transformations applied by the document processing pipeline rather than being a direct copy of the input HTML.

## Runtime Interface

- Inputs: /workspace/input/Docling_gen01_input.html
- Output directory: /workspace/output
- Expected output file: /workspace/output/processed_document.html
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
