# Docling_gen02

## Task Description

Using the Docling library, run OCR on `Docling_gen02_input.pdf` and export the recognized content as a single UTF-8 HTML file named `candidate_007_ocr.html` that preserves document structure: use semantic block elements for headings and paragraphs (not a preformatted plain-text dump), include a single `<html>` root element with `<head>` and `<body>`, and ensure the body contains multiple paragraph-like blocks and at least one heading-like block derived from the document.

## Expected Output

One file `candidate_007_ocr.html` containing valid UTF-8 HTML with exactly one `<html>` root and non-empty `<head>` and `<body>`. The `<body>` must include structured OCR text represented as HTML block elements (e.g., at least one heading element such as `h1/h2/h3` and multiple paragraph blocks such as `p`), rather than a single monolithic text blob or only `pre`/`code` formatting.

## Runtime Interface

- Inputs: /workspace/input/Docling_gen02_input.pdf
- Output directory: /workspace/output
- Expected output file: /workspace/output/candidate_007_ocr.html
- Documentation context: /workspace/docs
- Skill assets: /workspace/skill
- Reference repository for without-skill mode: /workspace/reference_repo

## Evaluation

The evaluator will execute generated code inside /workspace and then run tests/test.sh.
